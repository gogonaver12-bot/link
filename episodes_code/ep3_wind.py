"""원리 #55 풍력발전기 — 2세대 3D 도트, 속도 사다리(2h). 단위: 치수는 m로 적고 장면마다 K배로 키워 그림.
기준 기계: NREL 5MW 기준 풍력발전기(NREL/TP-500-38060). 날개 지름 126m, 허브 높이 90m, 날개 3장(길이 61.5m),
정격 회전 12.1rpm, 기어박스 97배, 발전기 1,173.7rpm, 정격 바람 11.4m/s, 시동 3m/s, 정지 25m/s, 5MW.
날개 끝 속도 = π × 126 × 12.1 / 60 = 79.8m/s = 시속 287km (첫 화면 숫자). 날개 폭·비틀림도 같은 보고서 표.
가정(설명란에 밝힘): 기어 단수 나눔(행성 6 × 평행 97/24 × 평행 4 = 97), 톱니 크기, 발전기·나셀 크기, 발전기는 6극 자석으로 단순화.
속도 사다리: 실제 → 65배 느리게(발전기, 한 바퀴 4박) → 16배(기어박스, 빠른 축 한 바퀴 1박) → 4배(날개 단면) → 실제(각도 조절) → 실제.
매 장 4배 빨라지고 부품은 안(발전기) → 밖(날개). 곡 beats/n-wind 72bpm 11마디.
코어(dp3_core)는 안 고침: 이 모듈이 불러졌을 때만 compose 뒤에 계기판·장 제목을 덧그리고 음악에 바람·회전음을 더함."""
import numpy as np, math, sys, os, json
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, HERE)
from pix3d import *
from lab3d import MATS as _LM, BG, hx, ease, lerp, hash01, arrow2, chevrons, magnifier
from PIL import Image, ImageDraw
import dp3_core, dp_core, chip

ENGINE3 = True
WATERMARK = True
TEXT_PLATE = True
HIDE_CORE_SPEED = True   # 위 계기판 칩이 속도 글을 대신함(겹침 방지)
NEXT_TEXT = '다음 원리: 목소리는 몸 어디서 어떻게 날까?'
SCENE_Y = 120
LOOP_MODE = 'cycle'

# ---------------- 실제 숫자(모두 여기서 계산) ----------------
ROTOR_D = 126.0; HUB_H = 90.0; BLADE_L = 61.5; HUB_D = 3.0          # m (NREL 5MW)
TOWER_H = 87.6; TOWER_D0, TOWER_D1 = 6.0, 3.87; OVERHANG = 5.0
ROTOR_RPM = 12.1; GEAR = 97.0
GEN_RPM = ROTOR_RPM * GEAR                                         # 1173.7
WIND = 11.4; CUT_IN = 3.0; CUT_OUT = 25.0; P_MW = 5
OMEGA = ROTOR_RPM * 2 * math.pi / 60                               # 1.267 rad/s
TIP = OMEGA * ROTOR_D / 2                                          # 79.8 m/s
TIP_KMH = TIP * 3.6                                                # 287
TSR = TIP / WIND                                                   # 7.0
REV_S = 60 / ROTOR_RPM                                             # 4.96초에 한 바퀴
GEN_PERIOD = 60 / GEN_RPM                                          # 0.0511초
GEN_POLES = 6                                                      # 그림: 6극(극쌍 3) → 한 바퀴에 물결 3번
WAVES_PER_REV = GEN_POLES // 2
Z_SUN, Z_PLA, Z_RING = 24, 48, 120                                 # 행성 단(가정): 1 + 120/24 = 6
Z_A, Z_B = 97, 24                                                  # 평행 1단(가정): 97/24 = 4.04
Z_C, Z_D = 88, 22                                                  # 평행 2단(가정): 4
R_PLA = 1 + Z_RING / Z_SUN; R_AB = Z_A / Z_B; R_CD = Z_C / Z_D
GEAR_CALC = R_PLA * R_AB * R_CD                                    # 97.0
RPM_SUN = ROTOR_RPM * R_PLA                                        # 72.6
RPM_IMS = RPM_SUN * R_AB                                           # 293.4
R_SEC = 40.45; C_SEC = 3.256; TW_SEC = 4.188                       # 단면 자리(NREL 표): 반지름, 폭, 비틀림
V_SEC = OMEGA * R_SEC                                              # 그 자리 날개 속도 51m/s
A_IND = 1 / 3                                                      # 날개 앞에서 바람이 느려지는 비(베츠 최적값 가정)
PHI_SEC = math.atan2(WIND * (1 - A_IND), V_SEC)                    # 맞는 바람 각(회전면 기준) 약 8.4°
FWD_PCT = math.sin(PHI_SEC) * 100                                  # 양력 중 앞으로 끄는 몫 약 15%
PITCH_RATE = 8.0; YAW_RATE = 0.3                                   # °/s (NREL)
PITCH_TAB = [(11.4, 0.0), (12, 3.83), (13, 6.60), (14, 8.70), (15, 10.45), (16, 12.06), (17, 13.54), (18, 14.92), (25, 23.47)]
WIND_GUST = 15.0
def pitch_of(v): return float(np.interp(v, [a for a, _ in PITCH_TAB], [b for _, b in PITCH_TAB]))

BPM = json.load(open(os.path.join(HERE, 'dot-principle', 'beats', 'n-wind', 'beat.json')))['bpm']
BEAT = 60 / BPM
REAL_PERIOD = REV_S / 3            # 한 사이클 = 날개 한 장이 다음 날개 자리까지(1/3바퀴) → 끝이 처음과 똑같이 이어짐
CYCLE_BEATS = 2
LADDER = [4.0, 1.0, 0.25]          # 발전기 한 바퀴에 걸리는 박 수(매 장 4배 빨라짐)
RATIOS = [b * BEAT / GEN_PERIOD for b in LADDER]                   # 65.2, 16.3, 4.07
def slowlab(r): return f'{r:.0f}배 느리게'
def _slow(r): return REAL_PERIOD * r / (CYCLE_BEATS * BEAT)
GEN_MS = GEN_PERIOD * 1000

def hook_caps():
    out = []; n = 12
    for k in range(n + 1):
        b = 2.0 * k / n; e = 1 - (1 - k / n) ** 3
        out.append((round(b, 4), '느려 보여도 끝은', f'시속 {TIP_KMH * e:.0f}km', f'Looks slow. The tip: {TIP_KMH:.0f} km/h'))
    out.append((2.0001, '바람이 어떻게', '전기가 될까?', 'How does wind become power?'))
    out.append((3.0, '맨 안쪽부터', '열어 보자', 'Open it from the inside'))
    return out

SEGMENTS = [
    dict(id='real', bars=1, label='실제 속도', slow=_slow(1), caps=hook_caps()),
    dict(id='gen', bars=2, slow=_slow(RATIOS[0]), label=slowlab(RATIOS[0]), q='전기는 어디서?', a='자석이 코일 옆을 지날 때',
         caps=[(0, '맨 안쪽은', '발전기', 'Deep inside: the generator'), (1, '실제론 1분에', f'{GEN_RPM:,.0f}바퀴', f'Really {GEN_RPM:,.0f} turns a minute'),
               (2, '자석이 돌면', '코일 속 전자가', 'Magnets sweep past the coils'), (3, '이리저리', '떠밀려', 'and shove the electrons'),
               (4, 'N극이 오면 이쪽', 'S극이 오면 저쪽', 'N pushes one way, S the other'), (5, '한 바퀴에', f'물결 {WAVES_PER_REV}번', f'{WAVES_PER_REV} waves per turn'),
               (6, '이게 바로', '전자기 유도', 'Electromagnetic induction'), (7, '근데 누가', '이렇게 빨리 돌려?', 'But what spins it this fast?')]),
    dict(id='gear', bars=2, slow=_slow(RATIOS[1]), label=slowlab(RATIOS[1]), q='누가 빨리 돌리나?', a=f'기어 3단 = {GEAR_CALC:.0f}배',
         caps=[(0, '4배 빨리!', '기어박스', 'The gearbox'), (1, '작은 톱니가', f'1분 {GEN_RPM:,.0f}바퀴', f'Small gear: {GEN_RPM:,.0f} rpm'),
               (2, '물린 큰 톱니는', f'{R_CD:.0f}배 느려', f'Its big partner: {R_CD:.0f}x slower'), (3, '한 번 더 거치면', f'{RPM_SUN:.0f}바퀴', f'Once more: {RPM_SUN:.0f} rpm'),
               (4, '행성 기어에서', f'또 {R_PLA:.0f}배', f'Planet gears: {R_PLA:.0f}x again'), (5, f'{R_PLA:.0f} x {R_AB:.2f} x {R_CD:.0f}', f'= {GEAR_CALC:.0f}배', f'{R_PLA:.0f} x {R_AB:.2f} x {R_CD:.0f} = {GEAR_CALC:.0f}'),
               (6, f'날개 {ROTOR_RPM}바퀴가', f'{GEN_RPM:,.0f}바퀴로', f'{ROTOR_RPM} rpm in, {GEN_RPM:,.0f} rpm out'), (7, '그럼 날개는', '누가 돌려?', 'So what turns the blades?')]),
    dict(id='blade', bars=2, slow=_slow(RATIOS[2]), label=slowlab(RATIOS[2]), q='날개는 왜 도나?', a='비행기 날개처럼 양력',
         caps=[(0, '날개를 자르면', '비행기 날개 모양', 'Cut a blade: an airfoil'), (1, '바람이 스치면', '양력이 생겨', 'Air flows past: lift'),
               (2, f'양력의 {FWD_PCT:.0f}%쯤이', '앞으로 끌어', f'About {FWD_PCT:.0f}% of lift pulls it forward'), (3, '밀려서가 아니라', '끌려서 돈다', 'Pulled, not pushed'),
               (4, '반전! 날개 끝은', f'바람보다 {TSR:.0f}배 빨라', f'Twist: the tip outruns the wind {TSR:.0f}x'), (5, f'바람 초속 {WIND}m', f'끝은 초속 {TIP:.0f}m', f'{WIND} m/s wind, {TIP:.0f} m/s tip'),
               (6, '그래서 바람이', '비스듬히 와', 'So the air arrives at a slant'), (7, '뿌리부터 끝까지', '비틀린 이유', 'That is why blades twist')]),
    dict(id='ctrl', bars=2, slow=_slow(1), label='실제 속도', q='바람이 세지면?', a='날개를 눕혀 바람을 흘린다',
         caps=[(0, '실제 속도!', '바람이 세지면?', 'Real speed. Stronger wind?'), (1, '더 빨리', '돌 것 같지?', 'It spins faster, right?'),
               (2, '아니, 그대로', f'{ROTOR_RPM}바퀴', f'No. Still {ROTOR_RPM} rpm'), (3, '날개를 살짝 눕혀', '바람을 흘려', 'Blades pitch to spill wind'),
               (4, f'초속 {WIND}m부터', f'늘 {P_MW}MW', f'From {WIND} m/s: a steady {P_MW} MW'), (5, f'초속 {CUT_OUT:.0f}m 넘으면', '아예 멈춰', f'Above {CUT_OUT:.0f} m/s it stops'),
               (6, '머리는 천천히', '바람 쪽으로', 'The head yaws into the wind'), (7, '컴퓨터가', '혼자 다 해', 'A computer runs it all')]),
    dict(id='end', bars=2, slow=_slow(1), label='실제 속도',
         caps=[(0, '양력이 날개를 끌고', f'기어가 {GEAR_CALC:.0f}배', f'Lift turns it, gears speed it {GEAR_CALC:.0f}x'), (1, '자석이 돌아', '전기가 된다', 'Magnets spin: electricity'),
               (2, '한 바퀴에', f'{REV_S:.0f}초', f'One turn takes {REV_S:.0f} seconds'), (3, '느려 보여도 끝은', f'시속 {TIP_KMH:.0f}km', f'Looks slow. The tip: {TIP_KMH:.0f} km/h')]),
]
SFX = {'*': []}   # 효과음은 아래 extra_audio에서 직접 합성
SEG_IDS = [s['id'] for s in SEGMENTS]
_cyc = [BEAT * CYCLE_BEATS * s['slow'] for s in SEGMENTS]
ACC = [sum(SEGMENTS[j]['bars'] * 4 * BEAT / _cyc[j] for j in range(i)) for i in range(len(SEGMENTS))]
PAIN = {'gen': '자전거 발전기 라이트와 같은 원리', 'gear': '자전거 고단 기어 = 빠르지만 힘은 덜',
        'blade': '선풍기를 거꾸로 돌리는 셈', 'ctrl': '태풍 때 멈춰 서 있는 이유'}

