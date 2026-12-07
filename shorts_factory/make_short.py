#!/usr/bin/env python3
"""숏츠 공장: 대본 JSON -> 세로 1080x1920 최대 59초 MP4.

사용: python make_short.py scripts/001.json [--out out/]
배경: assets/clips/ 에 본인 소유/상업 라이선스 영상(mp4)을 넣으면 사용, 없으면 자동 그라데이션.
"""
import argparse, asyncio, json, shutil, subprocess, sys, random
from pathlib import Path

import edge_tts

sys.path.insert(0, str(Path(__file__).parent))
import sound

ROOT = Path(__file__).parent
FONT = ROOT / "assets" / "BlackHanSans.ttf"
MAX_SEC = 59.0
W, H = 1080, 1920
XF, XFK = 0.6, "fade"  # 스토리 장면 전환: 0.6초 디졸브 (대본에서 xfade 로 바꿀 수 있음: pixelize=CRT 글리치 느낌)
GAP, MIN_SCENE = 0.7, 3.2  # 스토리: 대사 사이 숨 쉬는 틈, 장면 최소 길이(너무 빠른 전환 방지)
ENC = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "15", "-pix_fmt", "yuv420p"]  # 중간 조각은 거의 무손실(두 번 압축해도 화질 유지)


def sh(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"명령 실패: {' '.join(map(str, cmd))}\n{r.stderr[-2000:]}")
    return r.stdout


def dur(p):
    return float(sh(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                     "-of", "csv=p=0", str(p)]).strip())


def fps(p):
    """영상의 초당 프레임 (AI 무료 영상은 16fps가 많음 → 부드럽게 보간할지 판단)."""
    try:
        a, b = sh(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate",
                   "-of", "csv=p=0", str(p)]).strip().split("/")
        return float(a) / float(b or 1)
    except Exception:
        return 30.0


async def tts(text, voice, rate, path, pitch="+0Hz"):
    await edge_tts.Communicate(text, voice, rate=rate, pitch=pitch).save(str(path))


def say(text, spec, rate, path):
    """spec: '목소리|음높이|속도' (예: ko-KR-SunHiNeural|+25Hz|+5%) — 없는 목소리면 기본 목소리로."""
    v, *rest = (spec or "ko-KR-SunHiNeural").split("|")
    pitch = rest[0] if rest else "+0Hz"
    r = rest[1] if len(rest) > 1 else rate
    try:
        asyncio.run(tts(text, v, r, path, pitch))
    except Exception:
        asyncio.run(tts(text, "ko-KR-InJoonNeural" if "InJoon" in v or "Hyunsu" in v else "ko-KR-SunHiNeural", r, path, pitch))


