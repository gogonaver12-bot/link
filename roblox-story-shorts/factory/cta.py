"""끝 장면에 좋아요·댓글·구독 유도 패널을 얹는다(움직이는 장면 위, 소리 그대로).
python factory/cta.py in.mp4 out.mp4 --like 본다면 --comment "안 본다면" --last 4.6"""
import argparse, json, subprocess
from pathlib import Path
FONT = str(Path(__file__).resolve().parents[2] / "shorts_factory/assets/BlackHanSans.ttf")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src"); ap.add_argument("out")
    ap.add_argument("--like"); ap.add_argument("--comment"); ap.add_argument("--ep", help="장면 JSON: cta 문구와 끝 장면 길이")
    ap.add_argument("--sub", default="구독하고 다음 썰 보기")
    ap.add_argument("--last", type=float, default=4.6)
    a = ap.parse_args()
    if a.ep:

        e = json.loads(Path(a.ep).read_text(encoding="utf-8"))
        a.like, a.comment = e["cta"]; a.last = e["scenes"][-1]["rec"]
        IC = e.get("style2") == "infocard"
    else:
        IC = False
    dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", a.src]))
    t0 = max(0.0, dur - a.last)
    py = 640
    T = lambda d: f"t-{t0 + d:.2f}"
    on = lambda d: f"gte(t,{t0 + d:.2f})"
    al = lambda d: f"alpha='min(1,max(0,({T(d)})/0.2))'"
    vf = (f"drawbox=x=40:y={py}:w=860:h=420:color=0x101018@1:t=fill:enable='{on(0)}',"
          f"drawbox=x=40:y={py}:w=860:h=420:color=0xFFD93D@0.95:t=6:enable='{on(0)}',"
          f"drawtext=fontfile={FONT}:text='{a.like}':fontsize=72:fontcolor=white:borderw=6:bordercolor=black:x=80:y={py + 40}:enable='{on(0)}':{al(0)},"
          f"drawtext=fontfile={FONT}:text='좋아요':fontsize=92:fontcolor=0xFFD93D:borderw=7:bordercolor=black:x=870-tw:y={py + 30}:enable='{on(0)}':{al(0)},"
          f"drawtext=fontfile={FONT}:text='{a.comment}':fontsize=72:fontcolor=white:borderw=6:bordercolor=black:x=80:y={py + 165}:enable='{on(1.2)}':{al(1.2)},"
          f"drawtext=fontfile={FONT}:text='댓글':fontsize=92:fontcolor=0x5EC8FF:borderw=7:bordercolor=black:x=870-tw:y={py + 155}:enable='{on(1.2)}':{al(1.2)},"
          + (f"drawbox=x=170:y={py + 290}:w=600:h=100:color=0xFF8A2A@1:t=fill:enable='{on(2.4)}',"
             f"drawtext=fontfile={FONT}:text='구독 + 댓글':fontsize=64:fontcolor=white:x=470-text_w/2:y={py + 308}:enable='{on(2.4)}'" if IC else
             f"drawbox=x=130:y={py + 290}:w=680:h=100:color=0xE62117@1:t=fill:enable='{on(2.4)}',"
             f"drawtext=fontfile={FONT}:text='{a.sub}':fontsize=60:fontcolor=white:x=470-text_w/2:y={py + 310}:enable='{on(2.4)}'")
          + f",drawtext=fontfile={FONT}:text='블록sull':fontsize=24:fontcolor=white@0.16:x=36:y=h-66")
    if dur > 26:   # 가운데 구독 한 번(성장 규칙 midroll_cta, 18초)
        m0, m1 = 18.0, 20.6
        vf += (f",drawbox=x=250:y=470:w=440:h=84:color=0xE62117@0.92:t=fill:enable='between(t,{m0},{m1})',"
               f"drawtext=fontfile={FONT}:text='구독하면 다음 편 알림':fontsize=46:fontcolor=white:x=470-text_w/2:y=490:"
               f"enable='between(t,{m0},{m1})':alpha='min(1,(t-{m0})/0.2)*min(1,({m1}-t)/0.2)'")
    m = subprocess.run(["ffmpeg", "-hide_banner", "-i", a.src, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    if "{" not in m:   # 소리 없는 시험 클립
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.src, "-vf", vf, "-c:v", "libx264", "-preset", "medium", "-crf", "19",
                        "-pix_fmt", "yuv420p", "-an", a.out], check=True)
        print(a.out, round(dur, 2)); return
    j = json.loads(m[m.rindex("{"):m.rindex("}") + 1])
    ln = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:"
          f"measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true,alimiter=limit=0.84:level=false")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.src, "-vf", vf, "-af", ln, "-ar", "48000", "-c:v", "libx264", "-preset", "medium",
                    "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", a.out], check=True)
    print(a.out, round(dur, 2))

if __name__ == "__main__":
    main()
