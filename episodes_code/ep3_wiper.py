"""와이퍼 편(원리 #48, 자동차 속, 2세대 3D 도트, 속도 사다리). 단위 1 = 1cm.
실제 구조(HowStuffWorks 'How Windshield Wipers Work', Samarins 'Wiper motor, linkage', Pep Boys 'How does the wiper motor work'):
직류 모터 → 웜기어(감속·힘 키움) → 출력축 끝 짧은 크랭크 → 긴 막대(4절 링크)가 레버를 밀고 당겨 와이퍼 축이 왕복 →
두 번째 막대(평행 링크)가 조수석 와이퍼를 같이 움직임. 끄면 톱니바퀴 위 파킹 접점이 맨 아래 자리에서 끊길 때까지 계속 돎.
숫자(Bosch 0 986 337 209 자료): 출력 46rpm(빠름)·28rpm(느림), 감속비 78:1 → 모터(전기자) 46×78 = 3,588rpm(1초에 약 60바퀴).
FMVSS 104: 빠른 단은 1분에 45번 이상 왕복. 46rpm = 1분에 46번 왕복(크랭크 1바퀴 = 와이퍼 1왕복).
크기(가정, 보통 승용차): 유리 아래 폭 144cm·높이 70cm, 운전석 팔 42cm+블레이드 50cm(20in), 조수석 36cm+43cm(17in),
모터 통 지름 6cm·길이 9cm, 웜휠 지름 7cm(이 78개, 이 간격 2.8mm = 웜 나사 간격), 크랭크 반지름 4.2cm, 레버 5.6cm.
속도 사다리(2h, 장마다 2배): 실제 속도 1마디 → 32배 느리게(모터) → 16배(웜기어) → 8배(크랭크) → 4배(링크) → 2배(파킹) → 실제 속도(첫 장면과 같은 위상).
노래 beats/n-wiper 76bpm 12마디(37.9초). 장면 7개(평균 5.4초, 장면 사이는 코어가 확대 글라이드)."""
import numpy as np, math, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pix3d import *
from lab3d import MATS, ease, lerp, hash01, arrow2, magnifier
from PIL import Image, ImageDraw, ImageFont
import dp_core as _dpc, chip as _chip

ENGINE3 = True
WATERMARK = True
TEXT_PLATE = True
LOOP_MODE = 'cycle'
SCENE_Y = 120
NEXT_TEXT = '다음 원리: 다음 원리: 피아노 건반을 누르면 속에서 무슨 일이?'

# ---------- 실제 숫자 ----------
RPM_OUT = 46.0                     # Bosch 0 986 337 209: 빠른 단 46rpm
GEAR = 78                          # 감속비 78:1
RPM_ARM = RPM_OUT * GEAR           # 모터(전기자) 3,588rpm
RPS_OUT = RPM_OUT / 60.0           # 와이퍼 1초에 0.767왕복
REAL_PERIOD = 60.0 / RPM_OUT       # 1왕복 1.304초
ARM_MS = 60.0 / RPM_ARM * 1000     # 모터 1바퀴 16.7ms
BPM = 76.0; BEAT = 60.0 / BPM
CYCLE_BEATS = REAL_PERIOD / BEAT   # slow=1 → 한 사이클 = 실제 1왕복(끝 1박이 첫 장면 같은 위상으로 이어짐)
SLOW8 = 8.0 / CYCLE_BEATS          # 장(chapter)은 한 사이클 = 8박(효과음 k/8 = k번째 박). 움직임은 F로 따로 계산
F = {'real': 1, 'motor': 32, 'worm': 16, 'crank': 8, 'link': 4, 'park': 2, 'end': 1}
STEP = {'real': 6, 'motor': 1, 'worm': 2, 'crank': 3, 'link': 4, 'park': 5, 'end': 6}
def rpm_txt(f):
    r = RPM_ARM / f
    return f'{r:,.1f}' if r < 500 else f'{r:,.0f}'

SEGMENTS = [
    dict(id='real', bars=1, label='실제 속도',
         caps=[(0, '와이퍼 모터는', f'1초에 {RPM_ARM / 60:.0f}바퀴', f'The wiper motor spins {RPM_ARM / 60:.0f} times a second'),
               (2, '그런데 와이퍼는', '왜 왔다 갔다?', 'So why does the wiper swing?')]),
    dict(id='motor', bars=2, slow=SLOW8, label=f"{F['motor']}배 느리게",
         caps=[(0, f"{F['motor']}배 느리게", '모터 속을 열면', f"{F['motor']}x slower: open the motor"),
               (2, '코일에 전기가', '흐르면 자석을 밀어', 'Current in the coils pushes on magnets'),
               (4, '이대로 와이퍼를', '달면? 뱅뱅 돈다', 'Bolt a wiper on: it would just spin'),
               (6, f'1분에 {RPM_ARM:,.0f}바퀴', '너무 빠르다', f'{RPM_ARM:,.0f} rpm: way too fast')]),
    dict(id='worm', bars=2, slow=SLOW8, label=f"{F['worm']}배 느리게",
         caps=[(0, '그래서 웜기어', '나사가 톱니를 민다', 'A worm screw drives a gear'),
               (2, '나사 1바퀴에', '톱니는 딱 1칸', 'One turn moves one tooth'),
               (4, f'모터 {GEAR}바퀴에', '바퀴는 1바퀴', f'{GEAR} motor turns = 1 gear turn'),
               (6, '느려진 만큼', '힘은 세진다', 'Slower, but much stronger')]),
    dict(id='crank', bars=2, slow=SLOW8, label=f"{F['crank']}배 느리게",
         caps=[(0, '바퀴 축 끝엔', '짧은 크랭크', 'A short crank on the output'),
               (2, '크랭크도 계속', '한쪽으로만 돈다', 'It keeps turning one way'),
               (4, '반전! 모터는', '거꾸로 안 돈다', 'Twist: the motor never reverses'),
               (6, '왕복은 막대가', '만든다', 'The rods make the swing')]),
    dict(id='link', bars=2, slow=SLOW8, label=f"{F['link']}배 느리게",
         caps=[(0, '크랭크가 돌면', '막대가 밀고 당겨', 'The crank pushes and pulls a rod'),
               (2, '레버는 한 바퀴', '못 돌고 왕복', 'The lever can only rock'),
               (4, '원 운동이', '약 100° 왕복으로', 'Circle in, ~100° swing out'),
               (6, '옆 와이퍼는', '막대 하나로 같이', 'A second rod drives the other wiper')]),
    dict(id='park', bars=2, slow=SLOW8, label=f"{F['park']}배 느리게",
         caps=[(0, '스위치를 끄면', '바로 멈출까?', 'Switch off: does it stop right away?'),
               (2, '아니! 맨 아래까지', '조금 더 간다', 'No: it runs on to the bottom'),
               (4, '톱니 위 접점이', '맨 아래서 끊긴다', 'A park contact opens at the bottom'),
               (6, '돌기만 하는 모터', '막대가 왕복으로!', 'A spinning motor, rods make the swing')]),
    dict(id='end', bars=1, label='실제 속도', caps=[]),
]
BANNER = {'motor': ('1', '무엇이 돌리나?', f'직류 모터 {RPM_ARM:,.0f}rpm'),
          'worm': ('2', '왜 느려지나?', f'웜기어 {GEAR}:1'),
          'crank': ('3', '누가 원을 그리나?', '크랭크(늘 한 방향)'),
          'link': ('4', '어떻게 왕복?', '4절 링크'),
          'park': ('5', '끄면 어디서 멈추나?', '파킹 접점')}
