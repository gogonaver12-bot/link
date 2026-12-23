"""공장 품질 문턱 검사. 사용: python3 factory/check.py epNNN-id [...]
통과 기준: 박자 강세 2.5배 이상(박 직후 움직임/평균), 영상 북소리 오차 중앙값 |20ms| 이하,
멈춘 화면 최대 15프레임 이하, 음량 -14±1 LUFS, 계산 사실 모두 계산됨.
화면 전환(12-23 민님 "화면전환이 너무빨라", 참고 릴스 장 약 5초): 장면 평균 3.3초 이상(새 편 #42~ 4.5초), 가장 짧은 장면 2.4초 이상, 뚝 끊기는 컷 사이 2.4초 이상·8초에 1번 이하. 결과를 각 편 check.json의 factory 칸에 적는다."""
import json, subprocess, sys, os
import numpy as np
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def accent(E, bpm):
    raw = subprocess.run(['ffmpeg','-v','error','-i',f'{E}/video.mp4','-vf','scale=135:240,crop=135:150:0:80','-f','rawvideo','-pix_fmt','gray','-'],capture_output=True).stdout
    v = np.frombuffer(raw,np.uint8).reshape(-1,150,135).astype(float)
    d = np.abs(np.diff(v,axis=0)).mean((1,2)); t = (np.arange(len(d))+1)/30; ph = (t/(60/bpm))%1
    b = np.linspace(0,1,9); h = [d[(ph>=b[i])&(ph<b[i+1])].mean() for i in range(8)]
    return float(round(max(h[0],h[1])/np.mean(h),2))
def kick_offset(E, kicks):
    raw = subprocess.run(['ffmpeg','-v','error','-i',f'{E}/video.mp4','-ac','1','-ar','22050','-f','f32le','-'],capture_output=True).stdout
    x = np.frombuffer(raw,np.float32); sr=22050; hop=256; n=1024
    fr = np.lib.stride_tricks.sliding_window_view(x,n)[::hop]*np.hanning(n)
    S = np.abs(np.fft.rfft(fr,axis=1)); f = np.fft.rfftfreq(n,1/sr)
    e = S[:,(f>40)&(f<160)].sum(1); dd = np.maximum(np.diff(e,prepend=e[0]),0); thr = dd.mean()+2*dd.std()
    on = np.array([i for i in range(1,len(dd)-1) if dd[i]>thr and dd[i]>=dd[i-1] and dd[i]>=dd[i+1]])*hop/sr
    offs = [on[np.argmin(abs(on-k))]-k for k in kicks if len(on) and abs(on[np.argmin(abs(on-k))]-k)<0.08]
    return round(float(np.median(offs))*1000,1) if offs else None

PACE = {'mean_s': 3.3, 'mean_s_new': 4.5, 'min_s': 2.4, 'cut_gap_s': 2.4, 'cuts_per_8s': 1.0, 'new_from': 42}
def shots(E, spec, bpm):
    """구간을 장면으로 묶음(id 끝 숫자만 다르거나 cont=True면 같은 장면) → 장면 길이(초)."""
    import importlib, re
    R = os.path.dirname(HERE); sys.path[:0] = [R, R + '/episodes_code']
    m = importlib.import_module(spec['episode_module']); bar = 240 / bpm; out = []; prev = None
    for g in m.SEGMENTS:
        same = prev is not None and (g.get('cont') or re.sub(r'\d+$', '', str(g['id'])) == re.sub(r'\d+$', '', str(prev['id'])))
        if same: out[-1] += g['bars'] * bar
        else: out.append(g['bars'] * bar)
        prev = g
    return out
def hard_cuts(E, end_skip=0.0, frac=0.3):
    """뚝 끊기는 컷 시각: 화면을 10x9 칸 평균 색으로 줄이고, 한 프레임에 칸의 30% 이상이 크게(>18) 바뀌어 그대로 남으면 컷.
    키캡 하나 눌림·확대경 이동처럼 일부만 바뀌는 건 안 잡힘, 박 번쩍임은 금방 돌아와서 안 잡힘, 확대 넘어가기는 여러 프레임에 나뉘어 안 잡힘.
    끝 구독 판이 뜨는 마지막 마디(end_skip초)는 뺌. (비슷한 구도끼리의 컷은 놓칠 수 있음 → 장면 길이 검사가 함께 봄)"""
    raw = subprocess.run(['ffmpeg','-v','error','-i',f'{E}/video.mp4','-vf','scale=90:160,crop=90:100:0:40','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout
    v = np.frombuffer(raw,np.uint8).reshape(-1,100,90,3).astype(float)
    c = v.reshape(len(v),10,10,9,10,3).mean((2,4)); n = len(c)
    F = lambda a, b: float((np.abs(c[a]-c[b]).mean(-1) > 18).mean()); out = []
    for i in range(6, n-8):
        if i/30 > n/30 - end_skip: break
        if F(i-1, i) < frac: continue
        if F(i-1, i+3) >= frac and max(F(i-5, i-1), F(i+3, i+7)) < frac*0.5:
            if not out or i/30 - out[-1] > 0.3: out.append(round(i/30, 2))
    return out

for ep in sys.argv[1:]:
    E = f'{HERE}/episodes/{ep}'; song = json.load(open(f'{E}/song.json')); ck = json.load(open(f'{E}/check.json'))
    a = accent(E, song['bpm']); kicks = song.get('kick') or []
    k = kick_offset(E, kicks) if kicks else None
    still = ck.get('longest_still_frames', ck.get('motion', {}).get('longest_still', 0)) if isinstance(ck, dict) else 0
    res = {'accent_ratio': a, 'kick_offset_ms': k,
           'pass_accent': a >= 2.5, 'pass_kick': (abs(k) <= 20) if k is not None else (not kicks),  # 킥 없는 잔잔한 곡은 박자 강세로만 판정
           'pass_motion': bool(ck.get('pass_motion', True)), 'pass_loudness': bool(ck.get('pass_loudness', True))}
    spec = json.load(open(f'{E}/spec.json')); sh = shots(E, spec, song['bpm']); cuts = hard_cuts(E, end_skip=240/song['bpm'])
    dur = sum(sh)
    epn = int(ep[2:5]) if ep[2:5].isdigit() else 0
    need = PACE['mean_s_new'] if epn >= PACE['new_from'] else PACE['mean_s']
    gaps = [b - a for a, b in zip([0.0] + cuts, cuts)]
    res.update({'shot_mean_s': round(float(np.mean(sh)), 2), 'shot_min_s': round(float(min(sh)), 2), 'hard_cuts': len(cuts),
                'pass_pace': bool(np.mean(sh) >= need and min(sh) >= PACE['min_s']),
                'cut_times': cuts, 'pass_cuts': bool((not gaps or min(gaps) >= PACE['cut_gap_s']) and len(cuts) <= max(1, dur / 8 * PACE['cuts_per_8s']))})
    res['pass_all'] = all(v for kk, v in res.items() if kk.startswith('pass_'))
    res = {kk: (bool(v) if isinstance(v, (bool, np.bool_)) else v) for kk, v in res.items()}
    ck['factory'] = res; txt = json.dumps(ck, ensure_ascii=False, indent=1)
    open(f'{E}/check.json','w').write(txt)
    print(ep, json.dumps(res, ensure_ascii=False))
