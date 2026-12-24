"""피아노 편(원리 #49, 소리 기계, 2세대 3D 도트, 속도 사다리 + 사건 세기 변형 2i). 단위 1 = 1cm.
실제 구조(그랜드 피아노 액션): 건반(지렛대, 밸런스 레일에서 돎) → 캡스턴 → 윕펜 → 잭이 망치 너클을 밀어 올림 →
렛오프 버튼에 잭 발끝이 닿으면 잭이 빠짐(이스케이프) → 망치는 혼자 날아가 줄을 치고 바로 튕겨 나옴 → 백체크가 잡음 →
리피티션 레버가 망치를 받쳐 건반을 다 떼지 않아도 다시 칠 수 있음(더블 이스케이프먼트). 건반 꼬리는 댐퍼를 들어 올림.
숫자: 키 딥 10mm(mmdigest 조율사), 망치~줄 거리 45~47mm·렛오프 1~3mm(KTH Askenfelt), 접촉 약 2ms(KTH, C4),
댐퍼는 망치보다 약 15ms 먼저 뜸·접촉 약 80ms 뒤 내려앉음(KTH), 잭은 1ms도 안 되게 먼저 빠짐(KTH), 라(A4) 440Hz(ISO 16),
같은 음 1초에 약 14번(야마하), 줄 약 230개·합계 약 20톤(야마하), 흰 건반 폭 23.5mm·검은 건반 13.7mm(위키백과).
치수 중 밸런스·캡스턴·윕펜 위치, 망치 자루 13.2cm는 보통 그랜드 액션 그림을 보고 맞춘 값(가정). 지렛대 비 = 47/10 = 4.7.
속도 사다리: 실제 1마디 → 1024배 느리게(망치·줄) → 256배(잭) → 64배(건반 지렛대) → 16배(댐퍼·다시 치기) → 실제(첫 장면과 같음).
노래 beats/n-piano 72bpm 11마디(36.7초). 장면 6개(평균 6.1초), 장 사이는 코어가 확대 글라이드."""
import numpy as np, math, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pix3d import *
from lab3d import MATS, ease, lerp, hash01, arrow2
from PIL import Image, ImageDraw, ImageFont
import dp_core as _dpc, chip as _chip

ENGINE3 = True
WATERMARK = True
TEXT_PLATE = True
NEXT_TEXT = '다음 원리: 굴착기는 어떻게 바위를 들까?'
SCENE_Y = 120
CYCLE_BEATS = 4                    # 한 사이클 = 1마디(첫 장면 1마디가 그대로 반복돼 끝이 이어짐)
LOOP_MODE = 'cycle'

# ---------- 실제 숫자 ----------
A4_HZ = 440.0                      # ISO 16
KEY_DIP = 1.0                      # cm (10mm)
BLOW = 4.7                         # cm 망치~줄 (KTH 45~47mm)
LET = 0.2                          # cm 렛오프 (KTH 1~3mm)
DROP = 0.36                        # cm 렛오프 아래 1/16인치(약 1.6mm) 더 떨어진 '드롭'
KLO = (BLOW - LET) / BLOW          # 렛오프 때 건반 위치(0~1) = 0.957 → 9.57mm
RATIO = BLOW / KEY_DIP             # 4.7
TC = 1.6                           # ms 망치가 줄에 닿아 있는 시간(약 2ms 측정, 높은 음일수록 짧음)
E_REB = 0.6                        # 튕겨 나오는 속도 비(그림용 가정)
ACC = 9.81e-4                      # cm/ms² 중력
G_CHECK = 1.6                      # cm 백체크가 잡는 높이(그림용 가정, 약 5/8인치)
PRESS_MS = 26.0                    # 건반 누름 시간(보통 세기 가정)
REP_PER_S = 14                     # 야마하: 그랜드는 같은 음 1초에 약 14번(업라이트 약 7번)
STRINGS_N, TONS = 230, 20          # 야마하
BAR_S = 4 * 60 / 72.0              # 3.333초(이 노래 1마디)
CH_S = 2 * BAR_S                   # 장 하나 6.667초
F = {'real': 1, 'strike': 1024, 'jack': 256, 'lever': 64, 'damper': 16, 'end': 1}
STEP = {'real': 5, 'strike': 1, 'jack': 2, 'lever': 3, 'damper': 4, 'end': 5}
def real_ms(sid): return CH_S * 1000.0 / F[sid]          # 장 하나가 보여 주는 실제 시간(ms)
def ms_txt(v): return f'{v:.1f}ms' if v < 100 else f'{v:.0f}ms'
BEAT_MS = {k: (60 / 72.0) * 1000.0 / v for k, v in F.items()}   # 한 박이 보여 주는 실제 ms
# 장 시작 실제 시각(τ=0 = 망치가 줄에 닿는 순간). 중요한 일이 박 위에 오게: strike 2박, jack 3박, lever 4박, damper 1박에 '탁'
TAU0 = {'strike': -2 * BEAT_MS['strike'], 'jack': -3 * BEAT_MS['jack'], 'lever': -4 * BEAT_MS['lever'], 'damper': -1 * BEAT_MS['damper']}
def hz_seen(sid): return A4_HZ / F[sid]

def hook_caps():
    out = []; n = 12
    for k in range(n + 1):
        e = 1 - (1 - k / n) ** 3
        out.append((round(2.0 * k / n, 4), '건반 누르면', f'1초에 {int(round(A4_HZ * e))}번', 'Press A: 440 shakes a second'))
    out.append((2.6, '피아노 속에선', '무슨 일이?', 'What happens inside?'))
    return out

SEGMENTS = [
    dict(id='real', bars=1, label='실제 속도', caps=hook_caps()),
    dict(id='strike', bars=2, label=f"{F['strike']}배 느리게",
         caps=[(0, f"{F['strike']}배 느리게", '줄을 보자', f"{F['strike']}x slower: the string"),
               (2, '펠트 망치가', '줄을 탁!', 'A felt hammer hits'),
               (4, '닿아 있는 시간', '약 0.002초', 'Contact: about 2 ms'),
               (6, '줄이 떨리며', '1초에 440번', 'The string shakes 440 times a second')]),
    dict(id='jack', bars=2, label=f"{F['jack']}배 느리게",
         caps=[(0, '4배 빨리', '망치 밑을 보면', '4x faster: under the hammer'),
               (2, '잭이 밀다가', '쏙 빠진다', 'The jack pushes, then slips out'),
               (4, '반전! 망치는', '줄에 안 붙는다', 'Twist: the hammer never stays on'),
               (6, '붙어 있으면', '소리가 죽는다', 'If it stayed, it would mute the string')]),
    dict(id='lever', bars=2, label=f"{F['lever']}배 느리게",
         caps=[(0, '건반을 누르면', '지렛대 3개', 'One key drives three levers'),
               (2, '건반→윕펜', '→망치', 'key, wippen, hammer'),
               (4, '건반 1cm에', f'망치 {BLOW:.1f}cm', f'1 cm of key = {BLOW:.1f} cm of hammer'),
               (6, '세게 치면 망치', '초속 약 5m', 'Up to about 5 m/s in forte')]),
    dict(id='damper', bars=2, label=f"{F['damper']}배 느리게",
         caps=[(0, '건반 꼬리가', '댐퍼를 든다', 'The key tail lifts the damper'),
               (2, '살짝만 떼도', '잭이 돌아온다', 'Let up a little: the jack resets'),
               (4, '다시 누르면', '또 친다!', 'Press again: another strike'),
               (6, '다 떼면 댐퍼가', '소리를 끈다', 'Let go: the damper stops it')]),
    dict(id='end', bars=2, label='실제 속도',
         caps=[(0, f'줄 {STRINGS_N}개가', f'약 {TONS}톤으로 당김', f'{STRINGS_N} strings pull about {TONS} tonnes'),
               (2, '지렛대가 던진 망치', '줄이 1초에 440번', 'Levers throw a hammer: 440 Hz')]),
]
BANNER = {'strike': ('1', '무엇이 소리 내나?', '펠트 망치가 줄을 친다'),
          'jack': ('2', '왜 튕겨 나오나?', '잭이 빠져 망치가 날아감'),
          'lever': ('3', '손가락 힘은 어디로?', f'지렛대 3개 = {RATIO:.1f}배'),
          'damper': ('4', '소리는 어떻게 끄나?', '댐퍼가 줄 위에 앉는다')}
