"""한 편 묶음 만들기: 노래 → 영상(노래 박자에 맞춤) → 점검 → 썸네일 → 올리기용 글(제목·설명·태그).
사용: python3 make_package.py episodes/ep001-heart
결과: 폴더 안에 song.wav/json, beat.mp3, video.mp4, thumb.png, upload.txt, check.json"""
import sys, os, json, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
ep = os.path.abspath(sys.argv[1]); spec = json.load(open(os.path.join(ep, 'spec.json')))
py = sys.executable

def run(cmd, env=None):
    r = subprocess.run(cmd, capture_output=True, text=True, env={**os.environ, **(env or {})})
    if r.returncode: print(r.stdout, r.stderr); sys.exit(1)
    return r.stdout

# 1) 노래 따로 만들기
s = spec['song']; song = os.path.join(ep, 'song')
shared = os.path.join(HERE, 'beats', os.path.basename(ep), 'beat')   # 비트 스레드가 만든 비트가 있으면 그걸 씀
if s.get('use_shared_beat', True) and os.path.exists(shared + '.json'):
    import shutil; shutil.copy(shared + '.wav', song + '.wav'); shutil.copy(shared + '.json', song + '.json')
else:
    run([py, os.path.join(ROOT, 'music_make.py'), song, '--bpm', str(s['bpm']), '--bars', str(s['bars']), '--style', s['style'], '--seed', str(s['seed'])])
# 2) 영상: 장면 코드가 노래 박자표(song.json)를 읽어 움직임을 맞춤
video = os.path.join(ep, 'video.mp4'); env = {'SONG': song}
if spec.get('episode_module'):
    env['EP'] = spec['episode_module']; run([py, os.path.join(ROOT, 'dp_render.py'), video], env)
else:
    run([py, os.path.join(ROOT, spec['renderer']), video], env)
# 소리 크기 -14 LUFS 근처로
def lufs(f):
    o = subprocess.run(['ffmpeg', '-i', f, '-af', 'loudnorm=print_format=summary', '-f', 'null', '-'], capture_output=True, text=True).stderr
    li = [l for l in o.splitlines() if 'Input Integrated' in l][0]; tp = [l for l in o.splitlines() if 'Input True Peak' in l][0]
    return float(li.split()[-2]), float(tp.split()[-2])
L, TP = lufs(video)
tmp = video + '.tmp.mp4'
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', video, '-c:v', 'copy', '-af', f'volume={-14 - L:.2f}dB,alimiter=limit=0.82:level=false', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', tmp], check=True)
os.replace(tmp, video); L, TP = lufs(video)
lim = 0.82
for _ in range(3):   # 꼭짓점이 -1dB를 넘으면 리미터를 낮춰 다시
    if TP < -1: break
    lim *= 0.85
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', video, '-c:v', 'copy', '-af', f'volume={-14 - L:.2f}dB,alimiter=limit={lim:.3f}:level=false', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', tmp], check=True)
    os.replace(tmp, video); L, TP = lufs(video)
# 3) 점검: 멈춘 화면, 소리, 계산 사실
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', video, '-vf', 'scale=135:240', '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], capture_output=True).stdout
v = np.frombuffer(raw, np.uint8).reshape(-1, 240, 135).astype(float); d = np.abs(np.diff(v, axis=0)).mean((1, 2))
# 0.5초 넘게 거의 안 움직이면 실패
run_still = 0; worst = 0
for x in d:
    run_still = run_still + 1 if x < 0.05 else 0; worst = max(worst, run_still)
calcs = [{'claim': f['claim'], 'calc': f['calc'], 'value': round(eval(f['calc'], {}), 3)} for f in spec['facts'] if f.get('calc')]
check = {'loudness_lufs': L, 'true_peak_db': TP, 'frames': len(v), 'longest_still_frames': worst,
         'pass_motion': worst < 15, 'pass_loudness': abs(L + 14) < 1 and TP < -1, 'calcs': calcs,
         'needs_cross_ai_review': True}
json.dump(check, open(os.path.join(ep, 'check.json'), 'w'), ensure_ascii=False, indent=1)
# 4) 썸네일: 장면 한 장 + 큰 글자(썸네일만 정지 그림)
fr = spec['thumb']['frame']; png = os.path.join(ep, 'thumb.png')
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-ss', f'{fr/30:.3f}', '-i', video, '-frames:v', '1', png], check=True)
im = Image.open(png).convert('RGB'); dr = ImageDraw.Draw(im)
im.paste((10, 16, 36), (0, 0, 1080, 584))
for i, (txt, col) in enumerate([(spec['thumb']['line1'], (255, 255, 255)), (spec['thumb']['line2'], (255, 216, 74))]):
    sz = 132   # 다른 언어처럼 긴 줄은 폭(1020px)에 맞을 때까지 글자를 줄임
    while True:
        f = ImageFont.truetype('/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc', sz, index=1); w = dr.textlength(txt, font=f)
        if w <= 1020 or sz <= 60: break
        sz -= 6
    x = (1080 - w) / 2; y = 120 + i * 180 + (132 - sz) // 2
    for dx, dy in [(-8, 0), (8, 0), (0, -8), (0, 8), (8, 8)]: dr.text((x + dx, y + dy), txt, font=f, fill=(5, 6, 14))
    dr.text((x, y), txt, font=f, fill=col)
im.save(png)
# 4-2) 비트: 노래만 따로 받을 수 있게 beat.mp3 (-14 LUFS)
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', song + '.wav', '-af', 'loudnorm=I=-14:TP=-1:LRA=11', '-ar', '44100', '-c:a', 'libmp3lame', '-b:a', '192k', os.path.join(ep, 'beat.mp3')], check=True)
# 5) 올리기용 글
tags = spec['tags']
up = [spec['title'], '', *spec['description'], '', spec.get('sources_label', '출처'), *[f"• {x['claim']}: {x['source'] if x['source'] != '계산' else x['calc'].replace('**', '^').replace('*', '×')}" for x in spec['facts']], '', ' '.join('#' + t for t in tags)]
open(os.path.join(ep, 'upload.txt'), 'w').write('\n'.join(up))
print(json.dumps(check, ensure_ascii=False))