PAIN = {'motor': '켜면 들리는 "윙" = 이 모터',
        'worm': '모터 78바퀴 = 와이퍼 1왕복',
        'crank': '모터는 도는데 와이퍼만 멈춤 = 링크 빠짐',
        'link': '링크가 빠지면 한쪽만 멈춤',
        'park': '파킹 접점 고장 = 아무 데서나 멈춤'}

# ---------- 시간·위치 ----------
SEG_L = [s['bars'] * 4 * BEAT for s in SEGMENTS]
SEG_T0 = [sum(SEG_L[:i]) for i in range(len(SEGMENTS))]
SNAP = 3.5
P_OFF, P_ON = 2.0, 5.5             # 파킹 장: 2박에 끔, 5.5박에 다시 켬(박 단위)

# ---------- 4절 링크(앞에서 본 xy 평면) ----------
O = np.array([-4.0, -11.0])        # 웜휠·출력축 중심
RC = 4.2                           # 크랭크 반지름
P1 = np.array([-42.0, -2.5])       # 운전석 와이퍼 축
P2 = np.array([12.0, -3.5])        # 조수석 와이퍼 축
LEV = 5.6; LEV2 = 5.0; BETA = math.pi * 1.1   # 레버, 평행 링크용 두 번째 레버(같은 축)
L1 = float(np.linalg.norm(P1 - O)) + 0.35      # 긴 막대(크랭크 핀 ↔ 운전석 레버)
PARK_DEG = 6.0
def _lever(th):
    C = O[:, None] + RC * np.array([np.cos(th), np.sin(th)])
    d = np.linalg.norm(P1[:, None] - C, axis=0)
    a = (LEV ** 2 - L1 ** 2 + d ** 2) / (2 * d); h = np.sqrt(np.maximum(LEV ** 2 - a ** 2, 0))
    u = (C - P1[:, None]) / d; perp = np.stack([-u[1], u[0]])
    B = P1[:, None] + a * u + h * perp
    return np.arctan2(B[1] - P1[1], B[0] - P1[0])
_CT = np.linspace(0, 1, 2881)
_PSI = np.unwrap(_lever(2 * np.pi * _CT))
PSI_MIN, PSI_MAX = _PSI.min(), _PSI.max()
OFFA = math.radians(PARK_DEG) - PSI_MIN        # 와이퍼 팔 각 = 레버 각 + OFFA
SWEEP_DEG = math.degrees(PSI_MAX - PSI_MIN)
C_MIN = float(_CT[np.argmin(_PSI)]); C_MAX = float(_CT[np.argmax(_PSI)])
def psi_of(c): return float(np.interp(c % 1.0, _CT, _PSI))
def arm_ang(c): return psi_of(c) + OFFA
# 빗방울 '마지막으로 닦인 뒤' 계산용: 올라가는 갈래·내려가는 갈래의 역함수
def _branches():
    i0, i1 = np.argmin(_PSI), np.argmax(_PSI)
    if i1 > i0: up_c = _CT[i0:i1 + 1]; up_p = _PSI[i0:i1 + 1]
    else: up_c = np.r_[_CT[i0:], _CT[1:i1 + 1] + 1]; up_p = np.r_[_PSI[i0:], _PSI[1:i1 + 1]]
    if i0 > i1: dn_c = _CT[i1:i0 + 1]; dn_p = _PSI[i1:i0 + 1]
    else: dn_c = np.r_[_CT[i1:], _CT[1:i0 + 1] + 1]; dn_p = np.r_[_PSI[i1:], _PSI[1:i0 + 1]]
    up_p = np.maximum.accumulate(up_p); dn_p = np.minimum.accumulate(dn_p)
    return up_c, up_p, dn_c[::-1], dn_p[::-1]
UPC, UPP, DNC, DNP = _branches()

C0 = (C_MIN + 0.18) % 1.0          # 첫 장면: 와이퍼가 올라가는 중
TH_OFF = 0.0                        # 웜휠 각 = 2π·rev (크랭크와 같은 축)

def seg_rev(i, uw):
    """구간 i 안에서 uw초(박 강세로 휜 시간) 동안 돈 출력축 바퀴 수."""
    sid = SEGMENTS[i]['id']; rate = RPS_OUT / F[sid]
    if sid != 'park': return rate * uw
    t_off = P_OFF * BEAT; t_on = P_ON * BEAT
    if uw <= t_off: return rate * uw
    r_off = REV0[i] + rate * t_off
    need = ((C_MIN - r_off) % 1.0)                 # 맨 아래(파킹 자리)까지 남은 바퀴
    t_stop = t_off + need / rate
    if uw <= t_stop: return rate * uw
    if uw <= t_on: return rate * t_stop
    return rate * t_stop + rate * (uw - t_on)
REV0 = [C0]
for _i in range(len(SEGMENTS) - 1):
    REV0.append(0.0)
for _i in range(1, len(SEGMENTS)):
    REV0[_i] = REV0[_i - 1] + seg_rev(_i - 1, SEG_L[_i - 1])
def park_times():
    i = [s['id'] for s in SEGMENTS].index('park'); rate = RPS_OUT / F['park']
    r_off = REV0[i] + rate * P_OFF * BEAT; need = (C_MIN - r_off) % 1.0
    return i, P_OFF * BEAT + need / rate, P_ON * BEAT
PARK_I, T_STOP, T_ON = park_times()
def seg_time(i, uw):
    """실제 시간 기준 진행(빗줄기 떨어지는 양): 느린 장에선 F배 느리게."""
    acc = sum(SEG_L[j] / F[SEGMENTS[j]['id']] for j in range(i))
    return acc + uw / F[SEGMENTS[i]['id']]

def warp_u(i, u):
    s = SEGMENTS[i]
    if s['label'] == '실제 속도': return u
    nb = u / BEAT; k = math.floor(nb + 1e-9); f = nb - k
    return min(SEG_L[i] - 1e-6, (k + 1 - (1 - f) ** SNAP) * BEAT)
def rev_global(t):
    """음악용: 영상 시각 t의 출력축 누적 바퀴(그림과 같은 박 강세 휨)."""
    i = max(j for j in range(len(SEGMENTS)) if SEG_T0[j] <= t + 1e-9)
    return REV0[i] + seg_rev(i, warp_u(i, t - SEG_T0[i]))

def uw_of(cx):
    L = cx.ep.cyc_len(cx.seg)
    return min(cx.seg_len, max(0.0, (cx.cyc + cx.ph) * L))
def rev_of(cx): return REV0[cx.si] + seg_rev(cx.si, uw_of(cx))

# =====================================================================
# 재료
M = dict(MATS)
M['paint'] = ramp('2e0810', '5e101c', '981c28', 'cc3030', 'ee5a44', 'ffb49a')
M['glass'] = ramp('181425', '193c3e', '262b44', '124e89', '2f6db8', '86c8f0')
M['inner'] = ramp('181425', '181425', '262b44', '262b44', '3a4466', '5a6988')
M['grip'] = ramp('181425', '181425', '262b44', '3a4466', '5a6988', '8b9bb4')
M['armc'] = ramp('181425', '262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc')
M['rubber'] = ramp('181425', '181425', '181425', '262b44', '262b44', '3a4466')
M['magN'] = ramp('2e0810', '5e101c', '981c28', 'cc3030', 'ee5a44', 'ffb49a')
M['magS'] = ramp('0a1636', '122a62', '1a4496', '2a66c4', '4e92e6', 'b4dcff')
M['nylon'] = ramp('3a2e24', '5e4a38', '8a7258', 'b89c7a', 'dcc4a0', 'fff0d0')
M['_shiny'] = {'steel', 'copper', 'brass', 'alu2'}