PAIN = {'strike': f'라(A4) = 1초에 {A4_HZ:.0f}번 떨림',
        'jack': '망치가 줄에 붙으면 = 소리 죽음',
        'lever': f'건반 {KEY_DIP * 10:.0f}mm → 망치 {BLOW * 10:.0f}mm',
        'damper': f'같은 음 연타 1초에 약 {REP_PER_S}번'}
_b = lambda k: k / 4
SFX = {'*': [(0.0, 'tick', 0.45), (_b(1), 'tick', 0.3), (_b(2), 'tick', 0.38), (_b(3), 'tick', 0.3)]}

# =====================================================================
# 치수(cm). x = 건반 앞(0) → 뒤(줄 쪽), y = 위, z = 오른쪽(높은 음). 라(A4) 건반이 z=0.
BAL = np.array([24.0, -2.4])       # 밸런스 레일 받침점(건반 아래)
KEY_L = 47.0
CAP_X = 33.9                       # 캡스턴(지렛대 비가 4.7이 되게 맞춤)
WP = np.array([41.0, 2.0])         # 윕펜 축(뒤 끝)
JX = 31.71                         # 잭 축(윕펜 위), 너클 바로 아래
HP = np.array([30.31, 6.6])        # 망치 축(해머 플랜지)
A0 = -0.15                         # 쉴 때 망치 자루 각
SH_L, HEAD_H = 13.2, 4.4           # 자루 길이, 자루 위 망치 머리 높이(펠트 끝까지)
RS = math.hypot(SH_L, HEAD_H); DS = math.atan2(HEAD_H, SH_L)
TOP0 = HP[1] + RS * math.sin(A0 + DS)          # 쉴 때 펠트 끝 높이
YS = TOP0 + BLOW                   # 줄 아래면 높이
KN = (1.5, -0.55); KN_R = 0.55     # 너클(자루 기준)
XA, L_STR = 37.3, 40.0             # 아그라프, 말하는 길이(가정)
X_STRIKE = HP[0] + RS * math.cos(math.asin((YS - HP[1]) / RS))   # 줄 칠 때 펠트 끝 x
XS = (X_STRIKE - XA) / L_STR       # 줄 위 치는 점(약 1/8)
X_DAMP = 48.7; UL_PIV = 57.0; UL_PAD = 46.5
BC_X = 44.8                        # 백체크(건반 위)
TOE_DX, TOE_Y = -1.25, 0.42
WHITE = [62, 64, 65, 67, 69, 71, 72, 74, 76]
BLACK = {63: -8.225, 66: -3.525, 68: -1.175, 70: 1.175, 73: 5.875, 75: 8.225}
def key_z(m):
    if m in BLACK: return BLACK[m]
    return (WHITE.index(m) - 4) * 2.35
FAR = [(68, -1.4), (67, -2.8)]   # 멀리 있는 이웃 망치 줄(1.4cm 간격)
def fold(m):
    while m < 62: m += 12
    while m > 76: m -= 12
    return m

M = dict(MATS)
M['wood'] = ramp('3a2410', '5e3c1c', '8a5a2c', 'b07c40', 'd2a060', 'f0cc90')
M['woodd'] = ramp('140c08', '24160c', '3a2414', '54361e', '704a2a', '96683c')
M['felt'] = ramp('3a4466', '8b9bb4', 'c0cbdc', 'ead4aa', 'ffffff', 'ffffff')
M['feltr'] = ramp('2e0810', '5a1018', '8a1c24', 'b02a2c', 'd0443a', 'f08070')
M['cloth'] = ramp('0a2010', '12381a', '1c5a28', '2a823a', '44aa52', 'a8f0a0')
M['skin'] = ramp('4a2418', '7a3e28', 'a8603c', 'c88058', 'e8a47a', 'ffd0aa')
M['plate'] = ramp('3a2804', '6e4c08', 'a8780e', 'd0a020', 'f0c848', 'fff0a0')
M['ivory'] = ramp('2a2e40', '6a7086', 'a4aabc', 'd0d6e2', 'eef0f6', 'ffffff')
M['ghost'] = ramp('10121c', '181b28', '222636', '2e3346', '3c4258', '54607a')
M['ghostw'] = ramp('1a1810', '2a2618', '3e3824', '565032', '6e6644', '8a8058')
M['_shiny'] = {'steel', 'brass', 'plate', 'alu2'}

# =====================================================================
# 건반 하나의 움직임(실제 ms). 망치는 잭에 밀리다가 렛오프에서 빠져 혼자 날아감 → 접촉 → 튕김 → 백체크/리피티션.
def g_eng(k): return BLOW * (1 - k)
def g_rep(k): return max(DROP, g_eng(k) - 0.3)
def g_chk(k): return G_CHECK + (1 - k) * BLOW
def press(ts, hold, rel=40.0, k_to=0.0, k_from=0.0, dur=PRESS_MS):
    return [(ts - dur, ts, k_from, 1.0, 1.5), (ts + hold, ts + hold + rel, 1.0, k_to, 0)]
def make_kf(parts):
    parts = sorted(parts, key=lambda p: p[0])
    def kf(t):
        k = parts[0][2]
        for (a, b, k0, k1, p) in parts:
            if t < a: return k
            if t <= b:
                x = (t - a) / (b - a)
                return k0 + (k1 - k0) * (x ** p if p > 0 else x * x * (3 - 2 * x))
            k = k1
        return k
    return kf

def jack_tilt(st, k, reset):
    if st == 'eng' or (st == 'rep' and reset): return min(1.0, max(0.0, (k - 0.9) / (KLO - 0.9)))
    if k < 0.85: return min(1.0, max(0.0, (k - 0.8) / 0.05))
    return 1.0

def simulate(kf, t1, t0=-80.0):
    """t0~t1(ms) 동안 망치 상태를 굴려 (마지막 상태, 사건 목록) 반환. 사건 = (종류, ms, 세기)."""
    st = 'eng'; g = g_eng(kf(t0)); v = 0.0; t = t0; ev = []; tc = 0; vin = 0; gf = g; tf = t0; reset = True
    while t < t1 - 1e-9:
        k = kf(t)
        if st == 'eng' or (st == 'rep' and reset and g_eng(k) <= DROP):
            dt = min(0.25, t1 - t); k2 = kf(t + dt)
            if k2 >= KLO:
                a, b = t, t + dt
                for _ in range(30):
                    mid = (a + b) / 2
                    if kf(mid) >= KLO: b = mid
                    else: a = mid
                te = b; h = 0.01
                v = BLOW * (kf(te) - kf(te - h)) / h
                st = 'free'; g = LET; t = te; ev.append(('esc', te, v)); reset = False
                continue
            t += dt
            if st == 'eng': g = g_eng(kf(t))
            else: g = min(g_rep(kf(t)), max(g_eng(kf(t)), LET))
            if k2 < 0.35 and st == 'rep': st = 'eng'
            continue
        if st == 'free':
            dt = min(0.01, t1 - t); g -= v * dt; v -= ACC * dt; t += dt
            if g <= 0:
                st = 'contact'; tc = t; vin = v; g = 0.0; ev.append(('hit', t, v))
            elif v < 0 and g >= g_eng(kf(t)):
                st = 'eng'; g = g_eng(kf(t))
            continue
        if st == 'contact':
            dt = min(0.02, t1 - t); t += dt
            g = -0.12 * math.sin(math.pi * min(1.0, (t - tc) / TC))
            if t - tc >= TC: st = 'reb'; v = E_REB * vin; g = 0.0
            continue
        if st == 'reb':
            dt = min(0.05, t1 - t); g += v * dt; v += ACC * dt; t += dt
            kk = kf(t)
            if kk > 0.97 and g >= g_chk(kk): st = 'chk'; g = g_chk(kk); kc = kk; ev.append(('chk', t, v))
            elif kk <= 0.97 and g >= g_rep(kk): st = 'rep'; gf = g; tf = t
            continue
        if st == 'chk':
            dt = min(0.25, t1 - t); t += dt; kk = kf(t)
            if kk < 0.97: st = 'rep'; gf = g; tf = t
            else: g = g_chk(kk)
            continue
        if st == 'rep':
            dt = min(0.25, t1 - t); t += dt; kk = kf(t)
            if kk < 0.8: reset = True
            if kk < 0.35:
                st = 'fall'; gf = g; tf = t
            else:
                tgt = g_rep(kk); e = ease((t - tf) / 10.0)
                g = gf + (tgt - gf) * e
            continue
        if st == 'fall':
            dt = min(0.25, t1 - t); t += dt; kk = kf(t)
            e = ease((t - tf) / 20.0); g = gf + (g_eng(kk) - gf) * e
            if e >= 1: st = 'eng'; reset = True
            continue
    return dict(st=st, g=g, k=kf(t1), reset=reset), ev

