#!/usr/bin/env python3
"""로블록스 스토리 쇼츠 조립기.
episodes/epXX.json + clips/<id>.mp4(로블록스 스튜디오에서 녹화한 장면) -> out/epXX.mp4 (1080x1920)

  python tools/assemble.py episodes/ep01.json            # 목소리 만들고 영상 조립
  python tools/assemble.py episodes/ep01.json --voice none   # 목소리 없이(자막 길이로) 시험
  python tools/assemble.py episodes/ep01.json --voice wav    # voice/<id>.wav 를 직접 넣어 둔 경우

목소리(--voice):
  sapi : 윈도우 기본 한국어 음성(무료, PC 안에서만 돌아감)
  edge : edge-tts 설치돼 있으면 사용 (pip install edge-tts)
  wav  : 다른 곳(구글 AI 스튜디오 등)에서 만든 voice/<장면id>.wav 사용
  none : 무음, 글자 수로 길이 계산
장면 영상이 없으면 어두운 화면에 장면 설명을 띄운 임시 화면을 씁니다.
"""
import argparse, json, os, shutil, subprocess, sys, tempfile, textwrap
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
ROOT = Path(__file__).resolve().parent.parent
FONT_CANDIDATES = [
    r"C:\Windows\Fonts\malgunbd.ttf", r"C:\Windows\Fonts\malgun.ttf",
    "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
    "/System/Library/Fonts/AppleSDGothicNeo.ttc",
]

def font(size):
    for f in FONT_CANDIDATES:
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()

def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit("명령 실패: " + " ".join(map(str, cmd))[:300] + "\n" + r.stderr[-800:])
    return r.stdout

def duration(path):
    out = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)])
    return float(out.strip())

def wrap(text, width=13):
    return "\n".join(textwrap.wrap(text, width=width, break_long_words=True))

def outlined(draw, xy, text, fnt, fill, stroke=8):
    draw.multiline_text(xy, text, font=fnt, fill=fill, anchor="mm", align="center",
                        stroke_width=stroke, stroke_fill=(0, 0, 0), spacing=18)

HL_DEFAULT = ["무색", "불", "얼음", "빛", "바람", "물", "구슬", "금색", "1퍼센트", "투명인간", "백 년", "최강", "복사", "약해졌지"]