def combine(ms, mat, oid, **kw):
    V = []; Fs = []; off = 0
    for m in ms:
        V.append(m.V); Fs.append(m.F + off); off += len(m.V)
    return Mesh(np.vstack(V), np.vstack(Fs), mat, oid=oid, **kw)
def Rax(v):
    v = np.asarray(v, float); v = v / np.linalg.norm(v); y = np.array([0, 1.0, 0])
    c = float(y @ v); ax = np.cross(y, v); s = np.linalg.norm(ax)
    Mx = np.eye(4)
    if s < 1e-9:
        if c < 0: Mx[1, 1] = -1; Mx[0, 0] = -1
        return Mx
    ax /= s; K_ = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
    Mx[:3, :3] = np.eye(3) + s * K_ + (1 - c) * K_ @ K_
    return Mx
def beam(p0, p1, r, mat, oid=None, n=8, **kw):
    p0 = np.asarray(p0, float); p1 = np.asarray(p1, float); v = p1 - p0; L = np.linalg.norm(v)
    return cyl(r, L, n, mat, y0=0.0, oid=oid, **kw).xf(chain(T(*p0), Rax(v)))
def bar2(p0, p1, w, th, z, mat, oid):
    """xy 평면 위 납작한 막대(레버·크랭크·팔)."""
    p0 = np.asarray(p0, float); p1 = np.asarray(p1, float); d = p1 - p0; L = float(np.linalg.norm(d))
    a = math.atan2(d[1], d[0]); c = (p0 + p1) / 2
    return box(L, w, th, mat, oid=oid).xf(chain(T(c[0], c[1], z), Rz(a)))
RZX = Rx(math.pi / 2)              # lathe(y축) → z축
RYX = Rz(-math.pi / 2)             # lathe(y축) → x축

# 위치(cm)
ZW0, ZW1 = -4.0, -3.0; ZWM = (ZW0 + ZW1) / 2
RW = 3.35; RT = 3.55; NT = GEAR
RWORM = 0.75; WY = O[1] - RT - RWORM + 0.1; WX0, WX1 = -7.0, -1.0
MX0, MX1, MR = 0.4, 9.4, 3.0; MCX = (MX0 + MX1) / 2
ZCR = -1.6                          # 크랭크 판 z
ZR1 = -0.9; ZR2 = -2.1              # 막대 z
ZARM = 1.9; ZBL = 1.0
ARM1, BL1 = 42.0, 50.0; ARM2, BL2 = 36.0, 43.0
GLB, GLT, GLH = 72.0, 58.0, 70.0    # 유리 아래 반폭, 위 반폭, 높이
FINGER_A = math.radians(128)        # 파킹 접점 손가락 위치(세상 각)
NOTCH_W = math.radians(26)
CLIP_FRONT = ((0, 0, 1), -4.15)     # 기어통 앞면 잘라냄
CLIP_MOTOR = ((0, 0, 1), -3.5)      # 모터 통 앞 절반 잘라냄

def glass_pat(Pw):
    x = Pw[:, 0]; y = Pw[:, 1]
    out = np.full(len(Pw), -1)
    s = (x * 0.9 + y * 1.1) % 70
    out = np.where(s < 9, 0, out); out = np.where((s > 3) & (s < 5), 1, out)
    s2 = (x * 0.9 + y * 1.1 + 31) % 70; out = np.where(s2 < 3, 0, out)
    dash = y < 7 + 2.5 * np.cos(x / 30)
    wheel = np.abs(np.hypot(x + 36, y - 16) - 12) < 1.6
    spoke = (np.hypot(x + 36, y - 16) < 12) & (np.abs(y - 16) < 1.2)
    seat = (np.hypot(x + 36, y - 44) < 7) | (np.hypot(x - 30, y - 44) < 7)
    mirror = (np.abs(x) < 7) & (np.abs(y - 60) < 2)
    out = np.where(wheel | spoke | seat | mirror, -2, out)
    out = np.where(dash, -3, out)
    return out
def firewall_pat(Pw):
    g = (np.abs(((Pw[:, 0] / 9) + 0.5) % 1 - 0.5) < 0.04)
    return np.where(g, -1, 0)
def grille_pat(Pw):
    return np.where(((Pw[:, 0] / 3.2) % 1) < 0.45, -1, 0)

_ST = {}
def static_car():
    if 'car' in _ST: return _ST['car']
    ms = []
    poly = [(-GLB, 0), (GLB, 0), (GLT, GLH), (-GLT, GLH)]
    ms.append(extrude(poly, 0.4, 'glass', emit=True, pattern=glass_pat, oid=1).xf(T(0, 0, 0.2)))
    for s in (-1, 1):
        pil = [(s * GLB, 0), (s * (GLB + 7), 0), (s * (GLT + 6), GLH + 6), (s * GLT, GLH)]
        if s < 0: pil = pil[::-1]
        ms.append(extrude(pil, 4.0, 'paint', oid=2).xf(T(0, 0, -1.0)))
        ms.append(box(10, 6, 5, 'paint', oid=3).xf(T(s * (GLB + 13), 9, 3)))        # 사이드 미러
        ms.append(box(7.5, 4.5, 0.6, 'glass', oid=4, emit=True, pattern=lambda P: np.full(len(P), 0)).xf(T(s * (GLB + 13), 9, 5.6)))
    ms.append(box(2 * GLT + 14, 8, 22, 'paint', oid=2, outline=False).xf(T(0, GLH + 4, -10)))       # 지붕
    ms.append(box(2 * GLB + 2, 1.2, 2.4, 'rubber', oid=5).xf(T(0, -0.4, 0.4)))        # 유리 아래 고무
    ms.append(box(170, 22, 0.6, 'inner', pattern=firewall_pat, oid=6, outline=False).xf(T(0, -11, -7.4)))   # 카울 안 벽
    ms.append(box(170, 21, 2.0, 'grip', pattern=grille_pat, clip=((0, 1, 0), -19.0), cap='cut', oid=7).xf(T(0, -11.5, 1.0)))  # 카울 덮개(잘라냄)
    ms.append(box(172, 2.6, 46, 'paint', oid=8, outline=False).xf(T(0, -23.2, 23.5)))               # 보닛
    ms.append(box(172, 1.2, 1.0, 'alu', oid=9, outline=False).xf(T(0, -21.6, 0.9)))
    # 와이퍼 축 받침(카울 안에서 위로)
    for (P, oid) in ((P1, 10), (P2, 11)):
        ms.append(cyl(1.15, 6.0, 12, 'alu', oid=oid).xf(chain(T(P[0], P[1], -3.5), RZX)))
        ms.append(box(3.0, 5.0, 1.0, 'alu', oid=oid).xf(T(P[0], P[1] - 3.0, -5.8)))
    # 모터 받침(앞 판), 기어통·웜 통(앞 잘림)
    ms.append(box(26, 3.0, 0.8, 'steel', oid=12).xf(T(-0.5, -18.6, -6.4)))
    ms.append(cyl(RT + 0.85, 3.8, 32, 'alu', clip=CLIP_FRONT, cap='inner', oid=13).xf(chain(T(O[0], O[1], -4.4), RZX)))
    ms.append(box(WX1 - WX0 + 1.6, 2.6, 3.8, 'alu', clip=CLIP_FRONT, cap='inner', oid=13).xf(T((WX0 + WX1) / 2 + 0.3, WY, -4.4)))
    # 모터 통(앞 절반 잘림) + 끝 뚜껑 + 자석
    ms.append(cyl(MR, MX1 - MX0, 28, 'steel', clip=CLIP_MOTOR, cap='inner', oid=20).xf(chain(T(MCX, WY, -3.5), RYX)))
    ms.append(cyl(MR - 0.15, 0.6, 24, 'grip', clip=CLIP_MOTOR, cap='inner', oid=21).xf(chain(T(MX1 + 0.3, WY, -3.5), RYX)))
    for (c0, mat, oid) in ((math.pi / 2, 'magN', 22), (-math.pi / 2, 'magS', 23)):
        pts = [(2.85 * math.cos(c0 + a), 2.85 * math.sin(c0 + a)) for a in np.linspace(-1.0, 1.0, 9)]
        pts += [(2.35 * math.cos(c0 + a), 2.35 * math.sin(c0 + a)) for a in np.linspace(1.0, -1.0, 9)]
        ms.append(extrude(pts, 5.4, mat, clip=CLIP_MOTOR, cap='cut', oid=oid).xf(chain(T(MCX - 0.6, WY, -3.5), Ry(math.pi / 2))))
    for s in (1, -1):   # 브러시
        ms.append(box(0.5, 0.6, 0.45, 'dark', oid=24).xf(T(MX1 - 1.3, WY + s * 0.95, -3.5)))
    # 파킹 접점 손가락(고정, 기어통에서 뻗어 나옴)
    fa = FINGER_A; r0, r1 = 4.2, 1.95
    p0 = (O[0] + r0 * math.cos(fa), O[1] + r0 * math.sin(fa)); p1 = (O[0] + r1 * math.cos(fa), O[1] + r1 * math.sin(fa))
    ms.append(bar2(p0, p1, 0.45, 0.12, ZW1 + 0.18, 'brass', 25))
    ms.append(box(0.9, 0.9, 0.6, 'grip', oid=26).xf(T(p0[0], p0[1], ZW1 + 0.1)))
    _ST['car'] = ms
    return ms