# ---------------- 재료 ----------------
MATS = dict(_LM)
MATS['poleN'] = ramp('2e0810', '5e101c', '981c28', 'cc3030', 'ee5a44', 'ffb49a')
MATS['poleS'] = ramp('0a1636', '122a62', '1a4496', '2a66c4', '4e92e6', 'b4dcff')
MATS['lam'] = ramp('14161e', '22262e', '343a46', '4c5464', '6c7688', 'c0c8d8')
MATS['ph_u'] = ramp('2e0810', '5e101c', '981c28', 'cc3030', 'ee5a44', 'ffb49a')
MATS['ph_v'] = ramp('3a2804', '6e4c08', 'a8780e', 'e0aa1c', 'ffd23c', 'fff4b0')
MATS['ph_w'] = ramp('0a1636', '122a62', '1a4496', '2a66c4', '4e92e6', 'b4dcff')
MATS['grass'] = ramp('06100e', '0a1c18', '102a22', '193c3e', '265c42', '3e8948')
MATS['shell'] = ramp('8b9bb4', 'c0cbdc', 'c0cbdc', 'ffffff', 'ffffff', 'ffffff')
MATS['roof'] = ramp('2e0810', '5e101c', '733e39', 'a22633', 'be4a2f', 'e4a672')
MATS['house'] = ramp('3e2731', '733e39', 'b86f50', 'c28569', 'e8b796', 'ead4aa')
MATS['gearA'] = ramp('1e2230', '343a4e', '50586e', '737d96', '9ba6bc', 'd8e0ec')
MATS['gearB'] = ramp('2e1c06', '5a380c', '8a5a14', 'c08a24', 'e6ba48', 'fff0a0')
MATS['gearC'] = ramp('06201e', '0c3a36', '146056', '1e8a78', '34b49a', '9cf0d8')
MATS['gearD'] = ramp('5a1000', 'a02a00', 'e05a08', 'f77622', 'feae34', 'fee761')
MATS['ringg'] = ramp('16181f', '262a34', '3c4250', '5c6474', '8a93a6', 'e2e8f2')
MATS['planet'] = ramp('0a1636', '122a62', '1a4496', '2a66c4', '4e92e6', 'b4dcff')
MATS['sun'] = ramp('3a2804', '6e4c08', 'a8780e', 'e0aa1c', 'ffd23c', 'fff4b0')
MATS['_shiny'] = set(_LM['_shiny']) | {'copper', 'shell'}

INK = (8, 8, 14); WH = (255, 255, 255); YL = (254, 231, 97); OR = (247, 118, 34); RD = (228, 59, 68); NAV = (38, 43, 68); SKYB = (134, 200, 240)
PHC = [hx('e43b44'), hx('feae34'), hx('0099db')]

def AX(): return Rz(-math.pi / 2)     # lathe의 y축 → +x축(회전축)

def fix_dirs(m, dirs):
    """면마다 기대 방향(dirs)과 법선이 반대면 뒤집어 바깥을 향하게(단면 색이 바르게 나옴)."""
    V, F = m.V, m.F.copy()
    N = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    bad = (N * dirs).sum(1) < 0
    F[bad] = F[bad][:, ::-1]; m.F = F; return m
def fixw(m):
    V, F = m.V, m.F; cen = (V[F[:, 0]] + V[F[:, 1]] + V[F[:, 2]]) / 3
    return fix_dirs(m, cen - V.mean(0))

# ---------------- 날개(NREL 5MW 표: 반지름, 폭, 비틀림, 두께비, 날개꼴 섞임) ----------------
SEC = [(1.5, 3.542, 13.308, 1.0, 0.0), (2.8667, 3.542, 13.308, 1.0, 0.0), (5.6, 3.854, 13.308, 0.8, 0.25), (8.3333, 4.167, 13.308, 0.55, 0.7),
       (11.75, 4.557, 13.308, 0.405, 1.0), (15.85, 4.652, 11.48, 0.35, 1.0), (19.95, 4.458, 10.162, 0.35, 1.0), (24.05, 4.249, 9.011, 0.30, 1.0),
       (28.15, 4.007, 7.795, 0.25, 1.0), (32.25, 3.748, 6.544, 0.25, 1.0), (36.35, 3.502, 5.361, 0.21, 1.0), (40.45, 3.256, 4.188, 0.21, 1.0),
       (44.55, 3.010, 3.125, 0.18, 1.0), (48.65, 2.764, 2.319, 0.18, 1.0), (52.75, 2.518, 1.526, 0.18, 1.0), (56.1667, 2.313, 0.863, 0.18, 1.0),
       (58.9, 2.086, 0.370, 0.18, 1.0), (61.6333, 1.419, 0.106, 0.18, 1.0), (63.0, 0.55, 0.0, 0.18, 1.0)]
NPF = 16
def section_xz(c, tw_deg, tc, w, pitch_deg=0.0):
    """한 단면의 (x, z) 점들(날개가 +y로 뻗을 때). 앞전은 -z(도는 쪽), 볼록한 면은 -x(바람 아래쪽)."""
    u = np.arange(NPF) / NPF; ang = 2 * math.pi * u
    cc = 0.5 * (1 + np.cos(ang)); side = np.where(u < 0.5, 1.0, -1.0)
    yt = 5 * tc * (0.2969 * np.sqrt(cc) - 0.126 * cc - 0.3516 * cc ** 2 + 0.2843 * cc ** 3 - 0.1036 * cc ** 4)
    n = 0.03 * 4 * cc * (1 - cc) + side * yt
    ax_, an_ = (cc - 0.3) * c, n * c
    cx_, cn_ = 0.5 * c * np.cos(ang), 0.5 * c * np.sin(ang)
    a_ = w * ax_ + (1 - w) * cx_; n_ = w * an_ + (1 - w) * cn_
    b = math.radians(tw_deg + pitch_deg)
    ec = (-math.sin(b), math.cos(b)); en = (-math.cos(b), -math.sin(b))
    return a_ * ec[0] + n_ * en[0], a_ * ec[1] + n_ * en[1]
_BL = {}
def blade(pitch_deg=0.0, mat='shell', oid=30, clip=None, cap=None, outline=True):
    key = round(pitch_deg, 1)
    if key not in _BL:
        V = []; ns = len(SEC)
        for (r, c, tw, tc, w) in SEC:
            x, z = section_xz(c, tw, tc, w, key)
            V += [(x[i], r, z[i]) for i in range(NPF)]
        V += [(0, SEC[0][0], 0), (0, SEC[-1][0], 0)]
        F = []; D = []
        V = np.array(V, float)
        for i in range(ns - 1):
            cen = (V[i * NPF:(i + 1) * NPF].mean(0) + V[(i + 1) * NPF:(i + 2) * NPF].mean(0)) / 2
            for j in range(NPF):
                j2 = (j + 1) % NPF
                a, b, c_, d = i * NPF + j, i * NPF + j2, (i + 1) * NPF + j2, (i + 1) * NPF + j
                for tri in ((a, b, c_), (a, c_, d)):
                    F.append(tri); D.append(V[list(tri)].mean(0) - cen)
        for j in range(NPF):
            j2 = (j + 1) % NPF
            F.append((ns * NPF, j, j2)); D.append((0, -1, 0))
            F.append((ns * NPF + 1, (ns - 1) * NPF + j, (ns - 1) * NPF + j2)); D.append((0, 1, 0))
        m = Mesh(V, F, mat)
        _BL[key] = fix_dirs(m, np.array(D, float))
    m = _BL[key]
    return Mesh(m.V, m.F, mat, clip=clip, cap=cap, oid=oid, outline=outline)

def hub_mesh(oid=40):
    prof = [(1.55, -1.3), (1.75, -0.2), (1.7, 0.8), (1.25, 1.8), (0.6, 2.4), (0.0, 2.6)]
    return lathe(prof, 14, 'shell', oid=oid).xf(AX())

NAC_POLY = [(-10.5, -2.1), (2.6, -2.1), (3.3, -1.4), (3.3, 2.0), (2.6, 2.7), (-9.8, 2.7), (-10.5, 2.0)]   # (x, y) 허브 축 기준
def nacelle(clip=None, oid=50):
    """나셀(상자, 크기는 가정 13.8 x 4.8 x 5m). 허브 중심(0,0,0) 기준, 뒤(-x)로 뻗음. 원점은 허브 중심에서 -OVERHANG."""
    m = extrude(NAC_POLY, 5.0, 'shell', oid=oid, clip=clip, cap='bay')
    return m.xf(T(-OVERHANG, 0, 0))
def nacelle_inside(th, clip=None):
    """나셀 속(크기 가정): 주축 → 기어박스 → 빠른 축 → 발전기 → 제어반."""
    ms = []; X = -OVERHANG
    mark = lambda P, th=th: np.where(np.cos(np.arctan2(P[:, 2], P[:, 1]) * 2 - th * 2) > 0.5, -2, 0)
    ms.append(cyl(0.5, 3.6, 10, 'steel', y0=X + 1.5, clip=clip, cap='white', oid=60, pattern=None).xf(AX()))
    ms.append(cyl(1.55, 3.0, 14, 'teal', y0=X - 1.5, clip=clip, cap='teal', oid=61).xf(AX()))
    ms.append(cyl(0.22, 1.4, 8, 'steel', y0=X - 2.9, clip=clip, cap='white', oid=62).xf(chain(T(0, 0.6, 0), AX())))
    ms.append(cyl(1.15, 3.2, 14, 'blue', y0=X - 6.1, clip=clip, cap='copper', oid=63).xf(chain(T(0, 0.3, 0), AX())))
    ms.append(box(2.4, 3.0, 2.6, 'dark', clip=clip, cap='dark', oid=64).xf(T(X - 8.1, -0.4, -0.9)))
    return ms
def tower(oid=70):
    band = lambda P: np.where((np.abs(P[:, 1] % 2.19 - 1.1) < 0.02), -1, 0)
    return lathe([(TOWER_D0 / 2, 0.0), (TOWER_D1 / 2, TOWER_H)], 14, 'shell', oid=oid)

def rotor_parts(az, pitch=0.0, clip0=None, outline=True):
    """허브 중심이 원점. 날개 3장(az: 첫 날개 각, 위쪽 +y에서 Rx로)."""
    ms = [hub_mesh()]
    for k in range(3):
        ms.append(blade(pitch, oid=30 + k, outline=outline, clip=clip0 if k == 0 else None, cap='cutw' if (clip0 is not None and k == 0) else None).xf(Rx(az + 2 * math.pi * k / 3)))
    return ms