def caption_png(scene, path):
    """굵은 자막: 큰 글씨 + 두꺼운 외곽선 + 핵심 단어 노란색 + 화자 이름표."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    f = font(86)
    hl = scene.get("hl", HL_DEFAULT)
    lines = textwrap.wrap(scene["line"], width=12, break_long_words=True)
    lh = 112
    y0 = int(H * 0.775) - (len(lines) - 1) * lh // 2
    if scene.get("speaker"):
        lab = font(58)
        tw = d.textlength(scene["speaker"], font=lab)
        ly = y0 - 112
        d.rounded_rectangle([W // 2 - tw / 2 - 30, ly - 42, W // 2 + tw / 2 + 30, ly + 42], radius=22,
                            fill=(255, 205, 40, 245), outline=(0, 0, 0, 255), width=5)
        d.text((W // 2, ly), scene["speaker"], font=lab, fill=(25, 20, 15), anchor="mm")
    for li, line in enumerate(lines):
        y = y0 + li * lh
        x = W / 2 - d.textlength(line, font=f) / 2
        # 글자 단위로 색 정하기 (핵심 단어는 노랑)
        colors = [(255, 255, 255)] * len(line)
        for word in hl:
            st = line.find(word)
            while st >= 0:
                for i in range(st, st + len(word)):
                    colors[i] = (255, 222, 60)
                st = line.find(word, st + 1)
        d.text((x, y), line, font=f, fill=(0, 0, 0), anchor="lm", stroke_width=13, stroke_fill=(0, 0, 0))
        cx = x
        i = 0
        while i < len(line):
            j = i
            while j < len(line) and colors[j] == colors[i]:
                j += 1
            seg = line[i:j]
            d.text((cx, y), seg, font=f, fill=colors[i], anchor="lm")
            cx += d.textlength(seg, font=f)
            i = j
    if scene.get("caption_top"):
        outlined(d, (W // 2, int(H * 0.085)), scene["caption_top"], font(62), (255, 214, 64), stroke=9)
    img.save(path)


def placeholder_png(scene, path):
    img = Image.new("RGB", (W, H), (18, 20, 32))
    d = ImageDraw.Draw(img)
    d.multiline_text((W // 2, int(H * 0.35)), "[장면 " + scene["id"] + "]\n" + wrap(scene.get("shot", ""), 16),
                     font=font(52), fill=(140, 150, 190), anchor="mm", align="center", spacing=14)
    img.save(path)

def make_voice(scene, backend, cfg, tmp):
    wav = tmp / f"{scene['id']}.wav"
    text = scene["line"]
    if backend == "wav":
        src = ROOT / "voice" / cfg.get("dir", "") / f"{scene['id']}.wav"
        if not src.exists():
            sys.exit(f"voice/{scene['id']}.wav 가 없어요")
        shutil.copy(src, wav)
    elif backend == "sapi":
        ps = (
            "Add-Type -AssemblyName System.Speech;"
            "$s=New-Object System.Speech.Synthesis.SpeechSynthesizer;"
            "$v=$s.GetInstalledVoices()|?{$_.VoiceInfo.Culture.Name -eq 'ko-KR'}|select -First 1;"
            "if($v){$s.SelectVoice($v.VoiceInfo.Name)};"
            f"$s.Rate={int(cfg.get('rate', 0))};"
            f"$s.SetOutputToWaveFile('{wav}');"
            f"$s.Speak([IO.File]::ReadAllText('{tmp / 'line.txt'}'));$s.Dispose()"
        )
        (tmp / "line.txt").write_text(text, encoding="utf-8-sig")
        run(["powershell", "-NoProfile", "-Command", ps])
    elif backend == "edge":
        mp3 = tmp / f"{scene['id']}.mp3"
        voice = cfg.get("edge_voices", {}).get(scene.get("speaker", ""), cfg.get("edge_voice", "ko-KR-InJoonNeural"))
        run([sys.executable, "-m", "edge_tts", "--voice", voice,
             "--text", text, "--write-media", str(mp3)])
        run(["ffmpeg", "-y", "-v", "error", "-i", str(mp3), str(wav)])
    else:  # none
        secs = max(2.0, len(text) * 0.13)
        run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
             "-t", f"{secs:.2f}", str(wav)])
    return wav

def build_scene(scene, wav, tmp):
    dur = duration(wav) + 0.25
    cap = tmp / f"{scene['id']}_cap.png"
    caption_png(scene, cap)
    clip = None
    for ext in (".mp4", ".mov", ".mkv", ".webm"):
        p = ROOT / "clips" / (scene["id"] + ext)
        if p.exists():
            clip = p
            break
    out = tmp / f"{scene['id']}.mp4"
    vf_fit = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1,fps=30"
    if clip:
        src = ["-stream_loop", "-1", "-i", str(clip)]
    else:
        ph = tmp / f"{scene['id']}_ph.png"
        placeholder_png(scene, ph)
        src = ["-loop", "1", "-i", str(ph)]
    run(["ffmpeg", "-y", "-v", "error", *src, "-i", str(cap), "-i", str(wav),
         "-filter_complex", f"[0:v]{vf_fit}[b];[b][1:v]overlay=0:0[v];[2:a]apad[a]",
         "-map", "[v]", "-map", "[a]", "-t", f"{dur:.2f}",
         "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-ar", "44100", "-ac", "2", str(out)])
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("episode")
    ap.add_argument("--voice", choices=["sapi", "edge", "wav", "none"])
    ap.add_argument("--music", help="배경음 파일(무료 음원), 작게 깔림")
    a = ap.parse_args()
    ep = json.loads(Path(a.episode).read_text(encoding="utf-8"))
    backend = a.voice or ep.get("voice", {}).get("backend", "none")
    tmp = Path(tempfile.mkdtemp(prefix="rss_"))
    parts = []
    for sc in ep["scenes"]:
        wav = make_voice(sc, backend, ep.get("voice", {}), tmp)
        parts.append(build_scene(sc, wav, tmp))
        print("장면 완료:", sc["id"])
    lst = tmp / "list.txt"
    lst.write_text("".join(f"file '{p.as_posix()}'\n" for p in parts), encoding="utf-8")
    (ROOT / "out").mkdir(exist_ok=True)
    final = ROOT / "out" / f"ep{ep['episode']:02d}.mp4"
    joined = tmp / "joined.mp4"
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(joined)])
    if a.music:
        run(["ffmpeg", "-y", "-v", "error", "-i", str(joined), "-stream_loop", "-1", "-i", a.music,
             "-filter_complex", "[1:a]volume=0.12[m];[0:a][m]amix=inputs=2:duration=first[a]",
             "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", str(final)])
    else:
        shutil.copy(joined, final)
    total = duration(final)
    print(f"완성: {final}  ({total:.1f}초)")
    if total > 180:
        print("주의: 3분이 넘어서 쇼츠로 안 올라갈 수 있어요")
    shutil.rmtree(tmp, ignore_errors=True)

if __name__ == "__main__":
    main()