def wheel_meshes(w):
    """웜휠(나일론, 이 78개) + 구리 파킹 고리(홈 하나) + 출력축. w = 휠 각(라디안, 반시계)."""
    if 'wheel' not in _ST:
        ms = [cyl(RW, ZW1 - ZW0, 40, 'nylon', y0=ZW0, oid=30).xf(RZX)]
        teeth = [box(RT - RW + 0.08, 0.15, ZW1 - ZW0, 'nylon').xf(chain(Rz(k * 2 * math.pi / NT), T((RT + RW) / 2, 0, ZWM)))
                 for k in range(NT)]
        tm = combine(teeth, 'nylon', 31)
        ring = lathe([(1.55, 0), (2.3, 0), (2.3, 0.06), (1.55, 0.06)], 30, 'copper', a0=NOTCH_W / 2, a1=2 * math.pi - NOTCH_W / 2, close=True, oid=32)
        ring = ring.xf(chain(T(0, 0, ZW1 + 0.01), RZX))
        hub = cyl(0.9, 0.3, 16, 'steel', y0=ZW1, oid=33).xf(RZX)
        _ST['wheel'] = [ms[0], tm, ring, hub]
    # 홈(파킹 자리)이 C_MIN일 때 손가락 아래 오도록 돌려 둠
    base = FINGER_A - 2 * math.pi * C_MIN * 1.0
    Mw = chain(T(O[0], O[1], 0), Rz(w))
    out = [m.xf(Mw) for m in _ST['wheel'][:2]]
    out.append(_ST['wheel'][2].xf(chain(T(O[0], O[1], 0), Rz(w + base - 0.0 + 0.0))))
    out.append(_ST['wheel'][3].xf(Mw))
    out.append(cyl(0.55, 2.0, 12, 'steel', y0=ZW1, oid=34).xf(chain(T(O[0], O[1], 0), Rz(w), RZX)))
    return out

def worm_meshes(a):
    """웜(나사): 한 줄 나선 무늬가 a만큼 돌며 흐름 + 모터 축."""
    pitch = 2 * math.pi * RT / NT
    def pat(Pw, a=a):
        ang = np.arctan2(Pw[:, 2] - (-3.5), Pw[:, 1] - WY)
        s = ((Pw[:, 0] / pitch) - (ang - a) / (2 * math.pi)) % 1.0
        return np.where(s < 0.42, 1, -1)
    ms = [cyl(RWORM, WX1 - WX0, 18, 'steel', pattern=pat, oid=40).xf(chain(T((WX0 + WX1) / 2, WY, -3.5), RYX))]
    ms.append(cyl(0.22, MX1 - WX0 + 0.6, 8, 'steel', oid=41).xf(chain(T((MX1 + WX0) / 2, WY, -3.5), Rx(a), RYX)))
    return ms

def armature(a):
    """전기자: 극 3개(철심 + 구리 코일) + 정류자. 축 x. a = 회전각."""
    ms = []
    R = chain(T(MCX - 0.6, WY, -3.5), Rx(a))
    for k in range(3):
        b = k * 2 * math.pi / 3
        shoe = [(2.15 * math.cos(b + q), 2.15 * math.sin(b + q)) for q in np.linspace(-0.75, 0.75, 7)]
        shoe += [(1.8 * math.cos(b + q), 1.8 * math.sin(b + q)) for q in np.linspace(0.75, -0.75, 7)]
        ms.append(extrude(shoe, 4.6, 'steel', oid=50).xf(chain(R, Ry(math.pi / 2))))
        ms.append(box(4.6, 1.3, 0.7, 'steel', oid=51).xf(chain(R, Rx(b - math.pi / 2), T(0, 1.1, 0))))
        ms.append(box(3.8, 0.9, 1.35, 'copper' if k else 'brass', oid=52 + (k == 0)).xf(chain(R, Rx(b - math.pi / 2), T(0, 1.15, 0))))
    C = chain(T(MX1 - 1.3, WY, -3.5), Rx(a))
    ms.append(cyl(0.75, 1.0, 12, 'copper', oid=55).xf(chain(C, RYX)))
    for k in range(3):
        ms.append(box(1.04, 0.1, 0.14, 'dark', oid=56).xf(chain(C, Rx(k * 2 * math.pi / 3), T(0, 0.75, 0))))
    return ms