# ---------------- 톱니바퀴 ----------------
def ring_prism(Ro, Ri, A, x0, x1, mat, **kw):
    n = len(A)
    def pts(R, x): return np.stack([np.full(n, x), R * np.sin(A), R * np.cos(A)], 1)
    V = np.vstack([pts(Ro, x0), pts(Ro, x1), pts(Ri, x0), pts(Ri, x1)])
    F = []; D = []
    rad = np.stack([np.zeros(n), np.sin(A), np.cos(A)], 1)
    for i in range(n):
        j = (i + 1) % n; rm = rad[i] + rad[j]
        F += [(i, j, n + j), (i, n + j, n + i)]; D += [rm, rm]
        F += [(2 * n + i, 3 * n + j, 2 * n + j), (2 * n + i, 3 * n + i, 3 * n + j)]; D += [-rm, -rm]
        F += [(i, 2 * n + j, j), (i, 2 * n + i, 2 * n + j)]; D += [(x0 - x1, 0, 0)] * 2
        F += [(n + i, n + j, 3 * n + j), (n + i, 3 * n + j, 3 * n + i)]; D += [(x1 - x0, 0, 0)] * 2
    return fix_dirs(Mesh(V, F, mat, **kw), np.array(D, float))
_GA = {}
def gear(Z, mod, w, bore, mat, internal=False, r_out=None, **kw):
    """평톱니(사다리꼴로 단순화). 피치 반지름 Z*mod/2. 이 가운데가 각 0(+z에서 +y 쪽으로 잼)."""
    key = (Z, mod, w, bore, mat, internal, r_out)
    if key not in _GA:
        r = Z * mod / 2
        A = (2 * math.pi / Z) * (np.repeat(np.arange(Z), 4) + np.tile([-0.30, -0.17, 0.17, 0.30], Z))
        if not internal:
            Ro = np.tile([r - 1.25 * mod, r + mod, r + mod, r - 1.25 * mod], Z); Ri = np.full(4 * Z, bore)
        else:
            Ri = np.tile([r + 1.25 * mod, r - mod, r - mod, r + 1.25 * mod], Z); Ro = np.full(4 * Z, r_out)
        _GA[key] = ring_prism(Ro, Ri, A, -w / 2, w / 2, mat)
    m = _GA[key]
    return Mesh(m.V, m.F, mat, **kw)
def gM(x, d, phi, th):
    """축 위치(거리 d, 방향 phi)·회전 th."""
    return chain(T(x, d * math.sin(phi), d * math.cos(phi)), Rx(-th))
def pockets(y0, z0, th, n, r0, r1, K, duty=0.55):
    """무게 줄이는 창(어둡게 칠함) → 회전이 보임."""
    def f(P):
        y = P[:, 1] / K - y0; z = P[:, 2] / K - z0; r = np.hypot(y, z); a = np.arctan2(y, z) - th
        return np.where((r > r0) & (r < r1) & ((a * n / (2 * math.pi)) % 1 < duty), -2, 0)
    return f

M_PLA, M_AB, M_CD = 0.020, 0.018, 0.014                 # 모듈(가정) m
RS, RP, RR = Z_SUN * M_PLA / 2, Z_PLA * M_PLA / 2, Z_RING * M_PLA / 2     # 0.24, 0.48, 1.2
RA, RB = Z_A * M_AB / 2, Z_B * M_AB / 2                 # 0.873, 0.216
RC, RD_ = Z_C * M_CD / 2, Z_D * M_CD / 2                # 0.616, 0.154
PHI_AB = math.radians(35); D_AB = RA + RB               # 중간축 방향·거리
PHI_CD = math.radians(-50); D_CD = RC + RD_             # 빠른 축 방향(중간축 기준)·거리
IMS = np.array([D_AB * math.sin(PHI_AB), D_AB * math.cos(PHI_AB)])           # (y, z)
HSS = IMS + np.array([D_CD * math.sin(PHI_CD), D_CD * math.cos(PHI_CD)])
X_AB, X_CD, X_PL = -0.75, -0.30, 0.45
def gear_angles(phic):
    """캐리어 각 phic(=날개 각)에서 각 톱니바퀴 회전각(이가 정확히 맞물리게)."""
    ths = phic * (1 + Z_RING / Z_SUN) + math.pi * (Z_PLA - 2) / Z_SUN
    thp = [(phic + 2 * math.pi * k / 3) * (1 - Z_RING / Z_PLA) + math.pi / Z_PLA for k in range(3)]
    thA = ths
    thB = PHI_AB + math.pi - (Z_A / Z_B) * (thA - PHI_AB) - math.pi / Z_B
    thC = thB
    thD = PHI_CD + math.pi - (Z_C / Z_D) * (thC - PHI_CD) - math.pi / Z_D
    return ths, thp, thA, thB, thC, thD
CLIP_A = ((0.0, math.sin(math.radians(215)), math.cos(math.radians(215))), -0.02)   # 큰 톱니 A의 왼쪽 아래 반을 잘라 뒤 행성 기어가 보이게
def gearbox(phic, K):
    ths, thp, thA, thB, thC, thD = gear_angles(phic)
    ms = []
    S_ = Sc(K)
    ms.append(gear(Z_RING, M_PLA, 0.5, None, 'ringg', internal=True, r_out=RR + 0.16, oid=200).xf(chain(S_, T(X_PL, 0, 0))))
    ms.append(cyl(0.98, 0.12, 30, 'dark', oid=201, pattern=pockets(0, 0, phic, 3, 0.3, 0.9, K, 0.5)).xf(chain(S_, T(X_PL + 0.36, 0, 0), Rx(-phic), AX())))
    for k in range(3):
        ph = phic + 2 * math.pi * k / 3; d = RS + RP
        y0, z0 = d * math.sin(ph), d * math.cos(ph)
        ms.append(gear(Z_PLA, M_PLA, 0.44, 0.13, 'planet', oid=202 + k, pattern=pockets(y0, z0, thp[k], 5, 0.2, 0.36, K)).xf(chain(S_, gM(X_PL, d, ph, thp[k]))))
        ms.append(cyl(0.13, 0.6, 10, 'steel', oid=205).xf(chain(S_, T(X_PL, y0, z0), AX())))
    ms.append(gear(Z_SUN, M_PLA, 0.46, 0.1, 'sun', oid=206).xf(chain(S_, gM(X_PL, 0, 0, ths))))
    ms.append(cyl(0.1, 1.5, 10, 'steel', y0=-1.0, oid=207).xf(chain(S_, AX())))
    A = gear(Z_A, M_AB, 0.2, 0.1, 'gearA', oid=210, clip=(CLIP_A[0], CLIP_A[1] * K), cap='cut', pattern=pockets(0, 0, thA, 6, 0.3, 0.72, K))
    ms.append(A.xf(chain(S_, gM(X_AB, 0, 0, thA))))
    ms.append(gear(Z_B, M_AB, 0.22, 0.07, 'gearB', oid=211).xf(chain(S_, gM(X_AB, D_AB, PHI_AB, thB))))
    ms.append(cyl(0.085, 1.0, 10, 'steel', y0=X_AB - 0.25, oid=212, pattern=pockets(IMS[0], IMS[1], thB, 1, 0.0, 0.2, K, 0.5)).xf(chain(S_, T(0, IMS[0], IMS[1]), AX())))
    ms.append(gear(Z_C, M_CD, 0.18, 0.08, 'gearC', oid=213, pattern=pockets(IMS[0], IMS[1], thC, 5, 0.26, 0.5, K)).xf(chain(S_, gM(X_CD, D_AB, PHI_AB, thC))))
    ms.append(gear(Z_D, M_CD, 0.2, 0.05, 'gearD', oid=214).xf(chain(S_, T(X_CD, HSS[0], HSS[1]), Rx(-thD))))
    ms.append(cyl(0.06, 1.1, 10, 'steel', y0=X_CD - 0.95, oid=215, pattern=pockets(HSS[0], HSS[1], thD, 1, 0.0, 0.2, K, 0.5)).xf(chain(S_, T(0, HSS[0], HSS[1]), AX())))
    return ms
def gear_case(K):
    """기어박스 통(뒤 뚜껑은 뗀 모습): 뒤 벽 + 테두리."""
    rim = lambda P: np.where((np.arctan2(P[:, 1], P[:, 2]) * 12 / math.pi) % 1 < 0.2, -1, 0)
    ms = [tube(1.95, 1.84, 1.5, 40, 'alu', y0=-0.55, oid=220, pattern=rim).xf(chain(Sc(K), AX())),
          cyl(1.9, 0.1, 40, 'bay', y0=0.95, oid=221, outline=False).xf(chain(Sc(K), AX()))]
    return ms
MATS['bay'] = ramp('0c1020', '121a30', '1a2442', '222e54', '2e3c6a', '3a4a80')

# ---------------- 발전기(크기 가정: 고정자 바깥 1.9m, 회전자 1.29m, 길이 1.2m) ----------------
G_RO, G_YI, G_RI, G_RR, G_RC, G_L, G_SH = 0.95, 0.80, 0.66, 0.645, 0.50, 1.2, 0.11
PH_OF_SLOT = ['ph_u', 'ph_w', 'ph_v'] * 12
def gen_stator(K, clip=None):
    ms = []; S_ = Sc(K)
    lam = lambda P: np.where((np.abs(P[:, 0] / K) * 16) % 1 < 0.2, -1, 0)
    ms.append(tube(G_RO, G_YI, G_L, 36, 'lam', clip=clip, cap='steel', oid=120, pattern=lam).xf(chain(S_, AX())))
    for j in range(36):
        a = 2 * math.pi * j / 36        # 이(쇠) : Rx(a)로 +y에서 돌림
        ms.append(box(G_L, G_YI - G_RI + 0.02, 0.055, 'lam', clip=clip, cap='steel', oid=121).xf(chain(S_, Rx(a), T(0, (G_YI + G_RI) / 2, 0))))
        mat = PH_OF_SLOT[j]
        ms.append(box(G_L + 0.02, G_YI - G_RI - 0.03, 0.06, mat, clip=clip, cap=mat, oid=122 + j % 3).xf(chain(S_, Rx(a + math.radians(5)), T(0, (G_YI + G_RI) / 2 + 0.01, 0))))
    prof = [(G_RI + 0.02, -G_L / 2), (G_RI + 0.03, -G_L / 2 - 0.16), (G_YI - 0.02, -G_L / 2 - 0.22), (G_YI + 0.04, -G_L / 2 - 0.12), (G_YI + 0.04, -G_L / 2)]
    ms.append(lathe(prof, 30, 'copper', close=False, clip=clip, cap='copper', oid=126).xf(chain(S_, AX())))
    return ms
