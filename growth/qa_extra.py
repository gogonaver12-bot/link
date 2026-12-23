"""추가 영상 검사 (2026-12-23, 얼굴 없는 쇼츠 작업법 영상 6편에서 뽑은 '자동 검수' 단계).
사용: python3 qa_extra.py video.mp4 [--timeline video_timeline.json]
check_growth.py 의 pass_all 은 건드리지 않고, qa_* 값과 qa_all 만 따로 냄(다른 공장 검사 안 깨지게).

잼:
 - qa_format     : 1080x1920, 29fps 이상 (프리 쇼츠 연구소: 1080·H264·30fps 내보내기)
 - qa_dead_air   : 처음 1초·끝 3초 빼고 0.6초 넘는 완전 무음 없음 (AI 검수가 '나레이션 크게 비는 구간' 확인)
 - qa_no_clip    : 최대 피크 < -0.5 dBFS (AI 검수가 '음량 클리핑 없음' 확인)
 - qa_cut_pace   : 화면 전환(컷) 사이 최장 3.5초 이하, 평균 2.6초 이하 (자막 2초마다 + 컷도 같이 바뀜)
 - qa_cut_on_line: 타임라인이 있으면, 대사(자막) 시작점의 60% 이상이 컷과 0.3초 안에 맞음
"""
import json, os, re, subprocess, sys
import numpy as np

def _ff(args):
    return subprocess.run(['ffmpeg', '-hide_banner', '-nostats'] + args, capture_output=True, text=True).stderr

def probe(p):
    o = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
                        'stream=width,height,r_frame_rate:format=duration', '-of', 'json', p],
                       capture_output=True, text=True).stdout
    j = json.loads(o); s = j['streams'][0]
    n, d = s['r_frame_rate'].split('/')
    return int(s['width']), int(s['height']), float(n) / float(d), float(j['format']['duration'])

def dead_air(p, dur, noise_db=-45, min_s=0.6):
    err = _ff(['-i', p, '-af', f'silencedetect=noise={noise_db}dB:d={min_s}', '-f', 'null', '-'])
    starts = [float(x) for x in re.findall(r'silence_start: (-?[\d.]+)', err)]
    ends = [float(x) for x in re.findall(r'silence_end: ([\d.]+)', err)]
    gaps = []
    for i, s in enumerate(starts):
        e = ends[i] if i < len(ends) else dur
        if s > 1.0 and e < dur - 3.0:
            gaps.append([round(s, 2), round(e, 2)])
    return gaps

def peak_db(p):
    err = _ff(['-i', p, '-af', 'astats=measure_overall=Peak_level:measure_perchannel=none', '-f', 'null', '-'])
    m = re.findall(r'Peak level dB:\s*(-?[\d.inf]+)', err)
    try:
        return float(m[-1])
    except (IndexError, ValueError):
        return None

def cuts(p, w=72, h=128, fps=30, thr=None):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-vf', f'fps={fps},scale={w}:{h}', '-f', 'rawvideo',
                          '-pix_fmt', 'gray', '-'], capture_output=True).stdout
    F = np.frombuffer(raw, np.uint8).reshape(-1, h, w).astype(np.float32)
    d = np.abs(np.diff(F, axis=0)).mean((1, 2))
    # 컷 = 직전 프레임 변화보다 확 튀는 프레임 (움직이는 카메라·입자와 구분)
    base = np.convolve(d, np.ones(9) / 9, 'same')
    if thr is None:
        thr = max(6.0, float(np.percentile(d, 90)))
    idx = np.nonzero((d > thr) & (d > base * 2.2))[0]
    out, last = [], -99
    for i in idx:
        if i - last > 6:          # 0.2초 안 연속 튐은 한 컷
            out.append(round((i + 1) / fps, 2)); last = i
    return out

def check(p, timeline=None):
    W, H, fps, dur = probe(p)
    res = {'w': W, 'h': H, 'fps': round(fps, 2), 'duration_s': round(dur, 2)}
    res['qa_format'] = (W, H) == (1080, 1920) and fps >= 29
    gaps = dead_air(p, dur); res['dead_air'] = gaps; res['qa_dead_air'] = not gaps
    pk = peak_db(p); res['peak_db'] = pk; res['qa_no_clip'] = pk is not None and pk < -0.5
    c = cuts(p); res['cuts'] = len(c)
    pts = [0.0] + c + [dur]
    # 끝 장면(구독·댓글 판, 마지막 4.5초 안에서 시작)은 글자 화면이라 컷 간격에서 뺌
    if len(pts) > 2 and pts[-2] >= dur - 4.5:
        pts = pts[:-1]
    segs = np.diff(pts)
    res['cut_gap_max_s'] = round(float(segs.max()), 2); res['cut_gap_mean_s'] = round(float(segs.mean()), 2)
    res['qa_cut_pace'] = segs.max() <= 3.5 and segs.mean() <= 2.6
    if timeline and os.path.exists(timeline):
        sp = json.load(open(timeline)).get('spans', [])
        starts = [s[0] for s in sp[1:]]
        hit = sum(1 for s in starts if any(abs(s - x) <= 0.3 for x in c))
        res['line_starts'] = len(starts); res['line_starts_on_cut'] = hit
        res['qa_cut_on_line'] = (hit / max(1, len(starts))) >= 0.6
    res['qa_all'] = all(v for k, v in res.items() if k.startswith('qa_'))
    return {k: (bool(v) if isinstance(v, (bool, np.bool_)) else v) for k, v in res.items()}

if __name__ == '__main__':
    p = sys.argv[1]
    tl = sys.argv[sys.argv.index('--timeline') + 1] if '--timeline' in sys.argv else None
    if tl is None:
        guess = os.path.join(os.path.dirname(os.path.abspath(p)), os.path.splitext(os.path.basename(p))[0] + '_timeline.json')
        tl = guess if os.path.exists(guess) else None
    r = check(p, tl)
    print(json.dumps(r, ensure_ascii=False))