def damper_lift(k): return max(0.0, (KEY_DIP * (UL_PAD - BAL[0]) / BAL[0]) * k - 0.3) * (UL_PIV - X_DAMP) / (UL_PIV - UL_PAD)

def damp_time(kf, ts, t_end):
    """접촉 뒤 댐퍼가 줄에 다시 닿는 시각(ms) 또는 None."""
    t = ts
    while t < t_end:
        if damper_lift(kf(t)) <= 0: return t
        t += 0.5
    return None

def string_amp(ev, kf, tau):
    """그 시각 줄 떨림 (진폭 cm, 지난 시간 ms). 그림용으로 크게."""
    hits = [e for e in ev if e[0] == 'hit' and e[1] <= tau]
    if not hits: return 0.0, 0.0
    _, tc, vin = hits[-1]
    A = 0.55 * min(1.6, abs(vin) / 0.267) * math.exp(-(tau - tc) / 900.0)
    td = damp_time(kf, tc + 0.5, tau)
    if td is not None: A *= math.exp(-(tau - td) / 14.0)
    return A, tau - tc

# ---------- 장별 건반 움직임 ----------
KF = {'strike': make_kf(press(0.0, 200)),
      'jack': make_kf(press(0.0, 200)),
      'lever': make_kf(press(0.0, 200)),
      'damper': make_kf([(-PRESS_MS, 0.0, 0.0, 1.0, 1.5), (104.0, 144.0, 1.0, 0.6, 0), (181.0, 197.0, 0.6, 1.0, 1.5), (300.0, 345.0, 1.0, 0.0, 0)])}
_EV = {}
def chapter_events(sid):
    if sid not in _EV:
        _, ev = simulate(KF[sid], TAU0[sid] + real_ms(sid) + 1.0, -80.0); _EV[sid] = ev
    return _EV[sid]

# ---------- 실제 속도 장면의 음표들 ----------
def real_notes(cx_ep, s):
    """구간 s 안의 (구간 시각 초, 건반, 누름 ms). 라(A4)는 박마다, 끝 장면은 노래 멜로디도."""
    key = (s['id'], s['t0'])
    if key in _NOTES: return _NOTES[key]
    beat = cx_ep.beat; L = s['t1'] - s['t0']; out = []
    for k in range(int(round(L / beat))):
        out.append((k * beat, 69, 300.0))
    if s['id'] == 'end':
        for (tt, m, d) in cx_ep.bm.get('lead', []):
            if s['t0'] - 1e-6 <= tt < s['t1'] - 0.05:
                mm = fold(int(m)); u = tt - s['t0']
                if any(abs(u - a) < 0.03 and b == mm for (a, b, _) in out): continue
                out.append((u, mm, min(200.0, d * 1000 * 0.6)))
    out.sort(); _NOTES[key] = out
    return out
_NOTES = {}

def key_state_real(notes, m, u):
    """실제 속도: 건반 m의 마지막 음표 기준 (k, 망치 g, 잭 기울기, 줄 진폭, 지난 ms, 사건)."""
    last = None
    for (a, b, h) in notes:
        if b == m and a - PRESS_MS / 1000.0 <= u: last = (a, h)
    if last is None: return 0.0, BLOW, 0.0, 0.0, 0.0, []
    a, h = last; tau = (u - a) * 1000.0
    kf = make_kf(press(0.0, h))
    if tau > h + 140:
        _, ev = simulate(kf, h + 141, -40.0)
        A, ta = string_amp(ev, kf, tau)
        return 0.0, BLOW, 0.0, A, ta, ev
    stt, ev = simulate(kf, tau, -40.0)
    A, ta = string_amp(ev, kf, tau)
    return stt['k'], stt['g'], jack_tilt(stt['st'], stt['k'], stt['reset']), A, ta, ev

# =====================================================================
# 시간
def u_warp(cx):
    s = cx.seg
    return min(cx.seg_len, max(0.0, cx.mt * CYCLE_BEATS * cx.beat - s['t0']))
def unwarp(uw, beat):
    nb = uw / beat; k = math.floor(nb + 1e-9); wf = nb - k
    f = 1 - (1 - min(0.999999, max(0.0, wf))) ** (1 / 3.5)
    return (k + f) * beat
def tau_of(cx):
    sid = cx.seg['id']
    return TAU0[sid] + u_warp(cx) * 1000.0 / F[sid]
def tau_to_video(seg, tau, beat):
    sid = seg['id']; uw = (tau - TAU0[sid]) * F[sid] / 1000.0
    return seg['t0'] + unwarp(uw, beat)

_STRIKES = {}
def strike_times(ep):
    """영상 전체에서 망치가 줄을 친 시각(초) 목록(누적 음 세기용)."""
    if 'all' in _STRIKES: return _STRIKES['all']
    out = []
    for s in ep.segs:
        if s['id'] in ('real', 'end'):
            for (a, m, h) in real_notes(ep, s): out.append(s['t0'] + a)
        else:
            for e in chapter_events(s['id']):
                if e[0] == 'hit' and TAU0[s['id']] <= e[1] <= TAU0[s['id']] + real_ms(s['id']):
                    out.append(tau_to_video(s, e[1], ep.beat))
    out.sort(); _STRIKES['all'] = out
    return out

# =====================================================================
# 모양
def key_angle(k): return k * KEY_DIP / BAL[0]
def key_M(k, z):
    return chain(T(BAL[0], BAL[1], z), Rz(key_angle(k)), T(-BAL[0], -BAL[1], 0))
def ham_angle(g):
    y = YS - g
    return math.asin(max(-1, min(1, (y - HP[1]) / RS))) - DS - A0
def ham_M(phi, z=0.0):
    return chain(T(HP[0], HP[1], z), Rz(A0 + phi))
def wip_angle_from_knuckle(phi):
    """잭이 너클에 붙어 있을 때 윕펜 각(너클 높이에서 거꾸로)."""
    r = math.hypot(*KN); a = math.atan2(KN[1], KN[0])
    rise = r * (math.sin(A0 + phi + a) - math.sin(A0 + a))
    return rise / (WP[0] - JX)
def wip_angle_from_key(k):
    cap_rise = (CAP_X - BAL[0]) * key_angle(k)
    return cap_rise / (WP[0] - CAP_X)
def wip_M(w): return chain(T(WP[0], WP[1], 0), Rz(-w), T(-WP[0], -WP[1], 0))
def pt(Mx, x, y, z=0.0): return (Mx @ np.array([x, y, z, 1.0]))[:3]

CLZ = ((0, 0, 1), 1.25)            # 가까운 쪽(z>1.25) 레일·틀을 잘라 냄(절개)
CLK = ((1, 0, 0), 15.5)            # 이웃 건반은 앞 15.5cm만(절개)

