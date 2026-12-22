"""화면 마무리: 자막을 아래로 내리고(빈 곳은 같은 장면을 흐리게 채움) 끝에 좋아요·댓글·구독 장면을 붙인다.
python finish.py 원본.mp4 결과.mp4 [--shift 300] [--like 용서한다면] [--comment "절대 안 한다면"]
자막 기본 위치(민님 2026-12-22 '너무 가려, 아래로'): 중심 약 y=1380 (쇼츠 아래 버튼·설명에 안 가리는 선).
렌더러에서 자막을 처음부터 그 위치에 그리면 --shift 0 으로 쓴다."""
import argparse, subprocess
from pathlib import Path
FONT = str(Path(__file__).resolve().parent.parent / "shorts_factory/assets/BlackHanSans.ttf")
TOP = 330  # 원본 위쪽 제목 띠 높이

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src"); ap.add_argument("out")
    ap.add_argument("--shift", type=int, default=300)
    ap.add_argument("--like", default="용서한다면"); ap.add_argument("--comment", default="절대 안 한다면")
    ap.add_argument("--sub", default="구독하고 다음 썰 보기")
    ap.add_argument("--end", type=float, default=6.5, help="끝 장면 길이(초)")
    a = ap.parse_args()
    dur = float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",a.src]))
    S, H = a.shift, 1920
    # 제목 띠 + (흐린 배경 위에) 장면을 S만큼 내려 놓음 → 박힌 자막도 S만큼 내려감
    lay = (f"split=3[t][s][g];[t]crop=1080:{TOP}:0:0[top];"
           f"[g]crop=1080:{H-TOP}:0:{TOP},scale=1080:{H-TOP},boxblur=30:3,eq=brightness=-0.15[bgb];"
           f"[s]crop=1080:{H-TOP-S}:0:{TOP}[scn];"
           f"[bgb][scn]overlay=0:{S}[body];[top][body]vstack,setsar=1")
    e0 = max(0, dur - (a.end * 0.68)); seg = dur - e0  # 끝 장면: 마지막 부분 거꾸로 + 앞으로(움직이는 화면)
    py = 940 + S  # 패널이 박힌 자막을 덮는 위치
    cta = (f"drawbox=x=50:y={py}:w=980:h=480:color=0x101018@1:t=fill,drawbox=x=50:y={py}:w=980:h=480:color=0xFFD93D@0.9:t=6,"
           f"drawtext=fontfile={FONT}:text='{a.like}':fontsize=84:fontcolor=white:borderw=6:bordercolor=black:x=110:y={py+45}:alpha='min(1,t/0.2)',"
           f"drawtext=fontfile={FONT}:text='좋아요':fontsize=106:fontcolor=0xFFD93D:borderw=7:bordercolor=black:x=650:y={py+32}:alpha='min(1,t/0.2)',"
           f"drawtext=fontfile={FONT}:text='{a.comment}':fontsize=84:fontcolor=white:borderw=6:bordercolor=black:x=110:y={py+185}:alpha='if(lt(t,1.6),0,min(1,(t-1.6)/0.2))',"
           f"drawtext=fontfile={FONT}:text='댓글':fontsize=106:fontcolor=0x5EC8FF:borderw=7:bordercolor=black:x=740:y={py+172}:alpha='if(lt(t,1.6),0,min(1,(t-1.6)/0.2))',"
           f"drawbox=x=200:y={py+330}:w=680:h=120:color=0xE62117@1:t=fill:enable='gte(t,3.6)',"
           f"drawtext=fontfile={FONT}:text='{a.sub}':fontsize=70:fontcolor=white:x=(w-text_w)/2:y={py+355}:enable='gte(t,3.6)'")
    fwd = a.end - seg
    fc = (f"[0:v]split=3[a][b][c];[a]{lay}[main];"
          f"[b]trim=start={e0}:end={dur},setpts=PTS-STARTPTS,reverse[r];[c]trim=start={e0}:end={e0+fwd},setpts=PTS-STARTPTS[f];"
          f"[r][f]concat=n=2:v=1:a=0,{lay},{cta}[ext];[main][ext]concat=n=2:v=1:a=0[v]")
    subprocess.run(["ffmpeg","-v","error","-y","-i",a.src,"-filter_complex",fc,"-map","[v]","-c:v","libx264","-preset","medium","-crf","19","-pix_fmt","yuv420p","-r","30",a.out], check=True)
    print(a.out, round(dur + a.end, 2))

if __name__ == "__main__":
    main()
