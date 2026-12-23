"""쇼츠 성장 규칙 검사(영상 파일만 보고 잼). 사용: python3 check_growth.py video.mp4 [--channel beatmachine]
잼: 첫 소리 시각, 첫 움직임 시각, 길이, 멈춘 화면 최장, 끝 3초 소리, 첫·끝 화면 닮음(반복 재생 이음새), 음량 LUFS.
결과 JSON을 출력하고, 같은 폴더에 growth_check.json 저장."""
import json, subprocess, sys, os, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
RULES = json.load(open(os.path.join(HERE, 'rules.json')))

def probe_dur(p):
    o = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p], capture_output=True, text=True).stdout
    return float(o.strip())

def audio(p, sr=22050):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-ac', '1', '-ar', str(sr), '-f', 'f32le', '-'], capture_output=True).stdout
    return np.frombuffer(raw, np.float32), sr

def frames(p, w=90, h=160, fps=30):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-vf', f'fps={fps},scale={w}:{h}', '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w).astype(float)

def lufs(p):
    o = subprocess.run(['ffmpeg', '-hide_banner', '-i', p, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
    m = re.findall(r'I:\s+(-?[\d.]+) LUFS', o)
    return float(m[-1]) if m else None

def check(p, channel='common'):
    com = RULES['common']; ch = RULES['channels'].get(channel, {})
    lo, hi = ch.get('length_s', com['length_s']['target'])
    dur = probe_dur(p)
    x, sr = audio(p)
    win = int(0.01 * sr); rms = np.sqrt(np.convolve(x ** 2, np.ones(win) / win, 'same'))
    on = np.nonzero(rms > 0.02)[0]
    first_sound = float(on[0] / sr) if len(on) else None
    tail = rms[-3 * sr:]; tail_ok = float((tail > 0.02).mean())
    F = frames(p)
    d = np.abs(np.diff(F, axis=0)).mean((1, 2))
    mv = np.nonzero(d > 0.3)[0]
    first_motion = float((mv[0] + 1) / 30) if len(mv) else None
    still = 0; run = 0
    for v in d:
        run = run + 1 if v < 0.05 else 0; still = max(still, run)
    loop_diff = float(np.abs(F[0] - F[-1]).mean())
    L = lufs(p)
    res = {
        'duration_s': round(dur, 2), 'first_sound_s': first_sound, 'first_motion_s': first_motion,
        'longest_still_frames': int(still), 'end3s_sound_ratio': round(tail_ok, 2),
        'loop_seam_diff': round(loop_diff, 1), 'lufs': L,
        'pass_length': lo <= dur <= max(hi, com['length_s']['max']) if dur >= com['length_s']['min'] else False,
        'pass_first_sound': first_sound is not None and first_sound <= com['hook']['first_sound_max_s'],
        'pass_first_motion': first_motion is not None and first_motion <= com['hook']['first_motion_max_s'],
        'pass_no_still': still <= 15,
        'pass_end_sound': tail_ok >= 0.5,
        'pass_loop': loop_diff <= 18,
        'pass_loudness': L is not None and abs(L + 14) <= 1.0,
    }
    res['pass_all'] = all(v for k, v in res.items() if k.startswith('pass_'))
    # 2026-12-23 추가 자동 검수(qa_*): pass_all 에는 안 넣음
    try:
        import qa_extra
        tl = os.path.join(os.path.dirname(os.path.abspath(p)), os.path.splitext(os.path.basename(p))[0] + '_timeline.json')
        q = qa_extra.check(p, tl if os.path.exists(tl) else None)
        res.update({k: v for k, v in q.items() if k.startswith('qa_') or k in ('peak_db', 'cut_gap_max_s', 'cut_gap_mean_s', 'dead_air', 'line_starts_on_cut', 'line_starts')})
    except Exception as e:
        res['qa_error'] = str(e)
    res = {k: (bool(v) if isinstance(v, (bool, np.bool_)) else v) for k, v in res.items()}
    return res

if __name__ == '__main__':
    p = sys.argv[1]; chn = sys.argv[sys.argv.index('--channel') + 1] if '--channel' in sys.argv else 'common'
    r = check(p, chn)
    json.dump(r, open(os.path.join(os.path.dirname(os.path.abspath(p)), 'growth_check.json'), 'w'), ensure_ascii=False, indent=1)
    print(json.dumps(r, ensure_ascii=False))