_ST = {}
def static(show_far):
    key = show_far
    if key in _ST: return _ST[key]
    ms = []
    # 건반 받침(키베드), 밸런스 레일, 앞 레일 펠트
    ms.append(box(18.5, 1.0, 22.6, 'woodd', oid=1).xf(T(8.25, -4.2, 0.0)))
    ms.append(box(42.0, 1.0, 5.0, 'woodd', clip=CLZ, cap='cut', oid=1).xf(T(38.0, -4.2, -1.0)))
    ms.append(box(2.0, 1.1, 5.0, 'wood', clip=CLZ, cap='cut', oid=2).xf(T(BAL[0], -3.15, -1.0)))
    ms.append(box(1.4, 0.35, 22.0, 'feltr', oid=3).xf(T(1.8, -3.55, 0.0)))
    # 액션 레일(가까운 쪽 잘림): 해머 플랜지 레일, 렛오프 레일, 윕펜 레일, 망치 쉼 레일
    for (cx_, cy, w, h, mat, oid) in ((29.2, 6.65, 1.8, 1.3, 'alu', 4), (30.5, 4.3, 1.4, 0.6, 'alu', 5),
                                      (41.9, 0.85, 1.6, 1.3, 'alu', 6), (39.0, 4.82, 1.8, 0.45, 'feltr', 7)):
        ms.append(box(w, h, 5.0, mat, clip=CLZ, cap='cut2' if mat == 'alu' else 'feltr', oid=oid).xf(T(cx_, cy, -1.25)))
    # 렛오프 버튼(라 건반 것)
    ms.append(cyl(0.28, 0.55, 10, 'feltr', oid=8).xf(T(JX + TOE_DX + 0.15, 3.72, 0)))
    ms.append(cyl(0.06, 0.4, 6, 'steel', oid=8).xf(T(JX + TOE_DX + 0.15, 4.0, 0)))
    # 핀블록 + 금속 프레임(플레이트) + 조율 핀 + 아그라프, 향판·브리지
    ms.append(box(10.8, 2.5, 5.0, 'woodd', clip=CLZ, cap='cut', oid=9).xf(T(31.4, YS + 1.75, -1.25)))
    ms.append(box(14.0, 0.7, 5.0, 'plate', clip=CLZ, cap='cut', oid=10).xf(T(31.0, YS + 3.35, -1.25)))
    ms.append(box(1.2, 3.3, 5.0, 'plate', clip=CLZ, cap='cut', oid=10).xf(T(37.0, YS + 1.85, -1.25)))
    for (px, pz) in ((32.0, 0.0), (33.4, -0.35), (34.8, 0.35), (32.0, -1.4), (33.4, -1.75), (34.8, -1.05), (32.0, -2.8), (33.4, -3.15)):
        ms.append(cyl(0.22, 1.5, 8, 'steel', oid=11).xf(T(px, YS + 4.2, pz)))
    ms.append(box(0.7, 0.5, 1.2, 'brass', oid=12).xf(T(XA, YS + 0.3, 0)))
    ms.append(box(30.0, 0.5, 5.0, 'wood', clip=CLZ, cap='cut', oid=13).xf(T(68.0, YS - 3.2, -1.25)))
    ms.append(box(1.6, 2.6, 4.0, 'woodd', oid=14).xf(T(XA + L_STR, YS - 1.7, -1.0)))
    # 멀리 있는 이웃 줄의 댐퍼(쉬는 중)
    if show_far:
        for (m, z) in FAR:
            ms.append(box(2.4, 1.3, 1.1, 'ghostw', oid=40).xf(T(X_DAMP, YS + 0.75, z)))
            ms.append(cyl(0.07, YS - 1.0, 6, 'ghost', oid=41).xf(T(X_DAMP, (YS + 0.1 + 1.0) / 2, z)))
    _ST[key] = ms
    return ms

def keymesh(m, k, full=False):
    """건반 하나(흰/검은). full이면 뒤끝까지(라 건반), 아니면 앞 15.5cm만 잘라 보임."""
    z = key_z(m); Mx = key_M(k, 0.0); out = []
    clip = None if full else CLK
    if m in BLACK:
        out.append(box(9.5, 1.2, 1.1, 'black', clip=clip, cap='woodd', oid=100 + m).xf(chain(Mx, T(9.75, 0.35, z))))
        out.append(box(KEY_L - 5.0 if full else 11.0, 2.0, 1.0, 'wood', clip=clip, cap='cut', oid=100 + m).xf(chain(Mx, T(5 + (KEY_L - 5.0 if full else 11.0) / 2, -1.35, z))))
        return out
    lo = -1.1 + (0.62 if (m - 1) in BLACK else 0.0); hi = 1.1 - (0.62 if (m + 1) in BLACK else 0.0)
    out.append(box(5.0, 0.25, 2.2, 'ivory', clip=clip, cap='ivory', oid=100 + m).xf(chain(Mx, T(2.5, -0.125, z))))
    out.append(box(10.0, 0.25, hi - lo, 'ivory', clip=clip, cap='ivory', oid=100 + m).xf(chain(Mx, T(10.0, -0.125, z + (hi + lo) / 2))))
    L = KEY_L if full else 17.0
    out.append(box(L, 2.15, 2.0 if full else 1.9, 'wood', clip=clip, cap='cut', oid=150 + m).xf(chain(Mx, T(L / 2, -1.33, z))))
    return out

def a4_action(k, g, jt, show_far_damp=False):
    """라(A4) 건반의 액션 전체. 반환 (meshes, 점들)."""
    ms = []; Mk = key_M(k, 0.0)
    ms += keymesh(69, k, full=True)
    ms.append(cyl(0.32, 1.4, 10, 'brass', oid=20).xf(chain(Mk, T(CAP_X, 0.45, 0))))                      # 캡스턴
    ms.append(cyl(0.05, 4.6, 6, 'steel', oid=21).xf(chain(Mk, T(BC_X, 2.05, 0))))                         # 백체크 철사
    ms.append(box(0.55, 1.9, 1.0, 'feltr', oid=22).xf(chain(Mk, T(BC_X + 0.05, 4.95, 0), Rz(-0.25))))     # 백체크 머리(가죽)
    ms.append(box(0.9, 0.3, 1.2, 'feltr', oid=23).xf(chain(Mk, T(UL_PAD, -0.1, 0))))                      # 댐퍼 받침 천
    phi = ham_angle(g); Mh = ham_M(phi)
    engaged = jt < 0.02
    w = wip_angle_from_knuckle(phi) if engaged else wip_angle_from_key(k)
    Mw = wip_M(w)
    # 윕펜(나무 몸통) + 플랜지 + 받침 쿠션
    ms.append(box(WP[0] + 0.5 - 30.6, 1.0, 1.0, 'wood', oid=30).xf(chain(Mw, T((WP[0] + 0.5 + 30.6) / 2, 1.95, 0))))
    ms.append(box(0.9, 0.25, 1.0, 'feltr', oid=31).xf(chain(Mw, T(CAP_X, 1.32, 0))))
    ms.append(box(1.0, 1.2, 0.9, 'alu', oid=32).xf(T(WP[0] + 0.3, 1.5, 0)))
    # 리피티션 레버 기둥 + 레버(앞 끝이 너클 밑)
    ms.append(box(0.4, 2.1, 0.8, 'wood', oid=33).xf(chain(Mw, T(36.0, 3.5, 0))))
    piv = pt(Mw, 36.0, 4.6)
    kc = pt(Mh, *KN); kb = kc[1] - KN_R
    hold = pt(Mw, 31.0, 5.28)[1] + 0.0                       # 레버가 올라갈 수 있는 최고 높이(윕펜과 함께 움직임)
    tip_y = min(hold, kb) if not engaged else min(hold, kb) - 0.02
    ang = math.atan2(tip_y - piv[1], 31.0 - piv[0])
    for dz in (-0.32, 0.32):
        ms.append(box(7.6, 0.42, 0.22, 'wood', oid=34).xf(chain(T(piv[0], piv[1], dz), Rz(ang), T(1.25, 0.0, 0))))
    # 잭(축은 윕펜 위, 발끝은 앞으로) - 기울기 jt
    jp = pt(Mw, JX, 2.45)
    jang = jt * 0.30
    MJ = chain(T(jp[0], jp[1], 0), Rz(jang))
    jl = (kc[1] - KN_R) - jp[1] if engaged else 2.8
    jl = max(2.6, min(3.0, jl))
    ms.append(box(0.42, jl, 0.4, 'wood', oid=35).xf(chain(MJ, T(0, jl / 2, 0))))
    ms.append(box(abs(TOE_DX) + 0.3, 0.32, 0.4, 'wood', oid=35).xf(chain(MJ, T(TOE_DX / 2, TOE_Y, 0))))
    # 망치: 자루, 머리(나무 몰딩 + 펠트), 꼬리, 너클, 플랜지
    ms.append(box(SH_L, 0.42, 0.45, 'wood', oid=40).xf(chain(Mh, T(SH_L / 2, 0, 0))))
    ms.append(cyl(KN_R, 0.9, 12, 'feltr', oid=41).xf(chain(Mh, T(KN[0], KN[1], 0), Rx(math.pi / 2))))
    ms.append(box(1.25, 2.3, 1.05, 'wood', oid=42).xf(chain(Mh, T(SH_L, 0.9, 0))))
    FELT = [(-0.72, 1.9), (0.72, 1.9), (0.62, 3.0), (0.42, 3.9), (0.16, HEAD_H), (-0.16, HEAD_H), (-0.42, 3.9), (-0.62, 3.0)]
    ms.append(extrude(FELT, 1.1, 'felt', oid=43).xf(chain(Mh, T(SH_L, 0, 0))))
    ms.append(box(1.1, 1.2, 0.9, 'wood', oid=44).xf(chain(Mh, T(SH_L + 0.75, -0.85, 0), Rz(0.5))))
    ms.append(box(1.3, 1.1, 1.0, 'alu', oid=45).xf(T(HP[0] - 0.3, HP[1] + 0.2, 0)))
    # 댐퍼: 아래 레버(뒤에서 돎), 철사, 머리(나무 + 펠트)
    d = damper_lift(k)
    ul_a = d / (UL_PIV - X_DAMP)
    MU = chain(T(UL_PIV, 0.55, 0), Rz(-ul_a), T(-UL_PIV, -0.55, 0))
    ms.append(box(UL_PIV - UL_PAD + 0.6, 0.5, 1.0, 'wood', oid=50).xf(chain(MU, T((UL_PIV + UL_PAD) / 2, 0.55, 0))))
    ms.append(cyl(0.07, YS - 0.8, 6, 'steel', oid=51).xf(T(X_DAMP, (YS + 0.8) / 2 + d + 0.1, 0)))
    ms.append(box(2.4, 0.9, 1.2, 'wood', oid=52).xf(T(X_DAMP, YS + 0.65 + d + 0.45, 0)))
    ms.append(box(2.2, 0.45, 1.15, 'felt', oid=53).xf(T(X_DAMP, YS + 0.32 + d, 0)))
    return ms, dict(phi=phi, Mh=Mh, Mw=Mw, Mk=Mk, MJ=MJ, kc=kc, d=d, jp=jp)

