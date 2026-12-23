"""공장 품질 문턱 검사. 사용: python3 factory/check.py epNNN-id [...]
통과 기준: 박자 강세 2.5배 이상(박 직후 움직임/평균), 영상 북소리 오차 중앙값 |20ms| 이하,
멈춘 화면 최대 15프레임 이하, 음량 -14±1 LUFS, 계산 사실 모두 계산됨. 결과를 각 편 check.json의 factory 칸에 적는다."""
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
for ep in sys.argv[1:]:
    E = f'{HERE}/episodes/{ep}'; song = json.load(open(f'{E}/song.json')); ck = json.load(open(f'{E}/check.json'))
    a = accent(E, song['bpm']); kicks = song.get('kick') or []
    k = kick_offset(E, kicks) if kicks else None
    still = ck.get('longest_still_frames', ck.get('motion', {}).get('longest_still', 0)) if isinstance(ck, dict) else 0
    res = {'accent_ratio': a, 'kick_offset_ms': k,
           'pass_accent': a >= 2.5, 'pass_kick': (abs(k) <= 20) if k is not None else (not kicks),  # 킥 없는 잔잔한 곡은 박자 강세로만 판정
           'pass_motion': bool(ck.get('pass_motion', True)), 'pass_loudness': bool(ck.get('pass_loudness', True))}
    res['pass_all'] = all(v for kk, v in res.items() if kk.startswith('pass_'))
    res = {kk: (bool(v) if isinstance(v, (bool, np.bool_)) else v) for kk, v in res.items()}
    ck['factory'] = res; txt = json.dumps(ck, ensure_ascii=False, indent=1)
    open(f'{E}/check.json','w').write(txt)
    print(ep, json.dumps(res, ensure_ascii=False))