def linkage(c):
    """크랭크·막대·레버·와이퍼 팔을 출력축 위상 c(바퀴)로. 돌려줌: 메쉬, 점들."""
    th = 2 * math.pi * c
    Cp = O + RC * np.array([math.cos(th), math.sin(th)])
    psi = psi_of(c); A = psi + OFFA
    B1 = P1 + LEV * np.array([math.cos(psi), math.sin(psi)])
    v2 = LEV2 * np.array([math.cos(psi + BETA), math.sin(psi + BETA)])
    D1 = P1 + v2; D2 = P2 + v2
    ms = []
    ms.append(bar2(O, Cp, 1.3, 0.5, ZCR, 'steel', 60))
    ms.append(sphere(0.55, 10, 'brass', oid=61).xf(T(Cp[0], Cp[1], ZR1)))
    ms.append(beam((Cp[0], Cp[1], ZR1), (B1[0], B1[1], ZR1), 0.42, 'alu2', oid=62))
    ms.append(bar2(P1, B1, 1.2, 0.5, ZR1 - 0.45, 'steel', 63))
    ms.append(sphere(0.5, 10, 'brass', oid=61).xf(T(B1[0], B1[1], ZR1)))
    ms.append(bar2(P1, D1, 1.1, 0.5, ZR2 - 0.4, 'steel', 64))
    ms.append(bar2(P2, D2, 1.1, 0.5, ZR2 - 0.4, 'steel', 64))
    ms.append(beam((D1[0], D1[1], ZR2), (D2[0], D2[1], ZR2), 0.38, 'alu2', oid=65))
    for D in (D1, D2): ms.append(sphere(0.48, 10, 'brass', oid=61).xf(T(D[0], D[1], ZR2)))
    # 와이퍼 팔 + 블레이드
    for (P, arm, bl, oid) in ((P1, ARM1, BL1, 70), (P2, ARM2, BL2, 74)):
        d = np.array([math.cos(A), math.sin(A)]); n = np.array([-d[1], d[0]])
        ms.append(cyl(1.5, 1.6, 12, 'armc', oid=oid).xf(chain(T(P[0], P[1], ZARM - 0.2), RZX)))
        ms.append(bar2(P + d * 1.0, P + d * 13, 2.2, 1.2, ZARM, 'armc', oid))
        ms.append(bar2(P + d * 13, P + d * arm - n * 0.6, 1.1, 0.7, ZARM - 0.2, 'armc', oid + 1))
        tip = P + d * arm - n * 0.6
        ms.append(bar2(tip - d * bl / 2 - n * 0.4, tip + d * bl / 2 - n * 0.4, 1.0, 0.8, ZBL + 0.4, 'armc', oid + 2))
        ms.append(bar2(tip - d * bl / 2 - n * 0.4, tip + d * bl / 2 - n * 0.4, 0.35, 0.6, ZBL - 0.25, 'rubber', oid + 3))
    return ms, dict(Cp=Cp, B1=B1, D1=D1, D2=D2, A=A, psi=psi)

# =====================================================================
# 빗방울(유리 위, 고정 위치 140개): 블레이드가 지나간 뒤 출력축 위상으로 다시 맺힘
_ND = 150
_di = np.arange(_ND)
_yy = 2 + hash01(_di, 11) * (GLH - 4)
_half = GLB - (GLB - GLT) * _yy / GLH - 2
DX = (hash01(_di, 12) * 2 - 1) * _half; DY = _yy
DTHR = 0.18 + 0.7 * hash01(_di, 13)
def _drop_polar():
    out = []
    for (P, arm, bl) in ((P1, ARM1, BL1), (P2, ARM2, BL2)):
        r = np.hypot(DX - P[0], DY - P[1]); a = np.arctan2(DY - P[1], DX - P[0])
        ins = (r > arm - bl / 2 - 0.5) & (r < arm + bl / 2 + 0.5) & (a > PARK_DEG * math.pi / 180 - 0.02) & (a < math.radians(PARK_DEG) + (PSI_MAX - PSI_MIN) + 0.02)
        out.append((ins, a - OFFA))
    return out
DPOL = _drop_polar()
def drop_vis(c):
    vis = np.ones(_ND, bool); cm = c % 1.0
    for (ins, psi_d) in DPOL:
        cu = np.interp(psi_d, UPP, UPC) % 1.0; cd = np.interp(psi_d, DNP, DNC) % 1.0
        since = np.minimum((cm - cu) % 1.0, (cm - cd) % 1.0)
        vis &= ~(ins & (since < DTHR))
    return vis

# =====================================================================
# 카메라(모두 정사영, 각도는 도트 각(방위 45° 단위, 높이 0/14.48/30°))
def shot(target, half, ycen=292, yaw=0, elev=14.4775, xcen=135):
    y, e = math.radians(yaw), math.radians(elev)
    d = np.array([math.sin(y) * math.cos(e), math.sin(e), math.cos(y) * math.cos(e)])
    tg = np.asarray(target, float)
    f = -d; r = np.cross(f, (0.0, 1.0, 0.0)); r /= np.linalg.norm(r); up = np.cross(r, f)
    ppu = 240.0 / half; w = (240 - ycen) / ppu; wx = (xcen - 135) / ppu
    tg2 = tg - up * w - r * wx
    return (tg2 + d * 400.0, tg2, half)
def cam_of(sh): return Cam(sh[0], sh[1], ortho=sh[2], snap=False)
def mix(a, b, k):
    e = ease(k)
    return (lerp(a[0], b[0], e), lerp(a[1], b[1], e), float(math.exp(lerp(math.log(a[2]), math.log(b[2]), e))))
FULL = ((0.0, 24.0, 0.0), 142.0, 290)
def cam_for(cx):
    sid = cx.seg['id']; b = cx.u / cx.beat      # 카메라는 휘지 않은 시간(부드럽게)
    if sid in ('real', 'end'): return cam_of(shot(*FULL))
    if sid == 'motor':
        return cam_of(mix(shot((MX1 - 1.5, WY, -3.5), 12.0, 305, -45), shot((MCX - 3.0, WY + 0.3, -3.5), 13.5, 305, -45), b / 8))
    if sid == 'worm':
        a = shot((WX0 + 1.5, WY + 0.6, -3.5), 4.6, 310, 0, 0.0); c = shot((O[0] + 0.6, O[1] - 1.3, -3.5), 7.6, 306, 0, 0.0)
        return cam_of(mix(a, c, (b - 0.5) / 6.5))
    if sid == 'crank':
        a = shot((O[0] + 0.5, O[1] + 0.5, -2.0), 9.0, 312, 45, 30.0); c = shot((O[0] - 12.0, O[1] + 3.5, -2.0), 17.0, 312, 45, 30.0)
        return cam_of(mix(a, c, (b - 1.0) / 6.5))
    if sid == 'link':
        a = shot((-23.0, -6.0, -1.0), 40.0, 330, 0, 0.0); c = shot((-14.0, 12.0, -1.0), 58.0, 300, 0, 0.0)
        return cam_of(mix(a, c, b / 8))
    if sid == 'park':
        a = shot((-6.0, 6.0, 0.0), 70.0, 312); c = shot(*FULL)
        return cam_of(mix(a, c, (b - 0.5) / 7.0))
    return cam_of(shot(*FULL))
def cam_inset():
    return cam_of(shot((O[0] + 1.6 * math.cos(FINGER_A), O[1] + 1.6 * math.sin(FINGER_A), -3.0), 10.0, 240, 0, 0.0))

# =====================================================================
# 2D 도구(원본 270x480)
_TXT = {}
FD = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'fonts')
def tmask(s, bold=True):
    key = (s, bold)
    if key not in _TXT:
        f = ImageFont.truetype(os.path.join(FD, 'Galmuri11-Bold.ttf' if bold else 'Galmuri11.ttf'), 11)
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
RAIN = np.array([134, 200, 240.0])