def far_hammer(m, z, k, g, d):
    phi = ham_angle(g); Mh = ham_M(phi, z); out = []
    out.append(box(SH_L, 0.4, 0.42, 'ghostw', oid=60).xf(chain(Mh, T(SH_L / 2, 0, 0))))
    FELT = [(-0.7, 1.9), (0.7, 1.9), (0.6, 3.0), (0.4, 3.9), (0.15, HEAD_H), (-0.15, HEAD_H), (-0.4, 3.9), (-0.6, 3.0)]
    out.append(extrude(FELT, 1.0, 'ghostw', oid=61).xf(chain(Mh, T(SH_L, 0, 0))))
    out.append(box(1.2, 2.2, 1.0, 'ghost', oid=62).xf(chain(Mh, T(SH_L, 0.9, 0))))
    return out

def fingers(ks):
    """손(어깨 너머 시점): 손가락 셋(솔·라·시)이 그 건반을 누를 때 같이 내려감."""
    out = []
    for (m, dz) in ((67, -0.2), (69, 0.0), (71, 0.2)):
        z = key_z(m); kk = ks.get(m, 0.0); Mx = key_M(kk, 0.0)
        tip = pt(Mx, 3.6, 0.45, z)
        mid = tip + np.array([-1.7, 1.9, dz * 0.5]); kn = tip + np.array([-4.2, 3.3, dz])
        for (a, b, r) in ((tip, mid, 0.55), (mid, kn, 0.62)):
            c = (a + b) / 2; v = b - a; Lv = np.linalg.norm(v); ang = math.atan2(v[1], v[0])
            out.append(box(Lv + 0.5, 2 * r, 2 * r * 0.95, 'skin', oid=70).xf(chain(T(*c), Rz(ang))))
    kz = [key_z(67), key_z(71)]
    hand_c = np.array([-6.6, 4.4 - 0.25 * ks.get(69, 0.0), (kz[0] + kz[1]) / 2])
    out.append(box(5.0, 1.6, 6.4, 'skin', oid=71).xf(chain(T(*hand_c), Rz(-0.35))))
    out.append(box(4.0, 1.7, 6.6, 'blue', oid=72).xf(chain(T(-10.6, 5.6 - 0.2 * ks.get(69, 0.0), hand_c[2]), Rz(-0.35))))
    return out

# =====================================================================
# 줄 떨림(맞은 점에서 시작하는 꺾임이 양쪽 끝 사이를 오감)
NM = 14
_COEF = np.array([math.sin(n * math.pi * XS) / n for n in range(1, NM + 1)])
_NORM = None
def str_shape(xi, tms, f=A4_HZ):
    n = np.arange(1, NM + 1)[:, None]
    return (_COEF[:, None] * np.sin(n * math.pi * xi[None]) * np.sin(2 * math.pi * n * f * tms / 1000.0)).sum(0) / 1.35
def str_env(xi):
    n = np.arange(1, NM + 1)[:, None]
    return np.abs(_COEF[:, None] * np.sin(n * math.pi * xi[None])).sum(0) / 1.35 * 0.55

def draw_string(fr, z, A, ta, blur, col, dim=False, n=None):
    ppu = 240 / fr.cam.ortho
    if n is None: n = int(min(3000, max(260, L_STR * ppu * 1.6)))
    sz = 2 if ppu > 22 else 1
    xi = np.linspace(0, 1, n)
    xs = XA + xi * L_STR
    y0 = YS + 0.06
    if A <= 0.002:
        P = np.stack([xs, np.full(n, y0), np.full(n, z)], 1); points(fr, P, col, sz); return
    if blur:
        e = str_env(xi) * A
        for s_ in (1, -1):
            P = np.stack([xs, y0 + s_ * e, np.full(n, z)], 1); points(fr, P, col, sz)
        P = np.stack([xs, np.full(n, y0), np.full(n, z)], 1); points(fr, P, np.asarray(col) * 0.55, sz)
    else:
        u = str_shape(xi, ta) * A
        P = np.stack([xs, y0 + u, np.full(n, z)], 1); points(fr, P, col, sz)

# =====================================================================
# 카메라
def shot(target, half, ycen=292, yaw=-45, elev=14.4775):
    y, e = math.radians(yaw), math.radians(elev)
    d = np.array([math.sin(y) * math.cos(e), math.sin(e), math.cos(y) * math.cos(e)])
    tg = np.asarray(target, float); fov = 2 * math.degrees(math.atan(half / 60.0))
    eye = tg + d * 60.0
    f = -d; r = np.cross(f, (0.0, 1.0, 0.0)); r /= np.linalg.norm(r); up = np.cross(r, f)
    ppu = round(240 / half * 2) / 2; w = (240 - ycen) / ppu
    return (eye - up * w, tg - up * w, fov)
def cam_of(sh): return Cam(sh[0], sh[1], fov=sh[2])
def mix(a, b, k):
    e = ease(k); return (lerp(a[0], b[0], e), lerp(a[1], b[1], e), float(lerp(a[2], b[2], e)))