def gen_rotor(th, K, clip=None):
    """회전자: 쇠 심 + 극 6개(N 빨강·S 파랑, 44°씩) + 사이 구리 코일. th: 첫 N극 가운데 각(+z에서 +y 쪽)."""
    ms = []; S_ = Sc(K); R = Rx(-th)
    ms.append(fixw(cyl(G_RC, G_L, 18, 'iron', clip=clip, cap='alu2', oid=100)).xf(chain(S_, R, AX())))
    for k in range(GEN_POLES):
        a = 2 * math.pi * k / GEN_POLES; mat = 'poleN' if k % 2 == 0 else 'poleS'
        w = math.radians(22)
        # lathe 각 b는 (x=cos b, z=-sin b) → AX 뒤 (y=-cos b... ) 대신 직접 만든다
        n = 5; As = np.linspace(a - w, a + w, n)
        A_ = np.concatenate([As, As[::-1]]); Rr = np.concatenate([np.full(n, G_RR), np.full(n, G_RC + 0.006)])
        V = np.vstack([np.stack([np.full(2 * n, x), Rr * np.sin(A_), Rr * np.cos(A_)], 1) for x in (-G_L / 2, G_L / 2)])
        F = []; N2 = 2 * n
        for i in range(N2):
            j = (i + 1) % N2; F += [(i, j, N2 + j), (i, N2 + j, N2 + i)]
        for i in range(1, N2 - 1): F += [(0, i, i + 1), (N2, N2 + i, N2 + i + 1)]
        ms.append(fixw(Mesh(V, F, mat, clip=clip, cap=mat, oid=101 + k % 2)).xf(chain(S_, R)))
        ac = a + math.pi / GEN_POLES
        ms.append(box(G_L + 0.1, 0.11, 0.12, 'copper', clip=clip, cap='copper', oid=103).xf(chain(S_, R, Rx(-(ac - math.pi / 2)), T(0, G_RC + 0.06, 0))))
    ms.append(fixw(cyl(G_SH, 2.6, 10, 'steel', y0=-1.2, clip=clip, cap='white', oid=104)).xf(chain(S_, R, AX())))
    return ms
def gen_housing(K, clip=None):
    ms = []; S_ = Sc(K)
    rib = lambda P: np.where((np.arctan2(P[:, 1], P[:, 2]) * 18 / math.pi) % 1 < 0.35, -1, 0)
    ms.append(tube(1.06, G_RO, 1.9, 36, 'alu', clip=clip, cap='cut', oid=130, pattern=rib).xf(chain(S_, AX())))
    ms.append(tube(1.06, 0.2, 0.1, 30, 'alu2', y0=-0.95, clip=clip, cap='cut', oid=131).xf(chain(S_, AX())))
    ms.append(box(1.5, 0.22, 2.3, 'dark', clip=clip, cap='dark', oid=132).xf(chain(S_, T(0, -1.17, 0))))
    ms.append(box(0.7, 0.3, 0.6, 'alu2', clip=clip, cap='cut', oid=133).xf(chain(S_, T(-0.35, 1.2, 0))))
    return ms

# ---------------- 카메라 ----------------
def oshot(target, yaw, elev, half, sy=285):
    y, e = math.radians(yaw), math.radians(elev)
    d = np.array([math.sin(y) * math.cos(e), math.sin(e), math.cos(y) * math.cos(e)])
    tg = np.asarray(target, float)
    fov = 2 * math.degrees(math.atan(half / 60.0))
    f = -d; r = np.cross(f, (0.0, 1.0, 0.0)); r /= np.linalg.norm(r); up = np.cross(r, f)
    ppu = round(240 / half * 2) / 2
    tg = tg + up * ((sy - 240) / ppu)
    return (tg + d * 60.0, tg, fov)
def mkcam(target, yaw, elev, half, sy=285):
    e, t, f = oshot(target, yaw, elev, half, sy); return Cam(e, t, fov=f)
def seg_p(cx): return min(1.0, max(0.0, cx.u / cx.seg_len))
def loc(cx): return cx.mt - ACC[cx.si]          # 이 구간에서 지난 사이클 수(박자 강세 반영)
def sstep(a, b, x): return ease((x - a) / (b - a))

# ---------------- 2D 도구 ----------------
import re as _re
_MD = ImageDraw.Draw(Image.new('L', (1, 1)))
def _runs(s, bold):
    """굵은 11px 글꼴은 숫자 5가 6처럼 보여서, 숫자는 보통 글꼴을 한 칸 겹쳐 굵게."""
    if not bold: return [(s, dp3_core.pfont(11, False), 0)]
    return [(r, dp3_core.pfont(11, False) if r[0].isdigit() else dp3_core.pfont(11, True), 1 if r[0].isdigit() else 0) for r in _re.findall(r'\d+|\D+', s)]
def run_w(s, bold=True): return sum(_MD.textlength(r, font=f) + fb for (r, f, fb) in _runs(s, bold))
def run_draw(d, x, y, s, fill, bold=True):
    for (r, f, fb) in _runs(s, bold):
        for k in range(fb + 1): d.text((x + k, y), r, font=f, fill=fill)
        x += d.textlength(r, font=f) + fb
_TM = {}
def tmask(s, size=11, bold=True):
    key = (s, size, bold)
    if key not in _TM:
        w = int(run_w(s, bold)) + 4
        im = Image.new('L', (w, size + 8), 0); d = ImageDraw.Draw(im); d.fontmode = '1'; run_draw(d, 1, 1, s, 255, bold)
        a = np.asarray(im) > 110; ys, xs = np.nonzero(a)
        _TM[key] = a[:, :xs.max() + 2] if len(xs) else a
    return _TM[key]
def tw_(s, bold=True): return tmask(s, 11, bold).shape[1]
def ntext(img, s, x, y, col, size=11, bold=True, center=False, shadow=True, right=False):
    m = tmask(s, size, bold); h, w = m.shape
    x = int(round(x - w / 2)) if center else int(round(x - w)) if right else int(round(x)); y = int(round(y))
    H, W = img.shape[:2]
    for (dx, dy, cc) in (((1, 1, (5, 6, 12)),) if shadow else ()) + ((0, 0, col),):
        ys, xs = np.nonzero(m); Y = ys + y + dy; X = xs + x + dx
        ok = (Y >= 0) & (Y < H) & (X >= 0) & (X < W); img[Y[ok], X[ok]] = cc
    return w
def rect(img, x0, y0, x1, y1, col):
    H, W = img.shape[:2]; x0, y0, x1, y1 = int(max(0, x0)), int(max(0, y0)), int(min(W, x1)), int(min(H, y1))
    if x1 > x0 and y1 > y0: img[y0:y1, x0:x1] = col
def star(img, x, y, r, col=YL):
    for a in np.linspace(0, 2 * math.pi, 8, endpoint=False):
        q = r if int(round(a / (math.pi / 4))) % 2 == 0 else r * 0.6
        line2(img, x + 2 * math.cos(a), y + 2 * math.sin(a), x + q * math.cos(a), y + q * math.sin(a), col)
    rect(img, x - 1, y - 1, x + 2, y + 2, WH)
def chipbox(img, s, x, y, bg, fg, center=False, bold=True):
    w = tw_(s, bold) + 6
    x0 = int(x - w / 2) if center else int(x)
    x0 = max(2, min(268 - w, x0))
    rect(img, x0 - 1, y - 1, x0 + w + 1, y + 15, INK); rect(img, x0, y, x0 + w, y + 14, bg)
    ntext(img, s, x0 + 3, y + 1, fg, bold=bold, shadow=False)
    return x0, w
def callout(img, text, px, py, bx, by, col=WH):
    """흰 상자 + 가는 지시선(장마다 최대 2개)."""
    w = tw_(text)
    x0 = int(min(266 - w - 6, max(4, bx))); y0 = int(by)
    cxp = x0 + (w + 6) / 2
    line2(img, px, py, cxp if abs(px - cxp) > (w + 6) / 2 else px, y0 + (14 if py > y0 + 7 else 0), WH)
    rect(img, px - 1, py - 1, px + 2, py + 2, YL)
    rect(img, x0 - 1, y0 - 1, x0 + w + 7, y0 + 15, INK)
    rect(img, x0, y0, x0 + w + 6, y0 + 14, col)
    ntext(img, text, x0 + 3, y0 + 1, (24, 20, 37), shadow=False)
def panel(img, x0, y0, x1, y1):
    rect(img, x0 - 1, y0 - 1, x1 + 1, y1 + 1, hx('8b9bb4')); rect(img, x0, y0, x1, y1, (14, 16, 30))
def beat_k(cx, dur=0.16): return max(0.0, 1 - cx.beat_since / dur)
def thick_arrow(img, x0, y0, x1, y1, col, head=6):
    for o in (-1, 0, 1):
        if abs(y1 - y0) > abs(x1 - x0): line2(img, x0 + o, y0, x1 + o, y1, col)
        else: line2(img, x0, y0 + o, x1, y1 + o, col)
    a = math.atan2(y1 - y0, x1 - x0)
    for s in (-1, 1):
        for o in (0, 1):
            line2(img, x1, y1 + o, x1 - head * math.cos(a + s * 0.55), y1 + o - head * math.sin(a + s * 0.55), col)

def _nrm(v): v = np.array(v, float); return v / np.linalg.norm(v)
L_FRONT = _nrm((0.5, 0.7, 0.5)); L_Q = _nrm((0.3, 0.75, 0.6)); L_Z = _nrm((-0.4, 0.6, 0.7))
def render3(ms, cam, bg=None, light=None):
    return render(ms, cam, MATS, bg=BG if bg is None else bg, light=LIGHT if light is None else light)
_static = {}
def S(key, fn):
    if key not in _static: _static[key] = fn()
    return _static[key]