def chip_box(img, s, x, y, bg, fg, center=False, bold=None, pad=3):
    if bold is None: bold = not any(ch.isdigit() for ch in s)
    w = tw(s, bold) + 2 * pad
    if center: x = x - w // 2
    x = int(max(4, min(266 - w, x)))
    rect(img, x - 1, y - 1, x + w + 1, y + 14, INKC); rect(img, x, y, x + w, y + 13, bg)
    ntext(img, s, x + pad, y + 1, fg, bold, shadow=False)
    return x, w
def star(img, x, y, r, col=YL):
    for a in np.linspace(0, 2 * math.pi, 8, endpoint=False):
        line2(img, x + 2 * math.cos(a), y + 2 * math.sin(a), x + r * math.cos(a), y + r * math.sin(a), col)
def callout(img, s, ax, ay, bx, by):
    w = tw(s) + 6
    bx = int(max(4, min(266 - w, bx)))
    cxb = bx + w / 2; cyb = by + 7
    ex = bx if ax < bx else (bx + w if ax > bx + w else cxb); ey = by + 13 if ay > by + 13 else (by if ay < by else cyb)
    line2(img, ex, ey, ax, ay, INKC); line2(img, ex + 1, ey, ax + 1, ay, WH)
    rect(img, ax - 1, ay - 1, ax + 2, ay + 2, YL)
    rect(img, bx - 1, by - 1, bx + w + 1, by + 15, INKC); rect(img, bx, by, bx + w, by + 14, WH)
    ntext(img, s, bx + 3, by + 1, INKC, True, shadow=False)