FULL = ((21.0, 5.5, -1.5), 46.0, 300, -45, 30.0)
def cam_for(cx):
    sid = cx.seg['id']; b = cx.u / cx.beat
    if sid in ('real', 'end'): return cam_of(shot(*FULL))
    if sid == 'strike':     # 옆에서: 망치 머리·줄 → 줄 떨림이 퍼지는 쪽으로 천천히 빠짐
        return cam_of(mix(shot((X_STRIKE + 0.6, YS - 1.2, 0.0), 6.5, 300, 0), shot((X_STRIKE + 4.5, YS - 0.4, 0.0), 10.0, 296, 0), b / 8))
    if sid == 'jack':       # 정면 옆(높이 0): 잭·너클 → 망치 머리까지 끌어올리며 빠짐 → 백체크 쪽으로 흐름
        a = shot((JX + 0.6, 4.9, 0.0), 6.0, 300, 0, 0.0); c = shot((37.6, 8.4, 0.0), 12.5, 300, 0, 0.0)
        e2 = shot((39.0, 7.8, 0.0), 12.0, 300, 0, 0.0)
        if b < 2.2: return cam_of(mix(shot((JX + 0.2, 4.6, 0.0), 6.4, 300, 0, 0.0), a, b / 2.2))
        if b < 4.6: return cam_of(mix(a, c, (b - 2.2) / 2.4))
        return cam_of(mix(c, e2, (b - 4.6) / 3.4))
    if sid == 'lever':      # 3/4: 손가락·건반 앞 → 건반을 따라 캡스턴·윕펜 → 액션 전체
        a = shot((9.0, 0.5, 0.0), 9.0, 300); c = shot((30.0, 3.0, 0.0), 12.0, 300); e2 = shot((29.0, 6.0, -0.5), 16.0, 300)
        if b < 4: return cam_of(mix(a, c, b / 4))
        return cam_of(mix(c, e2, (b - 4) / 4))
    if sid == 'damper':     # 위에서(높이 30°): 댐퍼·줄 → 전체로 빠짐
        a = shot((X_DAMP - 2.0, YS - 2.0, 0.0), 11.0, 300, -45, 30.0); c = shot((28.0, 7.0, -1.5), 22.0, 300, -45, 30.0)
        if b < 5: return cam_of(mix(shot((X_DAMP - 3.0, YS - 1.5, 0.0), 10.5, 300, -45, 30.0), a, b / 5))
        return cam_of(mix(a, c, (b - 5) / 3))
    return cam_of(shot(*FULL))

# =====================================================================
# 2D 도구(원본 270x480)
_TXT = {}
def tmask(s, bold=True):
    key = (s, bold)
    if key not in _TXT:
        f = ImageFont.truetype(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'fonts',
                                            'Galmuri11-Bold.ttf' if bold else 'Galmuri11.ttf'), 11)
        w = int(ImageDraw.Draw(Image.new('L', (1, 1))).textlength(s, font=f)) + 2
        im = Image.new('L', (w, 15), 0); d = ImageDraw.Draw(im); d.fontmode = '1'; d.text((0, 0), s, font=f, fill=255)
        _TXT[key] = np.asarray(im) > 127
    return _TXT[key]
def ntext(img, s, x, y, col, bold=True, center=False, shadow=True, right=False):
    m = tmask(s, bold); h, w = m.shape
    if center: x = x - w // 2
    if right: x = x - w
    x, y = int(x), int(y); H, W = img.shape[:2]
    for (ox, oy, c_) in ([(1, 1, (5, 6, 12))] if shadow else []) + [(0, 0, col)]:
        ys, xs = np.nonzero(m); ys = ys + y + oy; xs = xs + x + ox
        ok = (ys >= 0) & (ys < H) & (xs >= 0) & (xs < W); img[ys[ok], xs[ok]] = c_
    return w
def tw(s, bold=True): return tmask(s, bold).shape[1]
def rect(img, x0, y0, x1, y1, col):
    H, W = img.shape[:2]; x0, x1 = max(0, int(x0)), min(W, int(x1)); y0, y1 = max(0, int(y0)), min(H, int(y1))
    if x1 > x0 and y1 > y0: img[y0:y1, x0:x1] = col
INKC = (8, 8, 16); WH = (255, 255, 255); YL = (254, 231, 97); OR = (247, 118, 34); RD = (228, 59, 68); NAV = (38, 43, 68)
def chip_box(img, s, x, y, bg, fg, center=False, bold=None, pad=3):
    if bold is None: bold = not any(ch.isdigit() for ch in s)
    w = tw(s, bold) + 2 * pad
    if center: x = x - w // 2
    rect(img, x - 1, y - 1, x + w + 1, y + 14, INKC); rect(img, x, y, x + w, y + 13, bg)
    ntext(img, s, x + pad, y + 1, fg, bold, shadow=False)
    return x, w
def star(img, x, y, r, col=YL):
    for a in np.linspace(0, 2 * math.pi, 8, endpoint=False):
        line2(img, x + 2 * math.cos(a), y + 2 * math.sin(a), x + r * math.cos(a), y + r * math.sin(a), col)
def callout(img, s, ax, ay, bx, by):
    w = tw(s) + 6
    cxb = bx + w / 2; cyb = by + 7
    ex = bx if ax < bx else (bx + w if ax > bx + w else cxb); ey = by + 13 if ay > by + 13 else (by if ay < by else cyb)
    line2(img, ex, ey, ax, ay, INKC); line2(img, ex + 1, ey, ax + 1, ay, WH)
    rect(img, ax - 1, ay - 1, ax + 2, ay + 2, YL)
    rect(img, bx - 1, by - 1, bx + w + 1, by + 15, INKC); rect(img, bx, by, bx + w, by + 14, WH)
    ntext(img, s, bx + 3, by + 1, INKC, True, shadow=False)

def notes_count(cx):
    ts = strike_times(cx.ep); t = cx.t
    return sum(1 for x in ts if x <= t + 1e-4)

def hud(img, cx):
    """위쪽 고정 계기판(원본 y 155~171): 왼쪽 속도 눈금 5칸, 가운데 속도 칩('4배 빨리!' 튀어나옴), 오른쪽 친 음 수(누적)."""
    sid = cx.seg['id']; f = F[sid]; st = STEP[sid]; age = cx.u
    y = 158
    rect(img, 4, y - 3, 266, y + 16, (12, 12, 24)); rect(img, 4, y - 3, 266, y - 2, (58, 68, 102))
    ntext(img, '속도', 8, y, (139, 155, 180), True, shadow=False)
    for k in range(5):
        x0 = 34 + k * 10; on = k < st
        col = (254, 174, 52) if k < 3 else (247, 118, 34) if k < 4 else (228, 59, 68)
        rect(img, x0, y + 1, x0 + 8, y + 12, col if on else (38, 43, 68))
        if on: rect(img, x0, y + 1, x0 + 8, y + 3, (254, 231, 97))
    prev = cx.ep.segs[cx.si - 1]['id'] if cx.si > 0 else None
    if prev and age < 0.75:
        if sid == 'strike': s = f"{F['strike']}배 느리게!"
        elif sid == 'end': s = '실제 속도!'
        else: s = f"{F[prev] // f}배 빨리!"
        pop = 2 if age < 0.12 else 1 if age < 0.3 else 0
        x, w = chip_box(img, s, 132, y - pop, YL, INKC, center=True)
        if age < 0.12: rect(img, x - 3, y - pop - 3, x + w + 3, y - pop - 2, WH)
    else:
        s = '실제 속도' if f == 1 else f'1/{f}'
        chip_box(img, s, 132, y, (58, 68, 102) if f > 1 else RD, WH, center=True)
    # 친 음 수(바뀔 때 굴러감)
    x1 = 264; rect(img, 186, y - 1, x1, y + 14, INKC); rect(img, 187, y, x1 - 1, y + 13, (18, 40, 36))
    n = notes_count(cx)
    class _C: pass
    c0 = _C(); c0.ep = cx.ep; c0.t = cx.t - 0.25
    n_old = notes_count(c0)
    ntext(img, '음', x1 - 3, y + 1, (99, 199, 77), True, shadow=False, right=True)
    val = f'{n:04d}'
    if n_old == n:
        ntext(img, val, x1 - 16, y + 1, (190, 255, 160), False, shadow=False, right=True)
    else:
        ts = [x for x in strike_times(cx.ep) if x <= cx.t + 1e-4]
        age2 = cx.t - ts[-1] if ts else 1.0
        k = ease(min(1.0, age2 / 0.22)); off = int(round(14 * k))
        sub = np.zeros_like(img[y:y + 13]); sub[:] = (18, 40, 36)
        ntext(sub, f'{n - 1:04d}', x1 - 16, 1 - off, (190, 255, 160), False, shadow=False, right=True)
        ntext(sub, val, x1 - 16, 15 - off, (190, 255, 160), False, shadow=False, right=True)
        img[y:y + 13, 187:x1 - 14] = sub[:, 187:x1 - 14]