# ---------------- 밤하늘·바다 배경(시간에 대해 REAL_PERIOD 주기 → 끝이 처음과 이어짐) ----------------
_SKY = {}
def sky(t, horizon=352, gust=1.0):
    if 'base' not in _SKY:
        a = np.zeros((480, 270, 3)); yy = np.arange(480)
        bands = [(0, '070a16'), (200, '0a0d1e'), (270, '0e1326'), (320, '121830')]
        for (y0, h) in bands: a[y0:] = hx(h)
        _SKY['base'] = a
        rng = np.random.default_rng(55)
        _SKY['stars'] = [(int(rng.integers(4, 266)), int(rng.integers(156, 300)), float(rng.random())) for _ in range(46)]
    a = _SKY['base'].copy()
    ph = (t / REAL_PERIOD) % 1.0
    for (x, y, r) in _SKY['stars']:
        k = 0.5 + 0.5 * math.sin(2 * math.pi * (ph * (1 + int(r * 3)) + r))
        a[y, x] = hx('c0cbdc') * k + a[y, x] * (1 - k)
        if r > 0.8 and k > 0.6: a[y, x + 1] = a[y + 1, x] = hx('5a6988')
    # 바람 줄기(왼쪽으로 흘러감): 층마다 가로 주기가 P라서 P/REAL_PERIOD 속도로 움직이면 한 주기 뒤 같은 그림
    for li, (P, yb, n, ln, col) in enumerate(((54, 170, 9, 14, '3a4466'), (90, 190, 8, 22, '5a6988'), (135, 205, 6, 30, '8b9bb4'))):
        off = ph * P
        for j in range(n):
            y = yb + int(hash01(j, li + 3) * 150); x0 = hash01(j, li + 11) * P
            for rep in range(-1, 270 // P + 2):
                x = int(x0 + rep * P - off)
                L = int(ln * gust)
                xa, xb = max(0, x), min(270, x + L)
                if xb > xa and y < horizon - 2: a[y, xa:xb] = hx(col)
    # 바다
    a[horizon:] = hx('0a0d1e'); a[horizon:horizon + 1] = hx('262b44')
    for j in range(40):
        y = horizon + 3 + int(hash01(j, 7) * (470 - horizon)); P = 45
        x = int((hash01(j, 9) * 270 - ph * P * (1 + j % 2)) % 270)
        a[min(479, y), max(0, x - 3):x + 3] = hx('24346a') if j % 3 else hx('3a4466')
    return a

# ---------------- 바깥 장면(실제 속도) ----------------
KX = 0.1          # 바깥 장면: 1단위 = 10m
def site():
    """언덕 + 집·나무(크기 가늠용: 집 높이 약 8m)."""
    ms = [cyl(76, 3.0, 40, 'grass', y0=-3.0, oid=300, pattern=lambda P: np.where(hash01(np.floor(P[:, 0] * 4) * 31 + np.floor(P[:, 2] * 4)) > 0.82, 1, 0)).xf(Sc(KX))]
    for i, (x, z, s) in enumerate(((-48, 34, 1.0), (-62, -6, 0.9), (26, 56, 1.1), (56, -16, 1.0))):
        ms.append(box(10 * s, 6 * s, 8 * s, 'house', oid=310 + i).xf(chain(Sc(KX), T(x, 3 * s, z))))
        ms.append(extrude([(-5.6 * s, 0), (5.6 * s, 0), (0, 3.4 * s)], 8.6 * s, 'roof', oid=320 + i).xf(chain(Sc(KX), T(x, 6 * s, z))))
        ms.append(box(1.6, 2.0, 0.3, 'fire', emit=True, oid=330 + i, outline=False).xf(chain(Sc(KX), T(x + 2.2, 3.0 * s, z + 4 * s + 0.1))))
    for i, (x, z, h) in enumerate(((-30, 50, 9), (-56, 22, 11), (-70, -24, 8), (44, 40, 10), (66, 6, 9), (10, 68, 8), (-16, 64, 7))):
        ms.append(lathe([(2.6, 1.5), (0.0, h)], 6, 'green', oid=340 + i).xf(chain(Sc(KX), T(x, 0, z))))
        ms.append(cyl(0.5, 1.5, 5, 'iron', y0=0, oid=350 + i).xf(chain(Sc(KX), T(x, 0, z))))
    ms.append(box(3.2, 2.6, 2.4, 'alu2', oid=360).xf(chain(Sc(KX), T(7, 1.3, 5))))      # 기둥 옆 변압기
    return ms
CLIP_NAC = ((0, 0, 1), 0.7)
def turbine(az, K, pitch=0.0, cut=True, outline=True):
    """탑 + 나셀(가까운 옆면 뗌) + 속 + 날개. 땅 기준, 탑 축이 원점."""
    clip = ((0, 0, 1), CLIP_NAC[1] * K) if cut else None
    Hm = chain(Sc(K), T(OVERHANG, HUB_H, 0))
    ms = [tower().xf(Sc(K)), nacelle(clip).xf(Hm)]
    ms += [m.xf(Hm) for m in nacelle_inside(az * 0, clip)]
    ms += [m.xf(Hm) for m in rotor_parts(az, pitch, outline=outline)]
    return ms
def az_of(cx): return -(2 * math.pi / 3) * loc(cx)       # 바람 불어오는 쪽에서 볼 때 시계 방향

def wind_streaks(img, t, n=10, gust=1.0, y0=176, y1=352, col=(192, 203, 220)):
    ph = (t / REAL_PERIOD) % 1.0
    for j in range(n):
        P = 270
        y = y0 + int(hash01(j, 21) * (y1 - y0)); sp = 1 + (j % 3)
        x = int((hash01(j, 23) * P - ph * P * sp) % P); L = int((10 + 14 * hash01(j, 25)) * gust)
        xa, xb = max(0, x), min(270, x + L)
        if xb > xa: img[y, xa:xb] = col
        if xb > xa + 4: img[y + 1, xa + 2:xb - 2] = (139, 155, 180)

def faint_cta(img, a=0.3):
    s = '구독 + 댓글'; w = tw_(s) + 12; x = 12; y = 330
    sub = img[y - 1:y + 15, x:x + w].copy()
    sub[1:15] = OR; ntext(sub, s, 6, 2, WH, shadow=False)
    img[y - 1:y + 15, x:x + w] = img[y - 1:y + 15, x:x + w] * (1 - a) + sub * a

def draw_real(cx):
    sid = cx.seg['id']; t = cx.t; az = az_of(cx)
    ph = 2 * math.pi * t / REAL_PERIOD
    cam = mkcam((0.25, 7.65 + 0.05 * math.sin(ph), 0.05 * math.cos(ph)), 90, 14.4775, 14.1, sy=284)
    ms = list(S('site', site)) + turbine(az, KX, outline=False)
    fr = render3(ms, cam, bg=sky(t), light=L_FRONT); img = fr.col
    wind_streaks(img, t)
    hub = np.array([OVERHANG, HUB_H, 0.0]) * KX
    # 날개 끝 자취(지나온 길이 살짝 남음) + 끝 표시
    tips = []
    for k in range(3):
        a = az + 2 * math.pi * k / 3
        for j in range(1, 22):
            aa = a + 0.016 * j          # 지나온 쪽
            Pk = hub + np.array([0, math.cos(aa), math.sin(aa)]) * (ROTOR_D / 2) * KX
            points(fr, [Pk], hx('feae34') if j < 9 else hx('f77622'), 1, depth=False)
        tips.append(cam.proj(np.array([hub + np.array([0, math.cos(a), math.sin(a)]) * (ROTOR_D / 2) * KX]))[0][0])
    # 나셀 속 확대(오른쪽 아래 동그라미): 기어박스·발전기가 보이는 절개
    nac = hub + np.array([-0.72, 0.03, 0.0])
    cam2 = mkcam(nac, 0, 14.4775, 5.0, sy=240)
    fr2 = render3(turbine(az, KX), cam2, bg=np.full((480, 270, 3), hx('10152c')), light=L_Z)
    in2 = fr2.col
    s2, _ = cam2.proj(np.array([hub + np.array([-0.33, 0.0, 0.07]), hub + np.array([-0.93, 0.03, 0.07]), hub + np.array([-0.75, 0.06, 0.07])]))
    # 속에서 도는 표시: 느린 주축(날개와 같이 돎)·빠른 축과 발전기(97배라 실제 속도에선 줄무늬가 흐른다)
    yy = s2[0][1] + 2.5 * math.sin(az * 3)
    line2(in2, s2[0][0] - 5, yy, s2[0][0] + 5, yy, hx('3a4466'))
    for q in range(3):
        y2 = s2[1][1] - 6 + ((t * 70 + q * 4) % 12)
        line2(in2, s2[1][0] - 6, y2, s2[1][0] + 6, y2, hx('ffd09a'))
    y3 = s2[2][1] - 1 + ((t * 70) % 3)
    line2(in2, s2[2][0] - 2, y3, s2[2][0] + 2, y3, WH)
    sn, _ = cam.proj(np.array([hub + np.array([-0.3, 0, 0])]))
    magnifier(img, in2, 228, 360, 36, src_xy=(sn[0][0], sn[0][1]))
    ntext(img, '속', 196, 330, YL)
    faint_cta(img, 0.3 if sid == 'real' else 0.0)
    k = beat_k(cx)
    if k > 0:
        for p in tips: star(img, p[0], p[1], 4 + 8 * (1 - k), YL)
        star(img, 228, 360, 5 + 10 * (1 - k), hx('feae34'))
    b = cx.u / cx.beat
    if sid == 'real' or (sid == 'end' and 3 <= b < 4):
        p = tips[int(np.argmin([q[1] for q in tips]))]; hc = cam.proj(np.array([hub]))[0][0]
        q = hc + (p - hc) * 0.78
        chipbox(img, f'끝 시속 {TIP_KMH:.0f}km', q[0], q[1] - 7, OR, WH, center=True)
        line2(img, q[0], q[1], p[0], p[1], OR)
    if sid == 'end' and b < 3:
        tb, _ = cam.proj(np.array([[0, 4.0, 0], hub]))
        callout(img, f'허브 높이 {HUB_H:.0f}m', tb[0][0], tb[0][1], 14, 300)
        callout(img, f'날개 {BLADE_L}m x 3', tb[1][0], tb[1][1], 14, 196)
    if sid == 'end' and b >= 4:
        chipbox(img, '댓글에 "다음" → 고정 댓글에 출처', 135, 272, OR, WH, center=True)
    return img

# ---------------- ① 발전기 ----------------
KG = 5.0
CLIPG = ((1, 0, 0), 0.0)
def draw_gen(cx):
    rev = loc(cx) * GEAR / 3            # 이 장에서 발전기가 돈 바퀴 수(1박에 1/4바퀴)
    th = math.pi / 2 - 2 * math.pi * rev      # 첫 N극 각(짝수 박에 극이 꼭대기 코일 밑)
    p = ease(seg_p(cx))
    cam = mkcam((0, lerp(2.4, 0.0, p), 0), 45, 14.4775, lerp(10.5, 17.0, p), sy=lerp(290, 268, p))
    ms = list(S('genst', lambda: gen_stator(KG, CLIPG) + gen_housing(KG, CLIPG))) + gen_rotor(th, KG, CLIPG)
    fr = render3(ms, cam); img = fr.col
    P = lambda y, z, x=0.02: np.array([x, y, z]) * KG
    # N/S 글자
    for k in range(GEN_POLES):
        a = th + 2 * math.pi * k / GEN_POLES
        s2, _ = cam.proj(np.array([P(0.575 * math.sin(a), 0.575 * math.cos(a))]))
        ntext(img, 'N' if k % 2 == 0 else 'S', s2[0][0], s2[0][1] - 6, WH, center=True)
    # 꼭대기 코일(U상): 자석이 지나가는 빠르기 = 전압. 전자 점이 축 방향으로 밀림
    v = [math.sin(2 * math.pi * WAVES_PER_REV * rev - 2 * math.pi / 3 * k3) for k3 in range(3)]
    top, _ = cam.proj(np.array([P(0.735, 0.064), P(0.9, 0.064), P(0.61, 0.0)]))
    x0, y0 = top[0]
    col = hx('e43b44') if v[0] > 0 else hx('0099db')
    if abs(v[0]) > 0.25:
        d = 1 if v[0] > 0 else -1
        for o in (-1, 0, 1): arrow2(img, x0 + o, y0 + 5 * d, x0 + o, y0 - (5 + 5 * abs(v[0])) * d, col, 4, 1)
    # 세 상 코일이 지금 전압만큼 밝아짐(고정자 단면 위)
    for j in range(36):
        k3 = {'ph_u': 0, 'ph_v': 1, 'ph_w': 2}[PH_OF_SLOT[j]]
        if abs(v[k3]) > 0.8:
            a = math.pi / 2 - (2 * math.pi * j / 36 + math.radians(5))
            s2, _ = cam.proj(np.array([P(0.74 * math.sin(a), 0.74 * math.cos(a))]))
            rect(img, s2[0][0] - 1, s2[0][1] - 1, s2[0][0] + 2, s2[0][1] + 2, WH)
    # 전기가 나가는 굵은 선 3가닥(단자함 → 오른쪽 아래 변환기 쪽)
    tb, _ = cam.proj(np.array([P(1.35, 0.0, -0.35)]))
    bx, by = tb[0]
    for k3 in range(3):
        yb = max(192, by - 10) + 4 * k3
        path = [(bx - 6 + 6 * k3, max(by, yb + 2)), (bx - 6 + 6 * k3, yb), (266, yb)]
        for i in range(2): line2(img, *path[i], *path[i + 1], PHC[k3] * 0.6)
        n = 5
        for j in range(n):
            u = ((j + 0.5) / n + 0.08 * v[k3]) % 1.0
            L1 = abs(path[1][1] - path[0][1]); L2 = abs(path[2][0] - path[1][0]); d = u * (L1 + L2)
            x, y = (path[0][0], path[0][1] - d) if d < L1 else (path[1][0] + (d - L1), path[1][1])
            rect(img, x - 1, y - 1, x + 2, y + 2, PHC[k3])
    # 물결 그래프(오른쪽 끝이 지금)
    X0, Y0, X1, Y1 = 14, 358, 256, 396
    panel(img, X0, Y0, X1, Y1); cy_ = (Y0 + Y1) / 2; A = (Y1 - Y0) / 2 - 5; W_ = X1 - X0 - 8
    line2(img, X0 + 2, cy_, X1 - 2, cy_, hx('3a4466'), dash=2)
    xs = np.arange(W_); span = 1.25
    for k3 in (2, 1, 0):
        ys = cy_ - A * np.sin(2 * math.pi * WAVES_PER_REV * (rev - span * (1 - xs / (W_ - 1))) - 2 * math.pi / 3 * k3)
        cc = PHC[k3] if k3 == 0 else PHC[k3] * 0.55
        for i in range(W_ - 1): line2(img, X0 + 4 + i, ys[i], X0 + 5 + i, ys[i + 1], cc)
    yn = cy_ - A * v[0]; rect(img, X1 - 7, yn - 2, X1 - 2, yn + 3, WH)
    ntext(img, '전압', X0 + 4, Y0 + 1, PHC[0])
    k = beat_k(cx)
    if k > 0:
        if cx.beat_idx % 2 == 0: star(img, top[2][0], top[2][1], 5 + 9 * (1 - k), YL)
        else: star(img, X1 - 5, yn, 4 + 8 * (1 - k), YL)
        star(img, bx, by - 10, 3 + 5 * (1 - k), hx('feae34'))
    b = cx.u / cx.beat
    callout(img, '구리 코일', top[0][0], top[0][1], 190, 196)
    sr, _ = cam.proj(np.array([P(0.12, 0.57)]))
    callout(img, '도는 자석', sr[0][0], sr[0][1], 200, 322)
    if b >= 2: chipbox(img, PAIN['gen'], 135, 340, (60, 18, 24), (255, 200, 200), center=True)
    else: chipbox(img, f'실제 한 바퀴 {GEN_MS:.0f}ms', 135, 340, hx('3a4466'), YL, center=True)
    return img

# ---------------- ② 기어박스 ----------------
KB = 5.0
def draw_gear(cx):
    rev = loc(cx) * GEAR / 3            # 빠른 축(=발전기) 바퀴 수: 1박에 1바퀴
    phic = 2 * math.pi * rev / GEAR
    b = cx.u / cx.beat
    # 카메라: 빠른 축 작은 톱니(0~2박) → 중간축(2~4박) → 행성 기어 전체(4박~)
    P0 = np.array([X_CD, HSS[0] + 0.1, HSS[1] - 0.3]); P1 = np.array([X_AB, IMS[0] - 0.05, IMS[1] - 0.25]); P2 = np.array([0.0, 0.0, 0.1])
    k1 = sstep(1.2, 2.6, b); k2 = sstep(3.3, 5.0, b)
    tg = lerp(lerp(P0, P1, k1), P2, k2) * KB
    half = lerp(lerp(4.6, 6.2, k1), 14.5, k2) + 0.3 * math.sin(cx.t * 0.8)
    cam = mkcam(tg, -90, 14.4775, half, sy=292)
    ms = list(S('gcase', lambda: gear_case(KB))) + gearbox(phic, KB)
    fr = render3(ms, cam); img = fr.col
    pr = lambda y, z, x: cam.proj(np.array([[x * KB, y * KB, z * KB]]))[0][0]
    hs = pr(HSS[0], HSS[1], X_CD - 0.3); im = pr(IMS[0], IMS[1], X_AB - 0.2); ce = pr(0, 0, X_AB - 0.12)
    # 빠른 축 표시점: 1박에 한 바퀴 돌아 박마다 꼭대기
    ppu = round(240 / half * 2) / 2
    a = math.pi / 2 + 2 * math.pi * rev
    mx, my = hs[0] + 0.11 * KB * ppu * math.cos(a), hs[1] - 0.11 * KB * ppu * math.sin(a) * 0.97
    rect(img, mx - 1, my - 1, mx + 2, my + 2, WH)
    # 회전 방향 화살(호)
    def arc(c, r, a0, sgn, col):
        for j in range(10):
            aa = a0 + sgn * j * 0.09
            x, y = c[0] + r * math.cos(aa), c[1] - r * math.sin(aa)
            rect(img, x, y, x + 1, y + 1, col)
    arc(hs, RD_ * KB * ppu + 6, a, -1, YL)
    k = beat_k(cx)
    if k > 0:
        star(img, hs[0], hs[1] - RD_ * KB * ppu - 2, 5 + 9 * (1 - k), YL)
        if cx.beat_idx % 4 == 0: star(img, im[0], im[1], 6 + 12 * (1 - k), hx('feae34'))
    # 축마다 실제 rpm 표
    def tagrpm(p, s, col, dy=-10):
        if 6 < p[0] < 264 and 188 < p[1] < 396: chipbox(img, s, p[0], p[1] + dy, col, INK, center=True)
    tagrpm((hs[0], hs[1] + 26), f'{GEN_RPM:,.0f}rpm', hx('feae34'))
    if b >= 1.6: tagrpm((im[0], im[1] + 4), f'{RPM_IMS:.0f}rpm', hx('34b49a'))
    if b >= 3.4: tagrpm((ce[0], ce[1] - 4), f'{RPM_SUN:.1f}rpm', hx('c0cbdc'))
    if b >= 4.4:
        pl = pr(-(RS + RP) * 0.9, -(RS + RP) * 0.45, X_PL - 0.25)
        tagrpm((pl[0], pl[1] + 30), f'날개와 함께 {ROTOR_RPM}rpm', hx('4e92e6'))
    cr = pr(IMS[0] + 0.38, IMS[1] + 0.2, X_CD - 0.1); ar = pr(0.45, -0.45, X_AB - 0.1)
    if b < 3.0: callout(img, f'작은 톱니 {Z_D}개', hs[0], hs[1], 150, 190)
    if 1.6 <= b < 3.0: callout(img, f'큰 톱니 {Z_C}개', cr[0], cr[1], 14, 212)
    if 3.0 <= b < 5:
        callout(img, f'톱니 {Z_A}개', ar[0], ar[1], 14, 212)
        callout(img, f'{Z_B}개', im[0], im[1] - RB * KB * ppu, 200, 190)
    if b >= 5:
        rg = pr(0.75, -0.85, X_PL - 0.25)
        callout(img, '행성 기어', rg[0], rg[1], 14, 190)
        callout(img, f'{GEAR_CALC:.0f}배', hs[0], hs[1], 214, 190)
    if b >= 2: chipbox(img, PAIN['gear'], 135, 380, (60, 18, 24), (255, 200, 200), center=True)
    return img

# ---------------- ③ 날개 단면 ----------------
KS = 2.0
def section_slab():
    """자른 자리(반지름 40.45m)의 날개꼴 단면 판(밝게)."""
    x, z = section_xz(C_SEC, TW_SEC, 0.21, 1.0)
    V = [(x[i], R_SEC - 0.08, z[i]) for i in range(NPF)] + [(x[i], R_SEC, z[i]) for i in range(NPF)] + [(x.mean(), R_SEC - 0.08, z.mean()), (x.mean(), R_SEC, z.mean())]
    F = []; D = []; V = np.array(V, float); cen = V.mean(0)
    for j in range(NPF):
        j2 = (j + 1) % NPF
        for tri in ((j, j2, NPF + j2), (j, NPF + j2, NPF + j)): F.append(tri); D.append(V[list(tri)].mean(0) - cen)
        F.append((2 * NPF, j, j2)); D.append((0, -1, 0)); F.append((2 * NPF + 1, NPF + j, NPF + j2)); D.append((0, 1, 0))
    return fix_dirs(Mesh(V, F, 'cutw', oid=39, emit=True), np.array(D, float))
def draw_blade(cx):
    rot = loc(cx) / 3                    # 날개 바퀴 수
    psi = math.pi / 2 + 2 * math.pi * rot      # 날개에 올라탄 눈으로 보면 탑·나셀이 반대로 돈다
    b = cx.u / cx.beat; t = cx.t
    half = lerp(15.0, 9.6, sstep(0.0, 2.4, b)) + 0.2 * math.sin(t * 0.9)
    zs = R_SEC * KS
    cam = mkcam((lerp(-1.6, -0.4, sstep(0, 3, b)), 0.0, zs), 0, 14.4775, half, sy=lerp(284, 296, sstep(0, 3, b)))
    Q = chain(Sc(KS), Rx(psi))
    ms = [tower().xf(chain(Q, T(-OVERHANG, -HUB_H, 0))), nacelle(None).xf(Q), hub_mesh().xf(Sc(KS))]
    for k in range(3):
        m = blade(0.0, oid=30 + k, clip=((0, 0, 1), zs - 0.1 * KS) if k == 0 else None, cap='cutw' if k == 0 else None)
        ms.append(m.xf(chain(Sc(KS), Rx(math.pi / 2 + 2 * math.pi * k / 3))))
    ms.append(S('slab', section_slab).xf(chain(Sc(KS), Rx(math.pi / 2))))
    fr = render3(ms, cam, light=L_Z); img = fr.col
    sc, zc = cam.proj(np.array([[0.0, 0.0, zs]])); zc = float(zc[0]); ox, oy = sc[0]
    far = (fr.oid > 0) & (fr.oid != 39)
    img[far] = img[far] * 0.13 + np.array(hx('10152c')) * 0.87
    body = (fr.oid == 39)
    ppu = round(240 / half * 2) / 2; pm = ppu * KS          # 화면 px / m
    # '맞는 바람' = 바람(오른쪽→왼쪽) + 날개가 위로 달리는 속도(공기는 아래로 스침). 화면 방향: 아래로 크게 + 왼쪽으로 조금
    phi = PHI_SEC; beta = math.radians(TW_SEC)
    Wd = np.array([-math.sin(phi), math.cos(phi)])          # 공기 흐름 방향(화면 y는 아래가 +)
    Ld = np.array([-math.cos(phi), -math.sin(phi)])         # 양력 방향(왼쪽 + 조금 위)
    cd = np.array([-math.sin(beta), math.cos(beta)])        # 뒷전 방향
    spd = V_SEC / RATIOS[2]                                 # 화면 속 공기 속도 m/s(실제의 1/4)
    kb = beat_k(cx, 0.3)
    def fpos(s_, pp):
        ch = (pp + 0.3 * C_SEC) / C_SEC; side = 1 if s_ > 0 else -1
        hump = math.exp(-((ch - 0.4) / 0.6) ** 2)
        dev = side * (0.46 if side > 0 else 0.40) * hump * math.exp(-abs(s_) / 1.4)
        turn = 0.10 * max(0.0, pp - 0.2 * C_SEC) * math.exp(-abs(s_) / 3.0)      # 날개 뒤: 바람이 느려져 오른쪽으로 꺾임
        return ox + (-(s_ + dev) + turn + Wd[0] * pp) * pm, oy + Wd[1] * pp * pm
    Lp = 6.0
    for j, s_ in enumerate((0.16, -0.14, 0.6, -0.55, 1.1, -1.05, 1.7, -1.6, 2.4, -2.3, 3.2, -3.0)):
        fast = 1.25 if s_ > 0 else 0.85
        cc = np.array(hx('ffffff') if s_ > 0 else hx('86c8f0'))
        for pp in np.arange(-Lp / 2, Lp / 2, 0.1):
            x, y = fpos(s_, pp); x, y = int(x), int(y)
            if 2 <= x < 268 and 186 <= y < 398 and not body[y, x] and (int(round(pp * 10)) % 3 == 0): img[y, x] = hx('3a4466')
        for q in range(2):
            p0 = ((t * spd * fast / Lp + q / 2 + hash01(j, 5)) % 1.0) * Lp - Lp / 2
            for i, dp in enumerate(np.arange(0, 1.3 + 0.5 * kb, 0.04)):
                x, y = fpos(s_, p0 - dp); x, y = int(x), int(y)
                if 2 <= x < 268 and 186 <= y < 398 and not body[y, x]:
                    a_ = 1.0 if dp < 0.35 else 0.55
                    img[y, x] = cc * a_ + img[y, x] * (1 - a_)
                    if dp < 0.35 and x + 1 < 268 and not body[y, x + 1]: img[y, x + 1] = cc
    q4 = np.array([ox, oy]) - cd * (0.05 * C_SEC) * pm      # 힘이 걸리는 점(앞에서 1/4쯤)
    LL = 44 + 8 * kb
    if b >= 1:
        e = q4 + Ld * LL
        thick_arrow(img, q4[0], q4[1], e[0], e[1], hx('f77622'), 7)
        ntext(img, '양력', e[0] - 2, e[1] - 16, hx('feae34'))
    if b >= 2:
        up = 20 + 4 * kb                                    # 앞으로 끄는 몫(보기 좋게 키워 그림, 숫자가 실제 비율)
        thick_arrow(img, q4[0], q4[1], q4[0], q4[1] - up, YL, 5)
        chipbox(img, f'앞으로 {FWD_PCT:.0f}%', q4[0] + 44, q4[1] - up - 12, YL, INK, center=True)
    # 도는 쪽(위) 화살
    ax_ = ox + 30
    arrow2(img, ax_, oy + 34, ax_, oy + 4, WH, 4, 1); ntext(img, '도는 쪽', ax_ + 5, oy + 14, WH, bold=False)
    # 속도 표(오른쪽 아래)
    tx, ty = 172, 352
    rect(img, tx - 1, ty - 1, 265, ty + 43, INK); rect(img, tx, ty, 264, ty + 42, (14, 16, 30))
    ntext(img, f'날개 {V_SEC:.0f}m/s ↑', tx + 4, ty + 1, WH, bold=False)
    ntext(img, f'바람 {WIND}m/s ←', tx + 4, ty + 14, SKYB, bold=False)
    ntext(img, f'반지름 {R_SEC:.0f}m 자리', tx + 4, ty + 27, hx('8b9bb4'), bold=False)
    bk_ = beat_k(cx)
    if bk_ > 0:
        le = np.array([ox, oy]) - cd * 0.3 * C_SEC * pm
        star(img, le[0], le[1] - 3, 4 + 8 * (1 - bk_), YL)
    te = np.array([ox, oy]) + cd * 0.5 * C_SEC * pm
    callout(img, f'단면 폭 {C_SEC:.1f}m', te[0], te[1], 14, 380)
    if b >= 6: chipbox(img, '뿌리 13° → 끝 0° 비틀림', 14, 190, hx('3a4466'), WH)
    elif b >= 3: chipbox(img, PAIN['blade'], 14, 190, (60, 18, 24), (255, 200, 200))
    return img

# ---------------- ④ 각도 조절(실제 속도) ----------------
KC = 0.5
def wind_at(u):
    return WIND + (WIND_GUST - WIND) * min(1.0, max(0.0, (u - 1.0 * BEAT) / (3.6 * BEAT)))
def draw_ctrl(cx):
    az = az_of(cx); u = cx.u; b = u / cx.beat; t = cx.t
    v = wind_at(u); pit = pitch_of(v); gust = v / WIND
    hub = np.array([OVERHANG, HUB_H, 0.0]) * KC
    p = seg_p(cx)
    cam = mkcam(hub + np.array([lerp(-0.4, -1.0, ease(p)), 0, 0]), 45, 14.4775, lerp(14.0, 19.0, ease(p)), sy=lerp(262, 268, ease(p)))
    ms = turbine(az, KC, pitch=pit, cut=False)
    fr = render3(ms, cam, bg=sky(t, horizon=600, gust=gust), light=L_Q); img = fr.col
    wind_streaks(img, t * gust, n=int(10 * gust * gust), gust=gust, y0=190, y1=330)
    # 날개 뿌리 각도 표시(날개마다 뿌리 근처 노란 눈금)
    for k in range(3):
        a = az + 2 * math.pi * k / 3
        Pk = hub + np.array([0.9 * KC, math.cos(a) * 9 * KC, math.sin(a) * 9 * KC])
        s2, _ = cam.proj(np.array([Pk]))
        if 186 < s2[0][1] < 330: rect(img, s2[0][0] - 1, s2[0][1] - 1, s2[0][0] + 2, s2[0][1] + 2, YL)
    # 계기 4개(아래 띠)
    y0 = 338
    rect(img, 6, y0 - 2, 264, y0 + 58, INK); rect(img, 7, y0 - 1, 263, y0 + 57, (14, 16, 30))
    def bar(x, y, w, frac, col):
        rect(img, x, y, x + w, y + 6, NAV); rect(img, x, y, x + int(w * min(1, frac)), y + 6, col)
    ntext(img, f'바람 {v:.1f}m/s', 12, y0, SKYB); bar(12, y0 + 14, 110, v / CUT_OUT, SKYB)
    xr = 12 + int(110 * WIND / CUT_OUT); rect(img, xr, y0 + 12, xr + 1, y0 + 22, YL)
    ntext(img, f'날개 각도 {pit:.1f}°', 12, y0 + 28, YL); bar(12, y0 + 42, 110, pit / 23.47, YL)
    ntext(img, f'회전 {ROTOR_RPM}rpm', 140, y0, WH); bar(140, y0 + 14, 116, 1.0, hx('63c74d'))
    ntext(img, f'출력 {P_MW}MW', 140, y0 + 28, WH); bar(140, y0 + 42, 116, 1.0, hx('63c74d'))
    ntext(img, '그대로', 258, y0 + 28, hx('63c74d'), bold=False, right=True); ntext(img, '그대로', 258, y0, hx('63c74d'), bold=False, right=True)
    # 날개꼴 작은 그림: 각도가 눕는 모습
    gx, gy = 226, 216
    rect(img, gx - 34, gy - 22, gx + 36, gy + 26, INK); rect(img, gx - 33, gy - 21, gx + 35, gy + 25, (14, 16, 30))
    bb = math.radians(TW_SEC + pit) * 1.0
    cdv = np.array([-math.sin(bb), math.cos(bb)]); ndv = np.array([-math.cos(bb), -math.sin(bb)])
    u_ = np.linspace(0, 1, 30)
    yt = 5 * 0.21 * (0.2969 * np.sqrt(u_) - 0.126 * u_ - 0.3516 * u_ ** 2 + 0.2843 * u_ ** 3 - 0.1036 * u_ ** 4)
    for sgn in (1, -1):
        pts = [np.array([gx, gy]) + (cdv * (uu - 0.4) + ndv * sgn * tt) * 40 for uu, tt in zip(u_, yt)]
        for i in range(len(pts) - 1): line2(img, *pts[i], *pts[i + 1], WH)
    line2(img, gx, gy - 18, gx, gy + 22, hx('3a4466'), dash=2)
    arrow2(img, gx + 32, gy - 14, gx + 14, gy - 14, SKYB, 3, 1)
    ntext(img, f'{pit:.0f}°', gx - 30, gy + 10, YL)
    k = beat_k(cx)
    if k > 0:
        star(img, 12 + int(110 * v / CUT_OUT), y0 + 17, 3 + 6 * (1 - k), YL)
        hs, _ = cam.proj(np.array([hub + np.array([2.2 * KC, 0, 0])]))
        star(img, hs[0][0], hs[0][1], 4 + 8 * (1 - k), YL)
    r0, _ = cam.proj(np.array([hub + np.array([0.5 * KC, math.cos(az) * 5 * KC, math.sin(az) * 5 * KC])]))
    hb, _ = cam.proj(np.array([hub + np.array([-7 * KC, 2.6 * KC, 1.2 * KC])]))
    if b < 6: callout(img, '날개 뿌리가 돈다', min(260, max(8, r0[0][0])), min(330, max(190, r0[0][1])), 14, 190)
    else: callout(img, f'머리 회전 1초 {YAW_RATE}°', hb[0][0], hb[0][1], 14, 190)
    if b >= 4: chipbox(img, PAIN['ctrl'], 92, 318, (60, 18, 24), (255, 200, 200), center=True)
    return img

def draw3(cx):
    sid = cx.seg['id']
    img = {'real': draw_real, 'end': draw_real, 'gen': draw_gen, 'gear': draw_gear, 'blade': draw_blade, 'ctrl': draw_ctrl}[sid](cx)
    kf = beat_k(cx, 0.1)                                   # 박마다 장면 전체가 0.1초 살짝 밝아짐(박자 강세)
    if kf > 0: img[152:] = np.clip(img[152:].astype(np.float32) * (1 + 0.16 * kf), 0, 255).astype(img.dtype)
    img[:150] = hx('070a16'); img[150:152] = img[150:152] * 0.5 + hx('070a16') * 0.5      # 자막 자리는 비워 둠
    return img

# ---------------- 위쪽 계기판·장 제목(최종 해상도, 코어 compose 뒤) ----------------
NOTCH = {'real': 4, 'gen': 1, 'gear': 2, 'blade': 3, 'ctrl': 4, 'end': 4}
def rpm_fmt(v): return f'{v:,.0f}rpm' if v >= 100 else f'{v:.1f}rpm'
COUNTER = {'gen': [(0, rpm_fmt(GEN_RPM))],
           'gear': [(0, rpm_fmt(GEN_RPM)), (2, rpm_fmt(RPM_IMS)), (3.6, rpm_fmt(RPM_SUN)), (5, rpm_fmt(ROTOR_RPM))],
           'blade': [(0, rpm_fmt(ROTOR_RPM))], 'ctrl': [(0, rpm_fmt(ROTOR_RPM))], 'end': [(0, rpm_fmt(ROTOR_RPM))], 'real': [(0, rpm_fmt(ROTOR_RPM))]}
def counter_state(i, u, beat):
    """(지금 글, 이전 글, 굴러가는 진행 0~1)"""
    sid = SEG_IDS[i]; lst = COUNTER[sid]; cur = 0
    for k, (b0, _) in enumerate(lst):
        if u >= b0 * beat: cur = k
    age = u - lst[cur][0] * beat
    if cur > 0: old = lst[cur - 1][1]
    elif i > 0: old = COUNTER[SEG_IDS[i - 1]][-1][1]
    else: old = None
    if old == lst[cur][1]: old = None
    return lst[cur][1], old, min(1.0, age / 0.25)

def overlay(img, cx, s, i, u, loop):
    im = Image.new('RGBA', (360, 640), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.fontmode = '1'
    F = dp3_core.pfont(11, True); F2 = dp3_core.pfont(11, False)
    tl = lambda t, f=F: run_w(t, f is F)
    beat = cx.beat; age = u; sid = SEG_IDS[i]
    chip_t = s['label']; first = (age < 0.3 and i > 0 and not loop)
    if first: chip_t = {'gen': slowlab(RATIOS[0]) + '!', 'gear': '4배 빨리!', 'blade': '4배 빨리!', 'ctrl': '실제 속도!', 'end': '실제 속도!'}[sid]
    w = tl(chip_t); cxg = 515 / 3; y0, y1 = 76, 92
    grow = 2 if first else 0
    x0, x1 = cxg - w / 2 - 6 - grow, cxg + w / 2 + 6 + grow
    d.rectangle([x0 - 1, y0 - 1 - grow, x1 + 1, y1 + 1 + grow], fill=(8, 6, 14, 255))
    d.rectangle([x0, y0 - grow, x1, y1 + grow], fill=(247, 118, 34, 255) if first else (36, 20, 10, 255), outline=(247, 118, 34, 255))
    run_draw(d, int(cxg - w / 2), y0 + 1, chip_t, (24, 20, 37, 255) if first else (254, 174, 52, 255))
    # 왼쪽 막대 계기(한 단계에 한 칸)
    n_on = NOTCH[sid]; bl = beat_k(cx, 0.2) > 0
    for k in range(4):
        nx0 = 62 + k * 13; on = k < n_on; cur = (k == n_on - 1)
        col = (247, 118, 34, 255) if on else (40, 44, 70, 255)
        if cur and bl: col = (254, 231, 97, 255)
        d.rectangle([nx0 - 1, 79, nx0 + 10, 90], fill=(8, 6, 14, 255)); d.rectangle([nx0, 80, nx0 + 9, 89], fill=col)
    # 오른쪽 숫자(바뀌면 위로 굴러 올라감)
    rx = x1 + 6
    if i == 0 and not loop:
        k = min(1.0, age / 1.6); txt_new, txt_old, roll = rpm_fmt(ROTOR_RPM * (1 - (1 - k) ** 3)), None, 1.0
    elif loop: txt_new, txt_old, roll = rpm_fmt(ROTOR_RPM), None, 1.0
    else: txt_new, txt_old, roll = counter_state(i, u, beat)
    box_ = Image.new('RGBA', (int(max(tl(txt_new), tl(txt_old) if txt_old else 0)) + 4, 14), (0, 0, 0, 0)); db = ImageDraw.Draw(box_); db.fontmode = '1'
    e = roll * roll * (3 - 2 * roll)
    if txt_old and roll < 1: db.text((1, 1 - int(13 * e)), txt_old, font=F2, fill=(255, 255, 255, 255))
    db.text((1, 1 + (int(13 * (1 - e)) if txt_old else 0)), txt_new, font=F2, fill=(255, 255, 255, 255))
    d.rectangle([rx - 2, y0 - 1, rx + box_.width + 1, y1 + 1], fill=(8, 6, 14, 255))
    im.alpha_composite(box_, (int(rx), y0 + 1))
    # 장 제목(동그라미 번호 + 질문 + 빨간 답)
    if s.get('q') and not loop:
        num = {'gen': 1, 'gear': 2, 'blade': 3, 'ctrl': 4}[sid]
        by = 193; slide = int(max(0, 1 - age / 0.25) * -30)
        qw = tl(s['q']); aw = tl('→ ' + s['a'], F2)
        bw = int(max(qw + 24, aw + 8)) + 6
        d.rectangle([50 + slide - 1, by - 1, 50 + slide + bw + 1, by + 30], fill=(8, 6, 14, 235))
        d.rectangle([50 + slide, by, 50 + slide + 2, by + 29], fill=(247, 118, 34, 255))
        d.ellipse([55 + slide, by + 2, 69 + slide, by + 16], fill=(254, 231, 97, 255), outline=(8, 6, 14, 255))
        d.text((59 + slide, by + 3), str(num), font=F2, fill=(24, 20, 37, 255))
        run_draw(d, 73 + slide, by + 3, s['q'], (255, 255, 255, 255))
        if age >= 2 * beat: d.text((57 + slide, by + 17), '→ ' + s['a'], font=F2, fill=(255, 64, 80, 255))
    a = np.asarray(im)
    ys, xs = np.nonzero(a[..., 3] > 110)
    if len(ys) == 0: return img
    gy0, gy1, gx0, gx1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    sub = a[gy0:gy1, gx0:gx1]; m = (sub[..., 3] > 110).repeat(3, 0).repeat(3, 1)
    col = sub[..., :3].repeat(3, 0).repeat(3, 1)
    al = (sub[..., 3:4] / 255.0).repeat(3, 0).repeat(3, 1)
    reg = img[gy0 * 3:gy1 * 3, gx0 * 3:gx1 * 3].astype(float)
    reg = np.where(m[..., None], reg * (1 - al) + col * al, reg)
    out = img.copy(); out[gy0 * 3:gy1 * 3, gx0 * 3:gx1 * 3] = np.clip(reg, 0, 255).astype(np.uint8)
    return out

# ---------------- 소리: 바람 + 날개 '쉭' + 회전음(장마다 +6반음) + 톱니 '틱' ----------------
def extra_audio(ep, a):
    SR = chip.SR; n = len(a); t = np.arange(n) / SR
    out = np.zeros(n); rng = np.random.default_rng(55)
    def add(sig, t0, gain):
        i0 = int(t0 * SR)
        if i0 < 0 or i0 >= n: return
        seg = out[i0:i0 + len(sig)]; seg += sig[:len(seg)] * gain
    def lowpass(x, k):
        c = np.cumsum(np.insert(x, 0, 0.0)); return (c[k:] - c[:-k]) / k
    sid_t = np.array([ep.seg_at(x)[0] for x in t[::441]]).repeat(441)[:n]
    if len(sid_t) < n: sid_t = np.pad(sid_t, (0, n - len(sid_t)), mode='edge')
    ids = np.array(SEG_IDS)[sid_t]
    real = np.isin(ids, ['real', 'ctrl', 'end'])
    # 바람 바닥(늘 깔림, 실제 속도 장면에서 크게; ④에선 바람이 세지며 커짐)
    nz = rng.standard_normal(n + 400); wind = lowpass(nz, 60)[:n] * 6 + lowpass(nz, 300)[:n] * 14
    lvl = np.where(real, 1.0, 0.35)
    for s in ep.segs:
        if s['id'] == 'ctrl':
            m = (t >= s['t0']) & (t < s['t1'])
            lvl[m] *= np.array([wind_at(x - s['t0']) for x in t[m][::441]]).repeat(441)[:m.sum()] / WIND
    k_ = int(0.2 * SR); lvl = np.convolve(np.pad(lvl, (k_, k_), mode='edge'), np.ones(k_) / k_, 'same')[k_:k_ + n]
    out += wind * 0.05 * lvl * (0.8 + 0.2 * np.sin(2 * np.pi * 0.31 * t))
    # 날개가 탑 앞을 지날 때 '쉭'(실제 속도에서 1.65초마다)
    sw_n = int(0.5 * SR); sw = lowpass(rng.standard_normal(sw_n + 40), 12)[:sw_n] * np.sin(np.linspace(0, np.pi, sw_n)) ** 2 * 4
    for s in ep.segs:
        if s['id'] in ('real', 'ctrl', 'end'):
            for x in np.arange(s['t0'] + REAL_PERIOD / 2, s['t1'], REAL_PERIOD): add(sw, x - 0.25, 0.22)
    # 회전음: 장마다 +6반음(발전기 → 기어 → 날개), 실제 속도에서 가장 높지만 조용히
    base = 98.0; f = np.zeros(n); am = np.zeros(n); g = np.zeros(n)
    for k, s in enumerate(ep.segs):
        m = (t >= s['t0']) & (t < s['t1'] + (1 if k == len(ep.segs) - 1 else 0))
        sid = s['id']
        if sid in ('real', 'ctrl', 'end'): f[m] = base * 2 ** (18 / 12); am[m] = 0.0; g[m] = 0.35
        else:
            j = {'gen': 0, 'gear': 1, 'blade': 2}[sid]
            f[m] = base * 2 ** (6 * j / 12); g[m] = 1.0 if j < 2 else 0.5
            am[m] = [GEN_POLES / (LADDER[0] * ep.beat), 4 / ep.beat, 2 / ep.beat][j]
    kern = int(0.15 * SR)
    f = np.convolve(np.pad(f, (kern, kern), mode='edge'), np.ones(kern) / kern, 'same')[kern:kern + n]
    g = np.convolve(np.pad(g, (kern, kern), mode='edge'), np.ones(kern) / kern, 'same')[kern:kern + n]
    ph = 2 * np.pi * np.cumsum(f) / SR
    wh = 0.6 * np.sin(ph) + 0.2 * np.sin(2 * ph) + 0.12 * np.sin(3 * ph) + 0.08 * np.sign(np.sin(ph))
    trem = np.where(am > 0, 0.6 + 0.4 * np.cos(2 * np.pi * np.cumsum(am) / SR), 1.0)
    out += wh * trem * g * 0.10
    # 박마다: ① 전기 '웅' ② 톱니 '틱'(마디 첫 박은 '탕') ③ 공기 '슉' ④ 실제 속도는 작은 '딩'
    def tone(fr, dur, dec): tt = np.arange(int(0.3 * SR)) / SR; return np.sin(2 * np.pi * fr * tt) * np.exp(-tt / dec) * (tt < dur)   # 길이를 맞춰 더할 수 있게
    for b in np.arange(0, ep.dur - 1e-6, ep.beat):
        bi = int(round(b / ep.beat)); sid = ep.seg_at(b + 1e-3)[1]['id']
        if sid == 'gen':
            add(tone(180 if bi % 2 == 0 else 270, 0.3, 0.09) + 0.4 * tone(540, 0.2, 0.04), b, 0.3)
        elif sid == 'gear':
            add(tone(2650, 0.09, 0.018) + 0.5 * tone(3970, 0.06, 0.01), b, 0.26)
            for q in (0.25, 0.5, 0.75): add(tone(3300, 0.04, 0.006), b + q * ep.beat, 0.1)
            if bi % 4 == 0: add(tone(620, 0.25, 0.07) + 0.6 * tone(1490, 0.25, 0.06) + 0.3 * tone(2210, 0.2, 0.05), b, 0.22)
        elif sid == 'blade':
            nn = int(0.3 * SR); add(lowpass(rng.standard_normal(nn + 20), 6)[:nn] * np.exp(-np.arange(nn) / SR / 0.08) * 3, b, 0.2)
        else:
            add(tone(1320, 0.18, 0.05) + 0.4 * tone(1980, 0.12, 0.03), b, 0.13 if bi % 4 else 0.2)
    # 장 바뀔 때 휙
    for s in ep.segs[1:]:
        nn = int(0.35 * SR); z = rng.standard_normal(nn) * np.sin(np.linspace(0, np.pi, nn)) ** 2
        add(z * 0.5, max(0, s['t0'] - 0.2), 0.22)
    rm = np.sqrt(np.mean(a.astype(float) ** 2)) + 1e-9; ra = np.sqrt(np.mean(out ** 2)) + 1e-9
    mix = a + (out * (rm / ra) * 0.5).astype(np.float32)          # 효과음은 음악보다 약 6dB 작게
    mix = np.tanh(mix * 1.1); mix = mix / max(1e-6, np.abs(mix).max()) * 0.85
    return mix.astype(np.float32)

# ---------------- 코어에 붙이기(파일은 안 고침, 이 편을 그릴 때만 작동) ----------------
if not getattr(dp3_core.Episode3, '_alt_patched', False):
    _orig_compose = dp3_core.Episode3.compose
    def _compose(self, nat, cx, s, i, u, loop):
        img = _orig_compose(self, nat, cx, s, i, u, loop)
        hook = getattr(self.m, 'overlay', None)
        return hook(img, cx, s, i, u, loop) if hook else img
    dp3_core.Episode3.compose = _compose
    _orig_music = dp_core.Episode.music
    def _music(self):
        a = _orig_music(self); hook = getattr(self.m, 'extra_audio', None)
        return hook(self, a) if hook else a
    dp_core.Episode.music = _music
    dp3_core.Episode3._alt_patched = True