def ass_time(t):
    h, m = int(t // 3600), int(t % 3600 // 60)
    return f"{h}:{m:02d}:{t % 60:05.2f}"


def wrap(text, n=11):
    out, line = [], ""
    for w in text.split():
        if len(line) + len(w) + 1 > n and line:
            out.append(line); line = w
        else:
            line = f"{line} {w}".strip()
    out.append(line)
    return r"\N".join(out)


def build_ass(cues, title, path):
    head = f"""[Script Info]
PlayResX: {W}
PlayResY: {H}
ScriptType: v4.00+

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Sub,Black Han Sans,96,&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,0,0,0,0,100,100,0,0,1,7,3,5,60,60,0,1
Style: Hi,Black Han Sans,96,&H0000F0FF,&H00FFFFFF,&H00000000,&H80000000,0,0,0,0,100,100,0,0,1,7,3,5,60,60,0,1
Style: Title,Black Han Sans,78,&H00FFFFFF,&H00FFFFFF,&H00000000,&HC0000000,0,0,0,0,100,100,0,0,3,18,0,8,60,60,170,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    total = cues[-1][1] if cues else 1
    ev = [f"Dialogue: 1,{ass_time(0)},{ass_time(total)},Title,,0,0,0,,{title.replace(chr(10), chr(92) + 'N') if chr(10) in title else wrap(title, 14)}"]
    for i, (s, e, txt) in enumerate(cues):
        style = "Hi" if i == 0 else "Sub"  # 첫 줄(훅) 노란색 강조
        pop = r"{\fscx80\fscy80\t(0,120,\fscx100\fscy100)}"
        ev.append(f"Dialogue: 0,{ass_time(s)},{ass_time(e)},{style},,0,0,0,,{pop}{wrap(txt)}")
    path.write_text(head + "\n".join(ev) + "\n", encoding="utf-8")


def has_audio(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", str(p)],
                       capture_output=True, text=True)
    return bool(r.stdout.strip())


def ambience(scene_clips, cues, total, work):
    """스토리: Flow·Veo로 만든 장면 영상의 현장 소리(발소리·바람·기계음)를 장면 길이만큼 이어 붙인 배경 소리 트랙.
    내레이션 장면에서도 영상 속 실제 소리가 깔려 자연스러움(효과음 따로 안 넣음). 소리 있는 영상이 없으면 None."""
    if not scene_clips:
        return None
    bounds, start, parts, found = [c[0] for c in cues[1:]] + [total], 0.0, [], False
    for i, end in enumerate(bounds):
        d = max(0.5, end - start)
        start = end
        c = scene_clips[i] if i < len(scene_clips) else ""
        p = (ROOT / c) if c and not Path(c).is_absolute() else Path(c or "")
        out = work / f"amb{i:02d}.wav"
        if c and p.suffix.lower() == ".mp4" and p.exists() and "-talk" not in p.stem and has_audio(p):
            sh(["ffmpeg", "-y", "-stream_loop", "-1", "-i", p, "-t", f"{d:.2f}", "-vn", "-ac", "1", "-ar", "48000",
                "-af", "afade=t=in:d=0.3,afade=t=out:st=" + f"{max(0.0, d - 0.4):.2f}" + ":d=0.4", out])
            found = True
        else:
            sh(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", f"{d:.2f}", out])
        parts.append(out)
    if not found:
        return None
    lst = work / "amb.txt"
    lst.write_text("".join(f"file '{p.resolve()}'\n" for p in parts))
    amb = work / "amb.m4a"
    sh(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c:a", "aac", "-b:a", "128k", amb])
    return amb


def background(total, colors, work, cues, keywords, subject="", scene_clips=None):
    clips = sorted((ROOT / "assets" / "clips").glob("*.mp4"))
    if scene_clips:  # 스토리: 줄마다 정해진 장면(AI 이미지) — 없는 장면만 무료 영상으로 채움
        import stock
        clips = []
        for i, c in enumerate(scene_clips):
            p = (ROOT / c) if c and not Path(c).is_absolute() else Path(c or "")
            if c and p.exists():
                clips.append(p)
            else:
                got = stock.fetch([keywords[i] if i < len(keywords) else "cinematic scene"], ROOT / "assets" / "stock_cache", want=1)
                clips.append(got[0] if got else None)
        have = [c for c in clips if c]
        # 빈 장면은 바로 앞(없으면 뒤) 장면 그림으로 채워 순서 유지 — 한 장이 영상 내내 반복되지 않게
        for i, c in enumerate(clips):
            if not c and have:
                clips[i] = next((clips[j] for j in range(i - 1, -1, -1) if clips[j]), have[0])
        clips = [c for c in clips if c]
        keywords = []
    elif not clips and keywords:
        import stock
        print("🔎 무료 실사 영상 검색:", keywords)
        clips = stock.fetch(keywords, ROOT / "assets" / "stock_cache", want=len(keywords))
    try:  # 첫 장면(훅)은 AI 영상 (Higgsfield, 예산 안에서만)
        import aivideo
        hook = aivideo.hook_clip(subject or (keywords[0] if keywords else "mysterious cinematic scene"), work)
        if hook:
            clips = [hook] + list(clips[1:] if scene_clips else clips)  # 스토리는 첫 장면을 영상으로 교체(순서 유지)
    except Exception as e:
        print(f"  ⚠️ AI 훅 영상 건너뜀: {e}")
    bg = work / "bg.mp4"
    fit = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1,fps=30"
    if not clips:
        c1, c2 = colors
        src = f"gradients=s={W}x{H}:c0={c1}:c1={c2}:x0=0:y0=0:x1={W}:y1={H}:speed=0.015:d={total:.2f},fps=30"
        sh(["ffmpeg", "-y", "-f", "lavfi", "-i", src, "-vf", "noise=alls=6:allf=t",
            *ENC, bg])
        return bg
    # 자막 줄마다 컷 전환 + 천천히 줌인 (시선 유지)
    segs, bounds = [], [c[0] for c in cues[1:]] + [total]
    start = 0.0
    story = bool(scene_clips) and XFK != "cut"  # cut: 코미디 하드 컷(겹침·디졸브 없음)
    for i, end in enumerate(bounds):
        d = max(0.5, end - start) + (XF if story and i < len(bounds) - 1 else 0)  # 다음 장면과 겹칠 만큼 더 길게
        c = clips[i % len(clips)]
        seg = work / f"seg{i:02d}.mp4"
        frames = int(d * 30) + 1
        if c.suffix.lower() in (".jpg", ".jpeg", ".png"):  # 사진·AI 이미지: 장면마다 다른 카메라 움직임(줌인·줌아웃·좌우 이동)
            zs = 0.0007 if story else 0.0015  # 스토리는 카메라를 더 천천히
            move = [(f"1+{zs}*on", "iw/2-iw/zoom/2", "ih/2-ih/zoom/2"),
                    (f"1.2-{zs}*on", "iw/2-iw/zoom/2", "ih/2-ih/zoom/2"),
                    ("1.12", f"(iw-iw/zoom)*on/{frames}", "ih/2-ih/zoom/2"),
                    ("1.12", f"(iw-iw/zoom)*(1-on/{frames})", "ih/2-ih/zoom/2")][i % 4]
            zp = (f"scale={W*2}:{H*2}:flags=lanczos:force_original_aspect_ratio=increase,crop={W*2}:{H*2},"
                  f"zoompan=z='{move[0]}':x='{move[1]}':y='{move[2]}':d={frames}:s={W}x{H}:fps=30,unsharp=5:5:0.7")
            look = ("eq=brightness=-0.08:saturation=1.15" if not scene_clips else  # 스토리: 영화처럼 색보정·비네트·필름 그레인·장면 전환 페이드
                    f"eq=contrast=1.06:brightness=0.01:saturation=1.1,colorbalance=rs=0.03:bs=-0.03:rh=-0.02:bh=0.03,vignette=PI/5,"
                    "noise=alls=4:allf=t")  # 장면 전환은 끝에서 디졸브로
            sh(["ffmpeg", "-y", "-i", c, "-vf", f"{zp},{look}",
                "-frames:v", str(frames), *ENC, seg])
            segs.append(seg); start = end
            continue
        if scene_clips and c.suffix.lower() == ".mp4":  # 스토리: AI로 움직인 장면 — 대사 길이에 맞춰 천천히 늘이고(최대 2배) 모자라면 반복
            L = max(0.5, dur(c))
            k = 1.0 if "-talk" in c.stem else min(2.0, max(1.0, d / L))  # 말하는 영상은 입 모양이 어긋나지 않게 속도 그대로
            smooth = f"minterpolate=fps=30:mi_mode=mci:mc_mode=obmc:me=epzs," if fps(c) / k < 24 else ""  # AI 영상(16fps)·느리게 늘인 장면 → 중간 프레임 만들어 부드럽게
            look = "eq=contrast=1.06:brightness=0.01:saturation=1.1,vignette=PI/5,noise=alls=4:allf=t"
            talk = "-talk" in c.stem  # 말하는 영상은 반복하면 소리 없이 입만 움직임 → 마지막 장면을 멈춘 채 유지
            hold = "tpad=stop_mode=clone:stop_duration=30," if talk else ""
            sh(["ffmpeg", "-y", *([] if talk else ["-stream_loop", "-1"]), "-i", c, "-t", f"{d:.2f}",
                "-vf", f"{hold}setpts={k:.3f}*PTS,{smooth}scale={W}:{H}:flags=lanczos:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1,fps=30,unsharp=5:5:0.6,{look}",
                "-frames:v", str(frames), "-an", *ENC, seg])
            segs.append(seg); start = end
            continue
        L = dur(c)  # 앞뒤 20%(제목/자막 카드 많음) 건너뜀
        off = random.uniform(L * 0.2, max(L * 0.2, L * 0.8 - d))
        zoom = f"zoompan=z='1.25+0.0012*on':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s={W}x{H}:fps=30"
        sh(["ffmpeg", "-y", "-ss", f"{off:.2f}", "-stream_loop", "-1", "-i", c, "-t", f"{d:.2f}",
            "-vf", f"{fit},{zoom},eq=brightness=-0.10:saturation=1.15", "-frames:v", str(frames),
            "-an", *ENC, seg])
        segs.append(seg); start = end
    if story and len(segs) > 1:  # 장면끼리 0.6초 디졸브로 자연스럽게 (컷 툭툭 끊김 없음)
        starts = [0.0] + [c[0] for c in cues[1:]]
        chain, prev = [], "[0:v]"
        for j in range(1, len(segs)):
            out = "[v]" if j == len(segs) - 1 else f"[x{j}]"
            chain.append(f"{prev}[{j}:v]xfade=transition={XFK}:duration={XF}:offset={starts[j]:.3f}{out}")
            prev = out
        sh(["ffmpeg", "-y", *sum([["-i", p] for p in segs], []), "-filter_complex", ";".join(chain), "-map", "[v]", *ENC, bg])
        return bg
    lst = work / "segs.txt"
    lst.write_text("".join(f"file '{p.resolve()}'\n" for p in segs))
    sh(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", bg])
    return bg


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("script")
    ap.add_argument("--out", default=str(ROOT / "out"))
    a = ap.parse_args()
    sp = Path(a.script)
    s = json.loads(sp.read_text(encoding="utf-8"))
    global W, H, XF, XFK
    if s.get("aspect") == "16:9":  # 긴 회차: 가로 영화 화면(유튜브 일반 영상)
        W, H = 1920, 1080
    if s.get("xfade"):
        XFK, XF = s["xfade"], float(s.get("xfade_dur") or 0.35)
    voice = s.get("voice", "ko-KR-SunHiNeural")
    rate = s.get("rate", "+12%")
    lines = [s["hook"], *s["lines"], s.get("cta", "")]
    lines = [l for l in lines if l.strip()]

    work = Path(a.out) / f".work_{sp.stem}"
    work.mkdir(parents=True, exist_ok=True)
    cues, parts, t = [], [], 0.0
    segs = []
    voices = s.get("voices") or []  # 스토리: 줄마다 말하는 사람 목소리
    for i, line in enumerate(lines):
        p = work / f"l{i:02d}.mp3"
        pre = (s.get("audio") or [])[i] if i < len(s.get("audio") or []) else ""
        if s.get("silent"):  # 무언극 코미디: 목소리 없이 장면 길이만큼 무음(음악·효과음·영상 소리로)
            secs = s.get("durations") or []
            d0 = max(3.0, float(secs[i]) if i < len(secs) and secs[i] else 3.5)  # 사장님 지시: 장면 최소 3초(전환 너무 빠르지 않게)
            sh(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono", "-t", f"{d0:.2f}", "-c:a", "libmp3lame", "-b:a", "48k", p])
        elif pre and (ROOT / pre).exists():  # 스토리: 말하는 영상 만들 때 쓴 바로 그 목소리(입 모양과 정확히 맞음)
            shutil.copy(ROOT / pre, p)
        else:
            say(line, voices[i] if i < len(voices) and voices[i] else voice, rate, p)
        segs.append((i, line, p, dur(p)))
    cut = 0
    max_sec = float(s.get("max_sec") or MAX_SEC)  # 스토리는 2분(세로 3분 이하도 쇼츠)
    while len(segs) > 2 and sum(d + (GAP if s.get("story") else 0.08) for *_, d in segs) + 0.6 > max_sec:
        segs.pop(-2 if s.get("cta", "").strip() else -1); cut += 1  # 훅·마무리(CTA)는 지키고 본문 끝쪽부터 줄임
    if cut:
        print(f"⚠️ {max_sec:.0f}초 초과 → 본문 {cut}줄 줄임(훅·마무리는 유지)")
        kw = s.get("keywords", [])
        s["keywords"] = [kw[i] for i, *_ in segs if i < len(kw)]
        if s.get("clips"):
            s["clips"] = [s["clips"][i] for i, *_ in segs if i < len(s["clips"])]
    for j, (_, line, p, d) in enumerate(segs):
        g = 0.0
        if s.get("story") and not s.get("silent") and j < len(segs) - 1:  # 스토리: 대사 사이 숨 쉬는 틈 + 장면 최소 길이 → 전환이 빠르지 않게
            g = round(max(GAP, float(s.get("min_scene") or MIN_SCENE) - d), 2)  # 긴 회차(5분)는 장면을 더 길게 → Flow 8초 영상을 충분히 보여줌
            gp = work / f"g{j:02d}.mp3"
            sh(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono", "-t", f"{g}", "-c:a", "libmp3lame", "-b:a", "48k", gp])
        cues.append((t, t + d + g, line)); parts.append(p); t += d + g  # 말 시작은 장면 시작과 정확히 맞춤(입 모양 유지)
        if g:
            parts.append(gp)

    voice_mp3 = work / "voice.m4a"  # 목소리·쉼·Flow 영상 소리는 형식이 제각각 → 같은 형식으로 맞춘 뒤 이어 붙임(일부 줄이 빠지는 문제 방지)
    norm = "".join(f"[{k}:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=mono[p{k}];" for k in range(len(parts)))
    sh(["ffmpeg", "-y", *sum([["-i", str(p)] for p in parts], []), "-filter_complex",
        norm + "".join(f"[p{k}]" for k in range(len(parts))) + f"concat=n={len(parts)}:v=0:a=1,apad=pad_dur=0.6,loudnorm=I=-14:TP=-1.5[a]",
        "-map", "[a]", "-c:a", "aac", "-b:a", "160k", voice_mp3])
    total = min(dur(voice_mp3), max_sec)

    bg = background(total, s.get("colors", ["0x1a1a2e", "0xe94560"]), work, cues, s.get("keywords", []),
                    s.get("visual_hook", ""), scene_clips=s.get("clips"))
    ass = work / "sub.ass"
    build_ass(cues, s.get("cover") or s["title"], ass)

    out = Path(a.out) / f"{sp.stem}.mp4"
    cmd = ["ffmpeg", "-y", "-i", bg, "-i", voice_mp3]
    amb = ambience(s.get("clips"), cues, total, work) if s.get("story") else None  # Flow 영상 속 실제 현장 소리
    extra, afilter = sound.mix(cues, total, seed=sp.stem, story=bool(s.get("story")) and not s.get("sfx"), amb=amb)  # 코미디는 효과음 켬  # 배경음악(목소리 나오면 자동으로 작아짐) + 효과음
    cmd += extra
    vf = "[0:v]null[v]" if s.get("no_subtitles") else f"[0:v]ass={ass}:fontsdir={FONT.parent}[v]"
    if s.get("letterbox"):  # 영화 같은 위아래 검은 띠 (예: 2.35:1)
        bar = max(0, int(H * (1 - (W / H) / float(s["letterbox"])) / 2))
        vf = vf.replace("[v]", f",drawbox=x=0:y=0:w=iw:h={bar}:color=black:t=fill,drawbox=x=0:y=ih-{bar}:w=iw:h={bar}:color=black:t=fill[v]")  # 실사 스토리: 자막 없이 영상과 말로
    cmd += ["-filter_complex", f"{vf};{afilter}",
            "-map", "[v]", "-map", "[a]", "-t", f"{total:.2f}",
            "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-profile:v", "high", "-maxrate", "16M", "-bufsize", "32M",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out]
    sh(cmd)
    meta = {"title": s["title"], "description": s.get("description", ""), "tags": s.get("tags", []),
            "duration": round(total, 1), "file": out.name, "cover": s.get("cover", ""),
            "made_for_kids": bool(s.get("made_for_kids")), "story": bool(s.get("story")), "aspect": "16:9" if W > H else "9:16"}
    out.with_suffix(".json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"✅ {out} ({total:.1f}초)")


if __name__ == "__main__":
    main()