def hud(img, cx):
    """위 계기판(원본 y 155~172): 속도 눈금 6칸 · 가운데 속도 칩('2배 빨리!' 튀어나옴) · 오른쪽 모터 rpm(굴러감)."""
    sid = cx.seg['id']; f = F[sid]; st = STEP[sid]; age = cx.u
    y = 158
    rect(img, 4, y - 3, 266, y + 16, (12, 12, 24)); rect(img, 4, y - 3, 266, y - 2, (58, 68, 102))
    ntext(img, '속도', 8, y, (139, 155, 180), True, shadow=False)
    for k in range(6):
        x0 = 34 + k * 9; on = k < st
        col = (254, 174, 52) if k < 4 else (247, 118, 34) if k < 5 else (228, 59, 68)
        rect(img, x0, y + 1, x0 + 7, y + 12, col if on else (38, 43, 68))
        if on: rect(img, x0, y + 1, x0 + 7, y + 3, (254, 231, 97))
    prev = cx.ep.segs[cx.si - 1]['id'] if cx.si > 0 else None
    if prev and age < 0.75:
        if sid == 'motor': s = f"{F['motor']}배 느리게!"
        elif sid == 'end': s = '실제 속도!'
        else: s = f"{F[prev] // f}배 빨리!"
        pop = 2 if age < 0.12 else 1 if age < 0.3 else 0
        x, w = chip_box(img, s, 129, y - pop, YL, INKC, center=True)
        if age < 0.12: rect(img, x - 3, y - pop - 3, x + w + 3, y - pop - 2, WH)
    else:
        s = '실제 속도' if f == 1 else f'1/{f}'
        chip_box(img, s, 129, y, (58, 68, 102) if f > 1 else RD, WH, center=True)
    x1 = 264; rect(img, 176, y - 1, x1, y + 14, INKC); rect(img, 177, y, x1 - 1, y + 13, (18, 40, 36))
    old = None
    if sid == 'park' and T_STOP <= uw_of(cx) < T_ON: val = '0'
    elif sid == 'real' and cx.t < 1.5:
        k = 1 - (1 - cx.t / 1.5) ** 3; val = f'{int(RPM_ARM * k):,}'
    else:
        val = rpm_txt(f); old = rpm_txt(F[prev]) if (prev and age < 0.3) else None
    ntext(img, 'rpm', x1 - 3, y + 1, (99, 199, 77), False, shadow=False, right=True)
    if old is None or old == val:
        ntext(img, val, x1 - 24, y + 1, (190, 255, 160), False, shadow=False, right=True)
    else:
        k = ease(age / 0.3); off = int(round(14 * k))
        sub = np.zeros_like(img[y:y + 13]); sub[:] = (18, 40, 36)
        ntext(sub, old, x1 - 24, 1 - off, (190, 255, 160), False, shadow=False, right=True)
        ntext(sub, val, x1 - 24, 15 - off, (190, 255, 160), False, shadow=False, right=True)
        img[y:y + 13, 177:x1 - 22] = sub[:, 177:x1 - 22]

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
    aw = tw(a, not any(ch.isdigit() for ch in a)) + 8
    rect(img, 135 - aw // 2 - 1, y + 19, 135 + aw // 2 + 1, y + 33, INKC); rect(img, 135 - aw // 2, y + 20, 135 + aw // 2, y + 32, (60, 18, 24))
    ntext(img, a, 135, y + 20, (255, 96, 96), not any(ch.isdigit() for ch in a), center=True, shadow=False)

def end_sign(img, a):
    s = '구독 + 댓글'; w = tw(s) + 12; x = 135 - w // 2; y = 386
    sub = img.copy()
    rect(sub, x, y, x + w, y + 14, OR); rect(sub, x + 2, y - 1, x + w - 2, y + 15, OR)
    ntext(sub, s, x + 6, y + 1, WH, True, shadow=False)
    img[:] = img * (1 - a) + sub * a

def background(ts):
    """밤 빗속: 남색 바탕 + 비스듬한 빗줄기(실제 시간 ts 기준으로 떨어짐, 느린 장에선 느리게)."""
    bg = np.zeros((480, 270, 3)); bg[:] = (20, 22, 40)
    bg[300:] += np.array([4.0, 4, 8])
    for k in range(70):
        x0 = hash01(k, 21) * 300 - 15; sp = 260 + 140 * hash01(k, 22); L = 6 + 6 * hash01(k, 23)
        y = (hash01(k, 24) * 520 + ts * sp) % 520 - 20; x = x0 - (y * 0.18)
        col = (70, 86, 130) if k % 3 else (110, 130, 180)
        line2(bg, x, y, x - L * 0.18, y - L, col)
    return bg

def splat(img, x, y, age):
    """박마다 굵은 빗방울 하나가 '톡' 떨어져 퍼짐."""
    if age > 0.32: return
    r = 1.5 + age * 30; a = 1 - age / 0.32
    col = RAIN * a + np.array([20, 22, 40.0]) * (1 - a)
    for q in np.linspace(0, 2 * math.pi, 18, endpoint=False):
        xx, yy = int(x + r * math.cos(q)), int(y + r * 0.55 * math.sin(q))
        if 0 <= yy < 480 and 0 <= xx < 270: img[yy, xx] = col
    if age < 0.08: rect(img, x - 1, y - 1, x + 2, y + 2, WH)

# =====================================================================
def draw3(cx):
    sid = cx.seg['id']; b = cx.u / cx.beat; f = F[sid]
    cam = cam_for(cx)
    uw = uw_of(cx); rev = rev_of(cx); c = rev % 1.0
    w = 2 * math.pi * rev + TH_OFF                 # 웜휠·크랭크 각
    a_arm = 2 * math.pi * rev * GEAR               # 모터 각
    ts = seg_time(cx.si, uw)
    lk, pts = linkage(c)
    wm = wheel_meshes(w)
    if sid == 'worm':                               # 웜기어 장: 앞쪽 크랭크·막대 층을 걷어 내고 봄(절개)
        lk = [m_ for m_ in lk if m_.oid >= 70]; wm = [m_ for m_ in wm if m_.oid != 34]
    ms = list(static_car()) + wm + worm_meshes(-a_arm) + armature(a_arm) + lk
    bg = background(ts)
    fr = render(ms, cam, M, bg=bg)
    img = fr.col
    proj = lambda P: cam.proj(np.asarray(P, float))[0]
    ppu = 240.0 / cam.ortho
    glass_view = sid in ('real', 'end', 'park', 'link')
    # 유리 위 빗방울
    if glass_view:
        vis = drop_vis(c)
        P = np.stack([DX[vis], DY[vis], np.full(vis.sum(), 0.45)], 1)
        sz = 2 if ppu > 3 else 1
        points(fr, P, RAIN, sz)
        if sz == 1: points(fr, P + np.array([0.0, 0.6, 0.0]), np.array([200, 230, 255.0]), 1)
    # 박마다 '톡': 빗방울(유리가 보일 때) + 지금 일하는 부품에 노란 별
    bs = cx.beat_since; kb = cx.beat_idx
    if bs < 0.32 and glass_view:
        q = hash01(kb, 31); yy_ = 12 + hash01(kb, 32) * 52; hx_ = GLB - (GLB - GLT) * yy_ / GLH - 8
        xx_ = (q * 2 - 1) * hx_
        p = proj((xx_, yy_, 0.5)); splat(img, p[0], p[1], bs)
    if bs < 0.12:
        r = 3 + 50 * bs
        if sid == 'motor':
            for s in (1, -1):
                p = proj((MX1 - 1.3, WY + s * 0.8, -3.4)); star(img, p[0], p[1], r)
        elif sid == 'worm':
            p = proj((O[0], O[1] - RT, ZWM + 0.6)); star(img, p[0], p[1], r)
        elif sid == 'crank':
            p = proj((pts['Cp'][0], pts['Cp'][1], ZR1)); star(img, p[0], p[1], r)
        elif sid == 'link':
            p = proj((pts['B1'][0], pts['B1'][1], ZR1)); star(img, p[0], p[1], r)
        elif sid == 'park':
            p = proj((O[0] + 1.95 * math.cos(FINGER_A), O[1] + 1.95 * math.sin(FINGER_A), ZW1 + 0.2)); star(img, p[0], p[1], r)
    # 장별 설명
    if sid == 'motor':
        p = proj((MCX - 0.6, WY + 2.6, -3.9)); callout(img, '자석', p[0], p[1], 14, 236)
        if b >= 2:
            q = proj((MCX - 0.6, WY + 1.2 * math.cos(a_arm), -3.5 + 1.2 * math.sin(a_arm) * 0 - 0.3)); callout(img, '코일(구리선)', q[0], q[1], 150, 360)
        chip_box(img, f'실제 시간: 1바퀴 {ARM_MS:.0f}ms', 8, 212, (58, 68, 102), WH)
        c0 = proj((MX1 + 0.8, WY, -3.5)); R0 = 2.2 * ppu
        pp = [(c0[0] + R0 * 0.5 * math.cos(-a_arm + qq), c0[1] + R0 * math.sin(-a_arm + qq)) for qq in np.linspace(0, 1.8, 14)]
        for k in range(len(pp) - 1): line2(img, *pp[k], *pp[k + 1], YL)
        arrow2(img, *pp[-2], *pp[-1], YL, 4)
    if sid == 'worm':
        p = proj(((WX0 + WX1) / 2 - 1.0, WY - 0.6, -3.0)); callout(img, '웜(나사)', p[0], p[1], 150, 360)
        if b >= 2:
            q = proj((O[0] - 2.0, O[1] + 2.2, ZW1)); callout(img, f'웜휠(이 {NT}개)', q[0], q[1], 12, 222)
        # 살아 있는 계기: 모터 바퀴 수 → 휠 각도
        r0 = REV0[cx.si]; turns = (rev - r0) * GEAR; deg = (rev - r0) * 360
        chip_box(img, f'모터 {turns:4.1f}바퀴', 168, 222, (58, 68, 102), WH)
        chip_box(img, f'→ 휠 {deg:4.1f}°', 168, 238, OR, WH)
    if sid == 'crank':
        # 크랭크 핀이 그리는 원(점선) + 한 방향 화살표
        cc = proj((O[0], O[1], ZR1)); pr = RC * ppu
        for k in range(36):
            if k % 2: continue
            q0 = 2 * math.pi * k / 36; q1 = 2 * math.pi * (k + 1) / 36
            P0 = proj((O[0] + RC * math.cos(q0), O[1] + RC * math.sin(q0), ZR1)); P1_ = proj((O[0] + RC * math.cos(q1), O[1] + RC * math.sin(q1), ZR1))
            line2(img, *P0, *P1_, YL)
        th = 2 * math.pi * c
        a0 = proj((O[0] + (RC + 1.2) * math.cos(th + 0.5), O[1] + (RC + 1.2) * math.sin(th + 0.5), ZR1))
        a1 = proj((O[0] + (RC + 1.2) * math.cos(th + 0.9), O[1] + (RC + 1.2) * math.sin(th + 0.9), ZR1))
        arrow2(img, *a0, *a1, YL, 4, 2)
        p = proj((pts['Cp'][0], pts['Cp'][1], ZR1)); callout(img, '크랭크 핀', p[0], p[1], 180, 222)
        if b >= 4:
            q = proj((pts['B1'][0], pts['B1'][1], ZR1)); callout(img, '레버: 왔다 갔다', q[0], q[1], 12, 360)
            if b < 5.2: chip_box(img, '반전!', 112, 222, YL, INKC)
    if sid == 'link':
        # 레버 끝이 그리는 호(점선) + 살아 있는 각도 계기
        for k in range(24):
            q0 = PSI_MIN + (PSI_MAX - PSI_MIN) * k / 24
            if k % 2: continue
            q1 = PSI_MIN + (PSI_MAX - PSI_MIN) * (k + 1) / 24
            P0 = proj((P1[0] + LEV * math.cos(q0), P1[1] + LEV * math.sin(q0), ZR1)); P1_ = proj((P1[0] + LEV * math.cos(q1), P1[1] + LEV * math.sin(q1), ZR1))
            line2(img, *P0, *P1_, (134, 200, 240))
        p = proj((O[0] + RC * 0.5 * math.cos(2 * math.pi * c), O[1] + RC * 0.5 * math.sin(2 * math.pi * c), ZCR)); callout(img, '크랭크(돎)', p[0], p[1], 170, 360)
        q = proj((pts['B1'][0], pts['B1'][1], ZR1))
        if b >= 2: callout(img, '레버(왕복)', q[0], q[1], 14, 222)
        deg = math.degrees(pts['A']) - PARK_DEG
        gx, gy, gr = 238, 248, 18
        rect(img, gx - gr - 5, gy - gr - 6, gx + gr + 6, gy + 18, INKC); rect(img, gx - gr - 4, gy - gr - 5, gx + gr + 5, gy + 17, (24, 20, 37))
        for k in range(21):
            qq = math.pi - math.radians(SWEEP_DEG) * k / 20 * (180 / SWEEP_DEG) * (SWEEP_DEG / 180)
            qq = math.pi * (1 - k / 20)
            rect(img, gx + gr * math.cos(qq), gy - gr * math.sin(qq), gx + gr * math.cos(qq) + 1, gy - gr * math.sin(qq) + 1, (58, 68, 102))
        qa = math.pi * (1 - min(1, deg / SWEEP_DEG))
        line2(img, gx, gy, gx + (gr - 2) * math.cos(qa), gy - (gr - 2) * math.sin(qa), OR)
        ntext(img, f'{deg:3.0f}°', gx, gy + 3, WH, False, center=True)
    if sid == 'park':
        on = not (P_OFF * BEAT <= uw < T_ON)
        stopped = T_STOP <= uw < T_ON
        s = '스위치 ON' if on else '스위치 OFF'
        chip_box(img, s, 10, 222, (60, 160, 80) if on else RD, WH)
        if (P_OFF * BEAT <= uw < P_OFF * BEAT + 0.4) or (T_ON <= uw < T_ON + 0.4): chip_box(img, '딸깍!', 10, 238, YL, INKC)
        if P_OFF * BEAT <= uw < T_STOP: chip_box(img, '맨 아래까지 계속', 10, 238 if uw > P_OFF * BEAT + 0.4 else 254, OR, WH)
        if stopped: chip_box(img, '접점 끊김 = 멈춤', 10, 238, YL, INKC)
        # 확대경: 톱니바퀴 위 파킹 접점
        ic = cam_inset()
        sub = [m for m in ms if m.oid in (13, 25, 26, 30, 31, 32, 33, 34, 6)]
        inb = np.zeros((480, 270, 3)); inb[:] = (24, 20, 37)
        ins = render(sub, ic, M, bg=inb).col
        sp = proj((O[0] + 1.95 * math.cos(FINGER_A), O[1] + 1.95 * math.sin(FINGER_A), ZW1))
        magnifier(img, ins, 222, 300, 36, src_xy=(sp[0], sp[1]))
        ntext(img, '파킹 접점', 222, 340, YL if not stopped else WH, True, center=True)
    if sid in PAIN and b >= 1:
        chip_box(img, PAIN[sid], 135, 386, (60, 18, 24), (255, 200, 200), center=True)
    img[:150] = bg[:150]; img[404:] = bg[404:]
    img[150:151] = (58, 68, 102); img[403:404] = (58, 68, 102)
    hud(img, cx); banner(img, cx)
    if sid in ('real', 'end'): end_sign(img, 0.3)
    return img

# =====================================================================
# 효과음: 장(8박 사이클)에서 k/8 = k번째 박. 실제 속도 구간(사이클 = 1왕복)은 끝에서 꺾일 때 '툭'.
_b = lambda k: k / 8
SFX = {
    'real': [],
    'motor': [(0.0, 'clunk', 0.8)] + [(_b(k), 'tick', 0.7 if k % 2 == 0 else 0.45) for k in range(8)],
    'worm': [(_b(k), 'tick', 0.6) for k in range(8)] + [(_b(0), 'click', 0.6), (_b(4), 'click', 0.6)],
    'crank': [(_b(k), 'tick', 0.45) for k in range(1, 8, 2)] + [(_b(k), 'clunk', 0.5) for k in range(0, 8, 2)],
    'link': [(_b(k), 'whoosh', 0.5) for k in range(0, 8, 2)] + [(_b(k), 'tick', 0.45) for k in range(1, 8, 2)],
    'park': [(_b(0), 'tick', 0.5), (_b(1), 'tick', 0.5), (_b(2), 'click', 1.0), (_b(3), 'tick', 0.4), (_b(4), 'tick', 0.4),
             (_b(5.5), 'click', 1.0), (_b(6), 'tick', 0.5), (_b(7), 'tick', 0.5)],
    'end': [],
}

# 모터 윙 소리(단마다 +6반음, 실제 속도가 가장 높음) + 빗소리 + 와이퍼가 끝에서 꺾일 때 고무 '툭'
_orig_music = _dpc.Episode.music
def _music(self):
    out = _orig_music(self)
    if getattr(self.m, '__name__', '') != __name__: return out
    SR = _chip.SR; n = len(out); t = np.arange(n) / SR
    fq = np.zeros(n); amp = np.zeros(n)
    for i, s in enumerate(self.segs):
        i0, i1 = int(s['t0'] * SR), min(n, int(s['t1'] * SR))
        st = STEP[s['id']]; fq[i0:i1] = 620.0 * 2 ** (-(6 - st) * 0.5)
        amp[i0:i1] = 0.45 + 0.1 * st
        if s['id'] == 'park':
            a0, a1 = int((s['t0'] + T_STOP) * SR), int((s['t0'] + T_ON) * SR); amp[a0:a1] = 0.0
    k = int(0.1 * SR); ker = np.ones(k) / k
    fq = np.convolve(fq, ker, 'same'); amp = np.convolve(amp, ker, 'same')
    fq[:k] = fq[k]; fq[-k:] = fq[-k - 1]; amp[:k] = amp[k]; amp[-k:] = amp[-k - 1]
    ph = 2 * np.pi * np.cumsum(fq * (1 + 0.003 * np.sin(2 * np.pi * 6 * t))) / SR
    wh = (np.sin(ph) + 0.4 * np.sin(2 * ph) + 0.2 * np.sign(np.sin(3 * ph)) * 0.3) * amp
    rng = np.random.default_rng(48); nz = rng.standard_normal(n)
    rain = np.convolve(nz, np.ones(4) / 4, 'same') - np.convolve(nz, np.ones(40) / 40, 'same')
    rain *= 0.5 + 0.5 * (np.convolve(rng.random(n) > 0.9993, np.ones(int(0.01 * SR)), 'same') > 0)
    # 끝에서 꺾임(출력축 위상이 C_MIN/C_MAX를 지날 때): 1ms 간격으로 찾음
    ts = np.arange(0, self.dur, 0.001); rv = np.array([rev_global(x) for x in ts])
    thunk = np.zeros(n)
    for cc, g in ((C_MIN, 1.0), (C_MAX, 0.8)):
        kk = np.floor(rv - cc); hit = np.nonzero(np.diff(kk) > 0)[0]
        for j in hit:
            i0 = int(ts[j + 1] * SR); m = int(0.12 * SR); tt = np.arange(m) / SR
            sig = np.sin(2 * np.pi * np.cumsum(90 * (1 + 1.5 * np.exp(-tt * 40))) / SR) * np.exp(-tt / 0.04)
            sq = np.sin(2 * np.pi * np.cumsum(900 + 2500 * tt) / SR) * np.exp(-tt / 0.03) * 0.35
            seg = thunk[i0:i0 + m]; seg += (sig + sq)[:len(seg)] * g
    rm = np.sqrt(np.mean(out ** 2)) + 1e-9
    def norm(x, lvl): return x * (rm / (np.sqrt(np.mean(x ** 2)) + 1e-9)) * lvl
    out = out + norm(wh, 0.45) + norm(rain, 0.22) + norm(thunk, 0.9)
    out = out / max(1e-6, np.abs(out).max())
    out = np.tanh(out * 2.2) / np.tanh(2.2) * 0.85   # 툭 소리 봉우리만 눌러 전체 크기를 -14 LUFS 쪽으로
    return out.astype(np.float32)
_dpc.Episode.music = _music