def banner(img, cx):
    sid = cx.seg['id']
    if sid not in BANNER: return
    n, q, a = BANNER[sid]; age = cx.u
    y = 176; x0, x1 = 6, 264
    slide = int(max(0.0, 1 - age / 0.25) * 30)
    rect(img, x0 - 1 - slide, y - 1, x1 + 1 - slide, y + 18, INKC)
    for xx in range(x0 - slide, x1 - slide):
        on = ((xx // 3) % 2) == 0
        rect(img, xx, y, xx + 1, y + 2, YL if on else INKC); rect(img, xx, y + 15, xx + 1, y + 17, YL if on else INKC)
    rect(img, x0 - slide, y + 2, x1 - slide, y + 15, (24, 20, 37))
    disc = disc_mask(img.shape[0], img.shape[1], x0 + 10 - slide, y + 8, 6); img[disc] = YL
    ntext(img, n, x0 + 8 - slide, y + 2, INKC, False, shadow=False)
    ntext(img, q, x0 + 22 - slide, y + 2, WH, True)
    aw = tw(a) + 8
    rect(img, 135 - aw // 2 - 1, y + 19, 135 + aw // 2 + 1, y + 33, INKC); rect(img, 135 - aw // 2, y + 20, 135 + aw // 2, y + 32, (60, 18, 24))
    ntext(img, a, 135, y + 20, (255, 96, 96), not any(ch.isdigit() for ch in a), center=True, shadow=False)

def scope(img, x0, y0, A, ta, tau_now, label, sub, blur, w=74, h=34):
    """작은 '줄 떨림 계기'(오실로스코프): 치는 점 근처 줄 높이를 최근 5ms 동안 그림. 실시간 계기."""
    rect(img, x0 - 1, y0 - 1, x0 + w + 1, y0 + h + 1, INKC); rect(img, x0, y0, x0 + w, y0 + h, (10, 26, 24))
    for gx in range(x0 + 6, x0 + w, 12): rect(img, gx, y0 + 12, gx + 1, y0 + h - 1, (24, 54, 46))
    rect(img, x0 + 1, y0 + 12 + (h - 12) // 2, x0 + w - 1, y0 + 13 + (h - 12) // 2, (30, 70, 60))
    ntext(img, label, x0 + 3, y0, (190, 255, 160), False, shadow=False)
    if sub:
        rect(img, x0 - 1, y0 + h + 1, x0 + w + 1, y0 + h + 15, INKC)
        ntext(img, sub, x0 + w // 2, y0 + h + 1, (99, 199, 77), False, shadow=False, center=True)
    mid = y0 + 12 + (h - 12) // 2; amp = (h - 14) / 2
    if A > 0.002:
        xi = np.array([min(0.95, XS + 0.06)])
        span = 5.0; npx = w - 4
        tt = ta - span + np.arange(npx) * span / npx
        vals = np.array([str_shape(xi, max(0.0, q))[0] if q >= 0 else 0.0 for q in tt])
        vals = vals / 0.55
        decay = np.array([math.exp(-max(0.0, ta - q) / 900.0) for q in tt])
        yy = mid - np.clip(vals * decay * A / 0.55, -1, 1) * amp
        for i in range(npx - 1):
            line2(img, x0 + 2 + i, yy[i], x0 + 3 + i, yy[i + 1], (190, 255, 160))
        rect(img, x0 + w - 4, yy[-1] - 1, x0 + w - 1, yy[-1] + 2, YL)

def end_sign(img, a):
    s = '구독 + 댓글'; w = tw(s) + 12; x = 135 - w // 2; y = 404
    sub = img.copy()
    rect(sub, x, y, x + w, y + 14, OR); rect(sub, x + 2, y - 1, x + w - 2, y + 15, OR)
    ntext(sub, s, x + 6, y + 1, WH, True, shadow=False)
    img[:] = img * (1 - a) + sub * a

def background(t):
    bg = np.zeros((480, 270, 3)); bg[:] = (24, 20, 37)
    yy, xx = np.mgrid[0:480, 0:270]
    g = (((xx + int(t * 4)) % 18 == 0) | ((yy + int(t * 3)) % 18 == 0))
    bg[g] = (38, 43, 68)
    return bg

def sound_rings(img, p, bs, beat, big):
    rr = 4 + bs / beat * (18 if big < 15 else 30)
    col = np.array((254, 174, 52.0)) * (1 - bs / beat) + np.array((24, 20, 37.0)) * (bs / beat)
    for a in np.linspace(-2.2, -0.9, 13):
        x = p[0] + rr * math.cos(a); y = p[1] + rr * 0.8 * math.sin(a)
        if 0 <= int(y) < 480 and 0 <= int(x) < 270: img[int(y), int(x)] = col

# =====================================================================
def draw3(cx):
    sid = cx.seg['id']; b = cx.u / cx.beat; f = F[sid]
    cam = cam_for(cx)
    real = sid in ('real', 'end')
    show_far = sid in ('real', 'end', 'lever', 'damper')
    ks = {}; strings = []
    if real:
        notes = real_notes(cx.ep, cx.seg)
        k, g, jt, A, ta, ev = key_state_real(notes, 69, cx.u)
        tau_now = ta
        for m in WHITE + list(BLACK):
            if m == 69: ks[m] = k; continue
            if any(n_[1] == m for n_ in notes):
                ks[m] = key_state_real(notes, m, cx.u)
        blur = True
    else:
        tau = tau_of(cx); kf = KF[sid]
        stt, ev = simulate(kf, tau, -80.0)
        k, g = stt['k'], stt['g']; jt = jack_tilt(stt['st'], k, stt['reset'])
        A, ta = string_amp(ev, kf, tau); tau_now = tau
        blur = hz_seen(sid) > 3.0
    ms, info = a4_action(k, g, jt)
    ms = list(static(show_far)) + ms
    # 이웃 건반(앞부분만, 절개): 실제 속도에선 멜로디대로 눌림
    kk = {m: (v[0] if isinstance(v, tuple) else v) for m, v in ks.items()}
    for m in WHITE + list(BLACK):
        if m != 69: ms += keymesh(m, kk.get(m, 0.0))
    if real: ms += fingers({**kk, 69: k})
    if show_far:
        for (m, z) in FAR:
            st_ = ks.get(m) if real else None
            if isinstance(st_, tuple): ms += far_hammer(m, z, st_[0], st_[1], 0)
            else: ms += far_hammer(m, z, 0.0, BLOW, 0)
    bg = background(cx.t)
    fr = render(ms, cam, M, bg=bg)
    img = fr.col
    proj = lambda P: cam.proj(np.asarray(P, float))[0]
    big = 240 / cam.ortho
    # 줄: 라(A4) 세 줄 + 이웃 줄(흐리게)
    if show_far:
        for (m, z) in FAR:
            st_ = ks.get(m) if real else None
            Ab, tb = (st_[3], st_[4]) if isinstance(st_, tuple) else (0.0, 0.0)
            for dz in (-0.35, 0.0, 0.35): draw_string(fr, z + dz, Ab, tb, True, (90, 105, 140))
    for dz in (-0.35, 0.0, 0.35):
        draw_string(fr, dz, A, ta, blur, (255, 255, 255) if dz == 0 else (192, 203, 220))
    # 박마다 '탁': 지금 일하는 곳에 노란 별(박 위에 정확히)
    bs = cx.beat_since
    Mh = info['Mh']; felt_top = pt(Mh, SH_L, HEAD_H)
    if bs < 0.12:
        r = 3 + 50 * bs
        if real:
            star(img, *proj(felt_top + np.array([0, 0.3, 0])), r + 2)
        elif sid == 'strike':
            star(img, *proj((X_STRIKE, YS + 0.1, 0)), r)
        elif sid == 'jack':
            star(img, *proj(pt(info['MJ'], 0, 2.7)), r)
        elif sid == 'lever':
            kb = int(b + 1e-6) % 4
            spots = [pt(info['Mk'], 3.6, 0.0), pt(info['Mk'], CAP_X, 1.15), pt(info['MJ'], 0, 2.7), felt_top]
            star(img, *proj(spots[kb]), r)
        elif sid == 'damper':
            star(img, *proj((X_DAMP, YS + 0.1 + info['d'], 0)), r)
    # 소리 고리(실제 속도: 박마다 줄에서 퍼짐)
    if real:
        sound_rings(img, proj((X_STRIKE + 6, YS + 0.5, 0)), bs, cx.beat, big)
    # 장별 2D 설명(이름표 최대 2개)
    tau_ms = None if real else tau_now
    if sid == 'strike':
        callout(img, '펠트 망치', *proj(pt(Mh, SH_L - 0.5, 2.6)), 14, 236)
        if b >= 4: callout(img, '줄(강철선)', *proj((X_STRIKE + 4.0, YS + 0.06, 0)), 150, 352)
    if sid == 'jack':
        callout(img, '잭', *proj(pt(info['MJ'], 0.1, 1.6)), 16, 238)
        if b < 4.6: callout(img, '렛오프 버튼', *proj((JX + TOE_DX + 0.15, 3.5, 0)), 150, 350)
        else: callout(img, '백체크', *proj(pt(info['Mk'], BC_X - 0.2, 5.4)), 160, 350)
    if sid == 'lever':
        if b < 4: callout(img, '건반(지렛대)', *proj(pt(info['Mk'], 14.0, 0.0)), 14, 238)
        else: callout(img, '윕펜', *proj(pt(info['Mw'], 37.0, 2.4)), 14, 238)
        callout(img, '망치', *proj(felt_top), 170, 352) if b >= 2 else None
    if sid == 'damper':
        callout(img, '댐퍼', *proj((X_DAMP - 1.0, YS + 0.9 + info['d'], 0)), 16, 238)
        if b >= 2: callout(img, '리피티션 레버', *proj(pt(info['Mw'], 32.0, 4.9)), 140, 352)
    # 실제 시간 칩(느린 장)
    if not real:
        chip_box(img, f'실제 시간: {ms_txt(real_ms(sid))}', 8, 214, (58, 68, 102), WH)
    # 줄 떨림 계기(작은 오실로스코프)
    if real:
        if sid == 'real' and cx.t < 1.5:
            e = 1 - (1 - cx.t / 1.5) ** 3; lab = f'{int(A4_HZ * e)}Hz'
        else: lab = f'{A4_HZ:.0f}Hz'
        scope(img, 188, 178, A, ta, tau_now, lab, '줄', False)
    else:
        hs = hz_seen(sid); sub = f'보임 {hs:.2f}Hz' if hs < 10 else f'보임 {hs:.1f}Hz'
        scope(img, 188, 214, A, ta, tau_now, '440Hz', sub, False)
    if sid in PAIN and b >= 1:
        chip_box(img, PAIN[sid], 135, 386, (60, 18, 24), (255, 200, 200), center=True)
    if sid == 'end' and b >= 0.5 and b < 4:
        chip_box(img, f'줄 {STRINGS_N}개 · 약 {TONS}톤', 135, 386, OR, WH, center=True)
    img[:150] = bg[:150]; img[404:] = bg[404:]
    img[150:151] = (58, 68, 102); img[403:404] = (58, 68, 102)
    hud(img, cx); banner(img, cx)
    if real: end_sign(img, 0.35)
    return img

# =====================================================================
# 소리: 줄 소리(장마다 높이: 4배 빨라질 때마다 +6반음, 실제 속도에서 라 440Hz), 펠트 '퉁', 잭 '딸깍', 백체크 '톡'
def seg_pitch(sid): return A4_HZ * 2 ** (-0.5 * math.log(F[sid], 4))
_orig_music = _dpc.Episode.music
def _music(self):
    out = _orig_music(self)
    if getattr(self.m, '__name__', '') != __name__: return out
    SR = _chip.SR; n = len(out); add = np.zeros(n)
    rng = np.random.default_rng(49)
    def put(sig, t, g):
        i = int(t * SR)
        if i >= n or i < 0: return
        m = min(n - i, len(sig)); add[i:i + m] += sig[:m] * g
    def tone(f0, dur, dec, cut=None):
        N = int(dur * SR); tt = np.arange(N) / SR
        sig = np.zeros(N)
        for h, a in ((1, 1.0), (2, 0.5), (3, 0.28), (4, 0.16), (5, 0.08)):
            fh = f0 * h * math.sqrt(1 + 0.0004 * h * h)
            sig += a * np.sin(2 * np.pi * fh * tt) * np.exp(-tt * h / dec)
        sig *= np.minimum(1, tt / 0.004)
        if cut is not None and cut < dur:
            ci = int(cut * SR); fade = np.exp(-(tt[ci:] - cut) / 0.03); sig[ci:] *= fade
        return sig
    def thump(slow):
        N = int((0.08 + 0.12 * slow) * SR); tt = np.arange(N) / SR
        nz = rng.standard_normal(N); nz = np.convolve(nz, np.ones(40) / 40, 'same')
        body = np.sin(2 * np.pi * (90 - 30 * slow) * tt) * np.exp(-tt / (0.03 + 0.06 * slow))
        return (nz * 2.5 + body) * np.exp(-tt / (0.025 + 0.05 * slow))
    def click():
        N = int(0.02 * SR); tt = np.arange(N) / SR
        return np.sign(np.sin(2 * np.pi * 2600 * tt)) * np.exp(-tt / 0.003)
    for s in self.segs:
        sid = s['id']; f0 = seg_pitch(sid); t_end = s['t1']
        if sid in ('real', 'end'):
            for (a, m, h) in real_notes(self, s):
                t = s['t0'] + a
                if m == 69:
                    put(tone(f0, 0.55, 0.6, cut=(h + 30) / 1000.0), t, 0.55)
                    put(thump(0.0), t, 0.35)
                else:
                    put(thump(0.0), t, 0.18)
            continue
        slow = min(1.0, math.log(F[sid], 4) / 5)
        ev = chapter_events(sid); kf = KF[sid]
        hits = [e for e in ev if e[0] == 'hit']
        for e in ev:
            if not (TAU0[sid] - 1 <= e[1] <= TAU0[sid] + real_ms(sid)): continue
            t = tau_to_video(s, e[1], self.beat)
            if e[0] == 'hit':
                td = damp_time(kf, e[1] + 0.5, TAU0[sid] + real_ms(sid))
                t_stop = tau_to_video(s, td, self.beat) if td is not None else t_end
                # 다음 타격 전까지
                nxt = [h for h in hits if h[1] > e[1] + 1]
                if nxt: t_stop = min(t_stop, tau_to_video(s, nxt[0][1], self.beat))
                dur = max(0.1, min(t_end, t_stop + 0.08) - t)
                put(tone(f0, dur + 0.1, 0.8 + 2.5 * slow, cut=dur), t, 0.6 * min(1.3, abs(e[2]) / 0.267 + 0.3))
                put(thump(slow), t, 0.9)
            elif e[0] == 'esc':
                put(click(), t, 0.35)
            elif e[0] == 'chk':
                put(thump(0.0)[:int(0.05 * SR)], t, 0.25)
    rm = np.sqrt(np.mean(out ** 2)) + 1e-9; ra = np.sqrt(np.mean(add ** 2)) + 1e-9
    out = out + add * (rm / ra) * 0.55            # 음악보다 약 5~6dB 작게(타격음은 순간 크게)
    out = out / max(1e-6, np.abs(out).max()) * 0.85
    return out.astype(np.float32)
_dpc.Episode.music = _music
