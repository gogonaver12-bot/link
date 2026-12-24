"""세탁기 탈수 편(2세대, 3D 도트, 원리 #43). 단위 1 = 100mm.
실물 기준: 8kg 드럼세탁기(파나소닉 NA-148VG4: 드럼 지름 50cm, 드럼 70L, 1,400rpm, 본체 596x845x625mm).
  드럼 깊이 = 70L / (pi x 0.25^2) = 357mm. 바깥 통 안지름 550mm(드럼과 틈 25mm, 그림 가정).
  구멍 지름 5mm(가정), 둘레 120개(간격 13mm). 들어 올림 날개 3개. 세 갈래 받침(스파이더) + 축 + 베어링.
  모터: 축에 바로 붙은 바깥 회전자 BLDC(다이렉트 드라이브, 벨트 없음) - 회전자 지름 290mm(가정).
  매달기: 위 스프링 2개 + 아래 마찰 댐퍼 2개, 위쪽 콘크리트 무게추(약 25kg: 단면 5.18 x 깊이 200mm x 2,400kg/m3).
속도 사다리(growth rules ref_reel_cutaway_speedladder): 첫 마디 실제 속도 → 1/1024에서 마디마다 2배 → 실제 속도로 돌아와 첫 화면과 같은 상태.
노래 beats/n-washer 88bpm 14마디(38.2초). 장면은 A(앞 절개) · B(옆 절개) · A2(앞, 첫 화면과 같음) 셋, 장 사이는 카메라가 연속 확대/이동."""
import numpy as np, math, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pix3d import *
from lab3d import *
from PIL import Image, ImageDraw, ImageFont

ENGINE3 = True
SCENE_Y = 120
WATERMARK = True
TEXT_PLATE = True
NEXT_TEXT = '다음 원리: 헬리콥터는 어떻게 앞으로 갈까?'

# ---------------- 실제 수치와 노래 박자 ----------------
RPM = 1400                       # 최고 탈수 속도(분당 회전)
REAL_PERIOD = 60 / RPM           # 한 바퀴 0.0429초
BPM = 88.0                       # beats/n-washer
BEAT = 60 / BPM
BAR = 4 * BEAT
CYCLE_BEATS = 1                  # slow=1이면 한 바퀴가 1박
R_DRUM = 0.25                    # m
G_FORCE = (2 * math.pi * RPM / 60) ** 2 * R_DRUM / 9.81       # 약 548
RIM_KMH = 2 * math.pi * RPM / 60 * R_DRUM * 3.6               # 약 132
def SLOW(ratio): return REAL_PERIOD * ratio / (BEAT * CYCLE_BEATS)
def fmt_rpm(v):
    if v < 9.95: return f'{v:.1f}'
    return f'{int(round(v)):,}'

# ---------------- 구간(14마디) ----------------
# (id, 배율, 장 번호)   배율 r = 화면 속 한 바퀴 시간 / 실제 한 바퀴 시간
PLAN = [('fr0', 1, 0)] + [('fr' + str(k + 1), 2 ** (10 - k), k // 2 + 1) for k in range(10)] + \
       [('fr11', 1, 6), ('fr12', 1, 6), ('fr13', 1, 6)]
CH = {
    0: dict(sub=f'드럼 지름 500mm · {RPM:,}rpm', ans=None),
    1: dict(sub='① 물은 어디로 가나?', ans='구멍 밖으로 튕겨 나감'),
    2: dict(sub='② 옷은 왜 벽에 붙나?', ans=f'중력의 {G_FORCE:,.0f}배로 눌림'),
    3: dict(sub='③ 누가 돌리나?', ans='모터가 축에 바로 연결'),
    4: dict(sub='④ 왜 안 뛰어나가나?', ans='콘크리트 25kg + 스프링'),
    5: dict(sub='⑤ 짜낸 물은 어디로?', ans='배수 펌프가 밖으로'),
    6: dict(sub='⑥ 다시 실제 속도', ans='탈수는 물 던지기'),
}
G_TXT = f'{G_FORCE:,.0f}배'          # '548배'
KMH_TXT = f'{RIM_KMH:,.0f}km'        # '132km'
CAPS = {
    'fr0': [(0, '세탁기 드럼은', '1초 23바퀴', f'Your washer: {RPM / 60:.0f} turns a second'), (2, '1분에', f'{RPM:,}번!', f'{RPM:,} rpm')],
    'fr1': [(0, '1024배 느리게', '보면', 'Slowed down 1024x'), (1, '옷 속의 물이', '', 'the water in your clothes'),
            (2, '바깥쪽으로', '밀려나', 'gets pushed outward'), (3, '작은 구멍', '지름 약 5mm', 'to 5 mm holes')],
    'fr2': [(0, '구멍을 지나', '', 'through the holes'), (1, '드럼 밖으로', '휙!', 'off the drum'),
            (2, '곧게', '날아가서', 'in a straight line'), (3, '바깥 통 벽에', '탁!', 'into the outer tub')],
    'fr3': [(0, '옷은', '드럼 벽에 착', 'Clothes stick to the wall'), (1, '벽이 옷을', '안쪽으로 당겨', 'the wall pulls them round'),
            (2, '그 힘이', '', 'that push is'), (3, '중력의', G_TXT, f'{G_FORCE:,.0f} times gravity')],
    'fr4': [(0, '옷은 못 빠져도', '', 'Clothes can\'t escape'), (1, '물은', '구멍으로 빠진다', 'but water can'),
            (2, '드럼 벽 속도', '', 'drum wall speed'), (3, '시속', KMH_TXT, f'{RIM_KMH:,.0f} km/h')],
    'fr5': [(0, '드럼 뒤를 보면', '', 'Look behind the drum'), (1, '드럼 뒤에', '세 갈래 받침', 'a 3-arm spider'),
            (2, '축 하나가', '통을 뚫고', 'one shaft through the tub'), (3, '뒤쪽', '모터로', 'to the motor')],
    'fr6': [(0, '벨트 없이', '', 'No belt'), (1, '모터가', '드럼에 직결', 'direct drive'),
            (2, '자석 바퀴가', '코일 밖을 돈다', 'magnets spin round the coils'), (3, '모터도 같이', f'{RPM:,}rpm', f'{RPM:,} rpm too')],
    'fr7': [(0, '반전!', '', 'Twist!'), (1, '세탁기 속엔', '콘크리트', 'there\'s concrete inside'),
            (2, '무게', '약 25kg', 'about 25 kg'), (3, '무거울수록', '덜 흔들린다', 'mass calms the shake')],
    'fr8': [(0, '통은 스프링에', '매달려 있고', 'the tub hangs on springs'), (1, '아래 댐퍼가', '', 'dampers below'),
            (2, '떨림을', '마찰로 삼킨다', 'soak up the shake'), (3, '그래서', '안 걸어 다닌다', 'so it won\'t walk')],
    'fr9': [(0, '튕겨 나간 물은', '', 'Thrown-off water'), (1, '바깥 통을', '타고 내려와', 'runs down the tub'),
            (2, '바닥에', '모였다가', 'pools at the bottom'), (3, '배수 펌프가', '', 'the drain pump')],
    'fr10': [(0, '호스로', '밖으로 보낸다', 'sends it out the hose'), (1, '빨리 돌수록', '', 'faster spin'),
             (2, '물이', '더 빠진다', 'more water out'), (3, '다시', '실제 속도로', 'back to real speed')],
    'fr11': [(0, '1초에', '23바퀴', '23 turns a second'), (1, '옷은 벽에', '물은 구멍으로', 'clothes stay, water goes'),
              (2, '탈수는', '', 'spinning is'), (3, '물을 던져서', '빼는 것', 'throwing water out')],
    'fr12': [(0, '세탁기는', '짜지 않는다', 'It doesn\'t wring'), (2, '물을', '던져 버린다', 'it throws the water away')],
    'fr13': [],
}
# 장면(shot) 이름: 장마다 한 장면(2마디, 약 5.5초). 같은 장 안의 두 마디는 id 끝 숫자만 달라 한 장면으로 이어짐.
# 첫 마디(실제 속도)와 ① 장은 카메라가 끊김 없이 구멍까지 밀고 들어가는 한 장면이라 cont=True(3마디 8.2초).
SHOT_ID = {'fr0': 'real', 'fr1': 'hole1', 'fr2': 'hole2', 'fr3': 'force1', 'fr4': 'force2', 'fr5': 'motor1', 'fr6': 'motor2',
           'fr7': 'mass1', 'fr8': 'mass2', 'fr9': 'pump1', 'fr10': 'pump2', 'fr11': 'end1', 'fr12': 'end2', 'fr13': 'end3'}
GLIDE_S = 0.0     # 코어의 확대 넘어가기 대신 이 편은 카메라가 절개면을 따라 0.85초 연속 확대/이동(2h: 컷 없는 한 줄 카메라)
SEGMENTS = []
for (sid, r, ch) in PLAN:
    d = dict(id=SHOT_ID[sid], key=sid, bars=1, slow=SLOW(r), caps=CAPS[sid], sub=CH[ch]['sub'])
    if sid == 'fr1': d['cont'] = True
    d['label'] = '실제 속도' if r == 1 else f'{r:,}배 느리게'
    if r <= 8 and r > 1: d['no_snap'] = True       # 빠른 단계는 흐림으로 보여 주고 박 강세는 별·계기판으로
    SEGMENTS.append(d)
INFO = {sid: dict(r=r, ch=ch, k=i) for i, (sid, r, ch) in enumerate(PLAN)}

def _sfx(r, ch):
    cyc = REAL_PERIOD * r; nb = cyc / BEAT            # 한 바퀴가 몇 박
    if r == 1: return [(0.0, 'tick', 0.32), (0.5, 'hiss', 0.16)]   # 1초 23번 째깍 → 윙 소리처럼(회전수 = 소리 빠르기)
    if nb >= 0.99:
        kind = {1: 'tick', 2: 'click', 3: 'buzz', 4: 'clunk'}.get(ch, 'click')
        ev = [(k / nb, 'clunk' if k == 0 else kind, 0.75 if k == 0 else 0.55) for k in range(4) if k / nb < 1]
        if ch == 4: ev.append((0.5, 'whoosh', 0.45))
        if ch == 1: ev += [((k + 0.5) / nb, 'tick', 0.3) for k in range(4) if (k + 0.5) / nb < 1]
        return ev
    if r == 8: return [(0.0, 'tick', 0.5), (0.5, 'whoosh', 0.35)]
    return [(0.0, 'tick', 0.42), (0.5, 'hiss', 0.22 if r == 2 else 0.16)]
SFX = {SHOT_ID[sid]: _sfx(r, ch) for (sid, r, ch) in PLAN}

# ---------------- 재료 ----------------
M = dict(MATS)
M.update({
    'cab':   ramp('3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'e4e9f2', 'ffffff'),     # 흰 법랑 몸통
    'cab2':  ramp('181425', '262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc'),     # 조작부
    'tub':   ramp('262b44', '3a4466', '5a6988', '8b9bb4', 'a8b4c8', 'c0cbdc'),     # 바깥 통(플라스틱)
    'drum':  ramp('3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'e4ecf6', 'ffffff'),     # 스테인리스 드럼
    'conc':  ramp('3e3a40', '57525a', '7a7068', 'a89c8c', 'b8ad9c', 'd0c6b4'),     # 콘크리트
    'rubber': ramp('08080c', '121218', '1c1c24', '282834', '3a3a48', '5a5a6a'),
    'glass': ramp('0a2a44', '124e89', '2f6db8', '5a9ad6', '86c8f0', 'e8f6ff'),
    'water': ramp('124e89', '0099db', '2ce8f5', '86c8f0', 'e8f6ff', 'ffffff'),
    'mag_n': ramp('3a040e', '6e0a1c', 'a22633', 'e43b44', 'ff6a60', 'ffc0c0'),
    'mag_s': ramp('0a1840', '124e89', '2f6db8', '0099db', '58a4ff', 'c0e2ff'),
    'coil':  ramp('2e1006', '5a220c', '8e3a14', 'c45a22', 'ec8a3e', 'ffd09a'),
    'cblur': ramp('3e2731', '68386c', 'b55088', 'c28569', 'e8b796', 'ead4aa'),     # 빨래가 흐려진 띠
    'disp':  ramp('0c2a1a', '145a40', '34a06a', '63c74d', 'b8f0a0', 'ffffff'),
    'cl_r':  ramp('3e2731', '733e39', 'a22633', 'e43b44', 'f6757a', 'ffc0c0'),     # 빨래: 빨강 수건
    'cl_b':  ramp('181425', '262b44', '124e89', '2f6db8', '86c8f0', 'c0e2ff'),     # 청바지
    'cl_w':  ramp('3a4466', '8b9bb4', 'c0cbdc', 'e4e9f2', 'ffffff', 'ffffff'),     # 흰 셔츠
    'cl_y':  ramp('733e39', 'be4a2f', 'f77622', 'feae34', 'fee761', 'fff4b0'),     # 노랑 수건
    'cl_g':  ramp('193c3e', '265c42', '3e8948', '63c74d', 'a8f0a0', 'e0ffd0'),     # 초록 티
})
M['_shiny'] = set(MATS['_shiny']) | {'drum', 'glass', 'cab'}

# ---------------- 치수(100mm = 1) ----------------
YC = 4.6                        # 드럼 축 높이
RD, RDI = 2.5, 2.49             # 드럼 바깥·안(벽 1mm)
ZB, ZF = -1.67, 1.9             # 드럼 뒤·앞 (깊이 357mm)
RT_IN, RT_OUT = 2.75, 2.81      # 바깥 통
TZB, TZF = -2.05, 2.3
CW, CH_, CD = 5.96, 8.45, 6.25  # 본체
ZC = 0.9                        # A 장면 자르는 면(z ≤ ZC만 남김)
NH = 120; PITCH = 2 * math.pi / NH; HOLE_R = 0.025; ROW = 0.13
CLIP_A = ((0, 0, 1), ZC)
CLIP_B = ((1, 0, 0), 0.0)
INKC = hx('05060c'); ORG = hx('ff8a2a'); RED = hx('ff3a44'); BLUEW = hx('2ce8f5')

# ---------------- 도형 도우미 ----------------
def zl(profile, n, mat, a0=0.0, a1=2 * math.pi, close=True, **kw):
    """z축 둘레 돌림. profile [(r, z)]. 각도 a는 xy평면에서 +x부터 반시계."""
    return lathe(profile, n, mat, a0, a1, close, **kw).xf(Rx(math.pi / 2))
def cylz(r, z0, z1, n, mat, **kw): return zl([(r, z0), (r, z1)], n, mat, **kw)
def tubez(ro, ri, z0, z1, n, mat, **kw):
    return zl([(ri, z0), (ro, z0), (ro, z1), (ri, z1), (ri, z0)], n, mat, close=False, **kw)
def ccw(poly):
    P = np.asarray(poly, float); a = 0.5 * np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1])
    return [tuple(p) for p in (P if a > 0 else P[::-1])]
def mmerge(ms, mat, **kw):
    V, F, o = [], [], 0
    for m in ms: V.append(m.V); F.append(m.F + o); o += len(m.V)
    return Mesh(np.vstack(V), np.vstack(F), mat, **kw)
def align_y(d):
    """y축을 방향 d로 돌리는 4x4."""
    d = np.asarray(d, float); d = d / np.linalg.norm(d); y = np.array([0, 1.0, 0])
    v = np.cross(y, d); s = np.linalg.norm(v); c_ = float(y @ d)
    if s < 1e-9: return np.eye(4) if c_ > 0 else Rx(math.pi)
    vx = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    R3 = np.eye(3) + vx + vx @ vx * ((1 - c_) / s ** 2)
    Mx = np.eye(4); Mx[:3, :3] = R3; return Mx
def cyl_between(p0, p1, r, n, mat, **kw):
    p0 = np.asarray(p0, float); p1 = np.asarray(p1, float); L = np.linalg.norm(p1 - p0)
    return cyl(r, L, n, mat, y0=0.0, **kw).xf(chain(T(*p0), align_y(p1 - p0)))
def withclip(ms, clip, cap=None):
    out = []
    for m in ms:
        mm = m.copy(clip=clip)
        if cap is not None and mm.cap is None: mm.cap = cap
        out.append(mm)
    return out

# ---------------- 무대 ----------------
def wall_side(Pw):
    gz = (np.abs(((Pw[:, 2] / 1.6) + 0.5) % 1 - 0.5) < 0.02)
    gy = (np.abs(Pw[:, 1] - 1.2) < 0.03) | (np.abs(Pw[:, 1] - 3.6) < 0.03)
    return np.where(gz | gy, -2, 0)
def tiles_side(Pw):
    t = 0.9
    g = (np.abs(((Pw[:, 0] / t) + 0.5) % 1 - 0.5) < 0.035) | (np.abs(((Pw[:, 2] / t) + 0.5) % 1 - 0.5) < 0.035)
    return np.where(g, -2, -1)
_C = {}
def cached(k, fn):
    if k not in _C: _C[k] = fn()
    return _C[k]
def stage(shot):
    if shot == 'A':
        return lab(width=30, depth=20, wall_z=-6.0) + [shadow(0, 0, 3.4, 3.4)]
    ms = [box(20, 0.2, 30, 'floor', pattern=tiles_side, outline=False, oid=900).xf(T(-4, -0.1, 0)),
          box(0.3, 14, 30, 'wall', pattern=wall_side, outline=False, oid=901).xf(T(-6.15, 7, 0)),
          box(0.4, 0.25, 30, 'trim', oid=902).xf(T(-5.9, 0.12, 0)),
          shadow(0, 0, 3.4, 3.4)]
    return ms

def cabinet(shot):
    clip = CLIP_A if shot == 'A' else CLIP_B
    hw = CW / 2; hd = CD / 2
    ms = [box(0.06, 8.1, CD, 'cab', oid=101).xf(T(-hw + 0.03, 0.3 + 4.05, 0)),
          box(0.06, 8.1, CD, 'cab', oid=101).xf(T(hw - 0.03, 0.3 + 4.05, 0)),
          box(CW, 0.18, CD, 'cab', oid=102).xf(T(0, CH_ - 0.09, 0)),
          box(CW - 0.12, 8.0, 0.06, 'cab2', oid=103).xf(T(0, 0.3 + 4.0, -hd + 0.03)),
          box(CW, 0.18, CD, 'dark', oid=104).xf(T(0, 0.21, 0))]
    for x in (-hw + 0.45, hw - 0.45):
        for z in (-hd + 0.45, hd - 0.45):
            ms.append(cyl(0.22, 0.12, 10, 'black', y0=0.0, oid=105).xf(T(x, 0.0, z)))
    if shot == 'B':   # 앞판(문 구멍 둘레를 네모 조각으로) + 조작부 + 문
        zf = hd - 0.03; rh = 2.05
        ms += [box(CW, YC - rh - 0.3, 0.06, 'cab', oid=106).xf(T(0, 0.3 + (YC - rh - 0.3) / 2, zf)),
               box(CW, 7.6 - (YC + rh), 0.06, 'cab', oid=106).xf(T(0, (7.6 + YC + rh) / 2, zf))]
        for s in (-1, 1):
            ms.append(box(hw - rh, 2 * rh, 0.06, 'cab', oid=106).xf(T(s * (rh + (hw - rh) / 2), YC, zf)))
        ms.append(box(CW, 0.78, 0.12, 'cab2', oid=107).xf(T(0, 7.6 + 0.39, hd - 0.06)))
        ms.append(box(0.9, 0.3, 0.04, 'disp', emit=True, oid=108).xf(T(-1.6, 8.0, hd + 0.02)))
        ms.append(cylz(0.25, hd, hd + 0.18, 14, 'alu2', oid=109).xf(T(1.7, 8.0, 0)))
        # 문: 바깥 고리 + 유리 그릇(통 안쪽으로 들어감)
        ms.append(tubez(2.35, 1.5, hd, hd + 0.22, 40, 'cab', oid=110).xf(T(0, YC, 0)))
        ms.append(zl([(0.0, 2.6), (0.85, 2.62), (1.3, 2.85), (1.5, 3.15), (1.5, hd + 0.18), (0.0, hd + 0.2)], 36, 'glass', oid=111,
                     close=True).xf(T(0, YC, 0)))
        # 고무 패킹(벨로우즈)
        ms.append(zl([(1.75, TZF + 0.06), (1.98, 2.55), (1.8, 2.75), (2.0, 2.95), (2.08, hd - 0.04), (1.95, hd - 0.04), (1.82, 2.95),
                      (1.66, 2.75), (1.82, 2.55), (1.66, TZF + 0.06)], 40, 'rubber', oid=112, close=False).xf(T(0, YC, 0)))
    return [m.copy(clip=clip, cap='cutw') for m in ms]

# ---------------- 바깥 통 + 무게추 + 고정자 ----------------
def conc_pat(Pw):
    q = np.floor(Pw * 9)
    n = np.sin(q[:, 0] * 12.99 + q[:, 1] * 78.23 + q[:, 2] * 37.7)
    return np.where(n > 0.82, 1, np.where(n < -0.86, -1, 0))
def stator_pat(Pw):
    a = np.arctan2(Pw[:, 1] - YC, Pw[:, 0])
    return np.where(((a / (2 * math.pi / 36)) % 1) < 0.5, 0, -1)
CLIP_X = ((1, 0, 0), 0.0)      # 뒤판·통 뒤는 오른쪽 반을 더 잘라(계단식 절개) 받침·모터가 보이게
def tub_local():
    ms = [tubez(RT_OUT, RT_IN, TZB, TZF, 48, 'tub', oid=200, cap='cut2'),
          cylz(RT_OUT, TZB - 0.06, TZB, 48, 'tub', oid=206, cap='cut2'),                       # 통 뒤판(오른쪽 반 잘림)
          tubez(RT_OUT, 1.75, TZF, TZF + 0.06, 48, 'tub', oid=200, cap='cut2'),
          cylz(0.55, -2.36, TZB - 0.06, 18, 'alu', oid=201, cap='cut'),                       # 베어링 집(잘림)
          cylz(1.22, -2.64, -2.38, 36, 'coil', oid=202, cap='coil', pattern=stator_pat)]      # 고정자(코일)
    for k in range(6):   # 통 뒤 보강 갈비
        a = k * math.pi / 3 + 0.3
        ms.append(box(2.1, 0.09, 0.1, 'tub', oid=203, cap='cut2').xf(chain(T(1.6 * math.cos(a), 1.6 * math.sin(a), TZB - 0.1), Rz(a))))
    # 콘크리트 무게추: 바닥이 통(r 2.83)을 따라 굽은 덩어리. 폭 380, 위 끝 축+350, 깊이 300mm → 약 25kg
    xs = np.linspace(-CW_A, CW_A, 15)
    poly = ccw([(-CW_A, CW_TOP)] + [(x, math.sqrt(2.83 ** 2 - x * x)) for x in xs] + [(CW_A, CW_TOP)])
    ms.append(extrude(poly, CW_D, 'conc', oid=204, cap='conc', pattern=conc_pat).xf(T(0, 0, CW_Z)))
    # 물 빠지는 구멍(통 바닥)
    ms.append(cyl(0.17, 0.45, 10, 'rubber', y0=-0.45, oid=205).xf(T(0.9, -math.sqrt(RT_OUT ** 2 - 0.81) + 0.05, 0.0)))
    return ms
CW_A, CW_TOP, CW_D, CW_Z = 1.9, 3.5, 3.0, 0.9
def cw_mass():
    a = CW_A; r = 2.83
    integ = a * math.sqrt(r * r - a * a) + r * r * math.asin(a / r)
    return (2 * a * CW_TOP - integ) * 0.01 * CW_D * 0.1 * 2400
TUBL = None
def tub_meshes(shot, wx, wy):
    global TUBL
    if TUBL is None: TUBL = tub_local()
    clip = CLIP_A if shot == 'A' else CLIP_B
    out = []
    for m in TUBL:
        mm = m.xf(T(wx, YC + wy, 0)); mm.clip = clip
        if m.oid in (201, 203, 206): mm.clip = [clip, CLIP_X]
        if mm.cap is None: mm.cap = 'cut2'
        out.append(mm)
    return out

# ---------------- 드럼(돌아가는 것) ----------------
def hole_pat(th, wx, wy, blur):
    def pat(Pw):
        x = Pw[:, 0] - wx; y = Pw[:, 1] - (YC + wy); z = Pw[:, 2]
        row = np.round((z - ZC) / ROW); dz = z - (ZC + row * ROW)
        if blur: return np.where(np.abs(dz) < 0.02, -2, 0)
        al = np.arctan2(y, x) - th
        k = al / PITCH - (np.abs(row) % 2) * 0.5
        da = (k - np.round(k)) * RD * PITCH
        return np.where(da * da + dz * dz < HOLE_R ** 2, -4, 0)
    return pat
def back_pat(th, wx, wy, blur):
    def pat(Pw):
        x = Pw[:, 0] - wx; y = Pw[:, 1] - (YC + wy)
        rr = np.hypot(x, y); ring_ = np.round(rr / ROW); dr = rr - ring_ * ROW
        if blur: return np.where((np.abs(dr) < 0.02) & (ring_ > 3), -2, 0)
        al = np.arctan2(y, x) - th; n = np.maximum(1, np.round(2 * math.pi * ring_ * ROW / 0.13))
        k = al / (2 * math.pi) * n; da = (k - np.round(k)) * 2 * math.pi * rr / n
        return np.where((da * da + dr * dr < HOLE_R ** 2) & (ring_ > 3), -4, 0)
    return pat
def band_local():
    ps = []
    w = RD * PITCH - 2 * HOLE_R
    for k in range(NH):
        a = (k + 0.5) * PITCH
        ps.append(box(w, RD - RDI, 0.11, 'drum').xf(chain(T((RD + RDI) / 2 * math.cos(a), (RD + RDI) / 2 * math.sin(a), ZC - HOLE_R + 0.055),
                                                         Rz(a + math.pi / 2))))
    return mmerge(ps, 'drum', oid=300, cap='drum')
CL_SEG = [(0.00, 0.11, 'cl_r', 2.22), (0.11, 0.19, 'cl_w', 2.30), (0.19, 0.31, 'cl_b', 2.18), (0.31, 0.38, 'cl_y', 2.27),
          (0.38, 0.47, 'cl_g', 2.24), (0.47, 0.58, 'cl_b', 2.20), (0.58, 0.66, 'cl_r', 2.29), (0.66, 0.75, 'cl_w', 2.21),
          (0.75, 0.84, 'cl_y', 2.25), (0.84, 0.92, 'cl_b', 2.19), (0.92, 1.00, 'cl_g', 2.28)]
def arcblock(ri, ro, a0, a1, z0, z1, n, mat, **kw):
    a = np.linspace(a0, a1, n + 1); V = []
    for (r, z) in ((ri, z0), (ro, z0), (ro, z1), (ri, z1)):
        V += [(r * math.cos(x), r * math.sin(x), z) for x in a]
    V = np.array(V); m_ = n + 1; F = []
    ring_ = [0, 1, 2, 3, 0]
    for q in range(4):
        A0, B0 = ring_[q] * m_, ring_[q + 1] * m_
        for i in range(n):
            F += [(A0 + i, A0 + i + 1, B0 + i + 1), (A0 + i, B0 + i + 1, B0 + i)]
    for (e, sgn) in ((0, 1), (n, -1)):
        q = [k * m_ + e for k in range(4)]
        F += [(q[0], q[1], q[2]), (q[0], q[2], q[3])] if sgn < 0 else [(q[0], q[2], q[1]), (q[0], q[3], q[2])]
    M_ = Mesh(V, np.array(F), mat, **kw)
    return M_
def clothes_local(blur):
    if blur:
        def pat(Pw):
            r = np.hypot(Pw[:, 0], Pw[:, 1] - YC)
            return np.where(np.floor(r * 22) % 2 == 0, 0, -1)
        return [tubez(RDI - 0.005, 2.24, ZB + 0.06, ZF - 0.08, 64, 'cblur', oid=320, cap='cblur', pattern=None)]
    out = []
    for j, (a0, a1, mat, ri) in enumerate(CL_SEG):
        A0, A1 = a0 * 2 * math.pi, a1 * 2 * math.pi
        n = max(3, int((a1 - a0) * 64))
        out.append(arcblock(ri, RDI - 0.005, A0, A1, ZB + 0.06, ZF - 0.08, n, mat, oid=321 + j, cap=mat))
    return out
def lifter_local():
    poly = ccw([(RDI, -0.26), (RDI, 0.26), (RDI - 0.40, 0.08), (RDI - 0.40, -0.08)])
    base = extrude(poly, ZF - ZB - 0.16, 'alu2', oid=330, cap='alu').xf(T(0, 0, (ZF + ZB) / 2))
    return [base.xf(Rz(math.pi / 2 + k * 2 * math.pi / 3)) for k in range(3)]
def rotor_local(blur):
    ms = [cylz(1.45, -2.86, -2.8, 40, 'steel', oid=340, cap='cut'),
          tubez(1.45, 1.38, -2.86, -2.36, 40, 'steel', oid=340, cap='cut'),
          cylz(0.17, -2.86, ZB - 0.18, 10, 'steel', oid=341, cap='steel'),          # 축(지름 34mm)
          cylz(0.36, ZB - 0.22, ZB - 0.02, 16, 'alu', oid=342, cap='alu')]          # 받침 가운데
    for k in range(3):   # 세 갈래 받침(스파이더)
        a = math.pi / 2 + k * 2 * math.pi / 3
        ms.append(box(2.0, 0.24, 0.14, 'alu', oid=343, cap='alu').xf(chain(T(1.15 * math.cos(a), 1.15 * math.sin(a), ZB - 0.1), Rz(a))))
    if blur:
        ms.append(tubez(1.38, 1.30, -2.8, -2.4, 40, 'cblur', oid=344, cap='cblur'))
    else:
        for k in range(24):
            a = (k + 0.5) * 2 * math.pi / 24
            ms.append(box(0.32, 0.07, 0.38, 'mag_n' if k % 2 else 'mag_s', oid=344, cap='mag_n' if k % 2 else 'mag_s').xf(
                chain(T(1.34 * math.cos(a), 1.34 * math.sin(a), -2.6), Rz(a + math.pi / 2))))
    return ms
_DL = {}
def drum_meshes(shot, th, wx, wy, blur):
    key = (shot, blur)
    if key not in _DL:
        if shot == 'A':
            wall = tubez(RD, RDI, ZB, ZC - HOLE_R, 64, 'drum', oid=301, cap='drum')
            ms = [wall, band_local()]
        else:
            ms = [tubez(RD, RDI, ZB, ZF, 64, 'drum', oid=301, cap='drum'),
                  tubez(RD, 1.55, ZF - 0.02, ZF, 48, 'drum', oid=302, cap='drum')]
        ms += [cylz(RD, ZB - 0.012, ZB, 48, 'drum', oid=303, cap='drum')]
        if not blur: ms += lifter_local()
        ms += rotor_local(blur)
        _DL[key] = ms
    if (key, 'cl') not in _DL: _DL[(key, 'cl')] = clothes_local(blur)
    ms = _DL[key] + _DL[(key, 'cl')]
    Mx = chain(T(wx, YC + wy, 0), Rz(th))
    clip = CLIP_A if shot == 'A' else CLIP_B
    out = []
    pat = hole_pat(th, wx, wy, blur); bpat = back_pat(th, wx, wy, blur)
    for m in ms:
        mm = m.xf(Mx); mm.clip = clip
        if m.oid == 301: mm.pattern = pat
        if m.oid == 303: mm.pattern = bpat; mm.clip = [clip, CLIP_X]
        if mm.cap is None: mm.cap = 'drum'
        out.append(mm)
    return out

# ---------------- 스프링·댐퍼·펌프·물 ----------------
def spring_ends(s, wx, wy):
    out = []
    for sx in (-1, 1):
        xb = sx * 2.2
        out.append((np.array([sx * 2.7, CH_ - 0.26, -1.2]), np.array([xb + wx, YC + wy + math.sqrt(RT_OUT ** 2 - 2.2 ** 2), -1.2])))
    return out
def damper_meshes(shot, wx, wy):
    ms = []
    for sx in (-1, 1):
        if shot == 'B' and sx > 0: continue
        p0 = np.array([sx * 1.9, 0.32, 0.0]); p1 = np.array([sx * 1.0 + wx, YC + wy - math.sqrt(RT_OUT ** 2 - 1.0), 0.0])
        d = p1 - p0; L = np.linalg.norm(d); u = d / L
        ms.append(cyl_between(p0, p0 + u * 1.15, 0.16, 12, 'black', oid=400))
        ms.append(cyl_between(p0 + u * 1.1, p1, 0.06, 8, 'steel', oid=401))
        ms.append(cyl_between(p1 - u * 0.12, p1 + u * 0.05, 0.12, 8, 'tub', oid=402))
    return ms
PUMP = (1.75, 0.75, -0.2)
def pump_meshes(shot, wx, wy):
    px, py, pz = PUMP
    yo = YC + wy - math.sqrt(RT_OUT ** 2 - 0.81) - 0.4
    return [box(1.0, 0.75, 0.9, 'cab2', oid=410).xf(T(px, py, pz)),
            cylz(0.32, pz + 0.45, pz + 0.75, 14, 'cab2', oid=411).xf(T(px, py, 0)),
            cyl(0.18, 0.12, 12, 'alu2', oid=414).xf(T(px, py + 0.38, pz)),
            cyl_between((0.9 + wx, yo + 0.02, 0.0), (0.9, 1.6, 0.0), 0.15, 10, 'rubber', oid=412),
            cyl_between((0.9, 1.6, 0.0), (px - 0.25, py + 0.3, pz), 0.15, 10, 'rubber', oid=412),
            cyl_between((px + 0.45, py, pz), (2.6, py, pz), 0.11, 10, 'rubber', oid=413)]
def water_meshes(shot, wx, wy, k):
    """통 바닥 물(바닥에서 drum 사이 틈). k 0~1 물 높이."""
    if k <= 0: return []
    lv = YC + wy - RT_IN + 0.04 + 0.12 * k
    m = cylz(RT_IN - 0.01, TZB + 0.01, TZF - 0.01, 40, 'water', oid=420, cap='water', outline=False)
    m = m.xf(T(wx, YC + wy, 0)); m.clip = [CLIP_A, ((0, 1, 0), lv)]
    return [m]

# ---------------- 카메라 ----------------
DIST = 60.0
def basis(yaw, elev):
    y, e = math.radians(yaw), math.radians(elev)
    d = np.array([math.sin(y) * math.cos(e), math.sin(e), math.cos(y) * math.cos(e)])
    f = -d; r = np.cross(f, (0, 1.0, 0)); r /= np.linalg.norm(r); u = np.cross(r, f)
    return d, r, u
VIEW = {'A': (0.0, 14.4775), 'B': (90.0, 14.4775)}
def make_cam(shot, focus, sx, sy, ppu):
    d, r, u = basis(*VIEW[shot])
    dx = (sx - 135) / ppu; dy = (240 - sy) / ppu
    tg = np.asarray(focus, float) - r * dx - u * dy
    ortho = 240.0 / ppu
    return Cam(tg + d * DIST, tg, fov=2 * math.degrees(math.atan(ortho / DIST)))
def ring_pt(a_deg, rr, z=ZC):
    a = math.radians(a_deg); return (rr * math.cos(a), YC + rr * math.sin(a), z)
HOLE_A = -38.0
FC = (0.0, YC + 0.15, ZC)
KEY = {
    'A0': (FC, 135, 320, 31.0), 'A0b': (FC, 135, 328, 33.0),
    'A1': (ring_pt(HOLE_A, 2.6), 135, 288, 260.0), 'A1b': (ring_pt(HOLE_A, 2.6), 130, 286, 230.0),
    'A2': (ring_pt(-50, 2.05), 135, 286, 88.0), 'A2b': (ring_pt(-50, 2.05), 140, 282, 80.0),
    'A3': ((0.55, YC - 0.1, ZC), 135, 286, 72.0), 'A3b': ((0.55, YC - 0.1, ZC), 135, 286, 64.0),
    'A4': ((0.0, 4.25, ZC), 135, 319, 24.0), 'A4b': ((0.0, 4.25, ZC), 135, 325, 25.5),
    'A5': ((1.0, 1.55, ZC), 135, 300, 50.0), 'A5h': ((1.0, 1.55, ZC), 135, 300, 54.0),
    'A5b': ((0.0, 4.3, ZC), 135, 325, 25.5),
    'F0': (FC, 135, 320, 29.0),
}
def zoom_cam(shot, A, B, e):
    """A→B 확대: B의 초점이 화면에서 곧게 움직이고 배율은 기하 보간."""
    fA, sxA, syA, pA = A; fB, sxB, syB, pB = B
    d, r, u = basis(*VIEW[shot])
    off = np.asarray(fB, float) - np.asarray(fA, float)
    sPx = sxA + float(off @ r) * pA; sPy = syA - float(off @ u) * pA
    ppu = pA ** (1 - e) * pB ** e
    return make_cam(shot, fB, sPx * (1 - e) + sxB * e, sPy * (1 - e) + syB * e, ppu)
def cam_for(cx, t):
    """t: 장면 시각(박 강세로 휘지 않은 시간). 장 시작에서 0.85초 확대/이동 + 장 안에서는 느린 흐름(끊김 없는 한 장면)."""
    b = t / BAR
    def seg(k0, k1, a, bkey, lead=0.85, flow=None):
        tt = t - k0 * BAR; L = (k1 - k0) * BAR
        if a is not None and tt < lead: return zoom_cam('A', KEY[a], KEY[bkey], ease(tt / lead))
        l0 = lead if a else 0
        return zoom_cam('A', KEY[bkey], KEY[flow or (bkey + 'b')], ease((tt - l0) / (L - l0)))
    if b < 1: return seg(0, 1, None, 'A0')
    if b < 3: return seg(1, 3, 'A0b', 'A1')
    if b < 5: return seg(3, 5, 'A1b', 'A2')
    if b < 7: return seg(5, 7, 'A2b', 'A3')
    if b < 9: return seg(7, 9, 'A3b', 'A4')
    if b < 10: return seg(9, 10, 'A4b', 'A5', lead=0.9, flow='A5h')
    if b < 11: return zoom_cam('A', KEY['A5h'], KEY['A5b'], ease((t - 10 * BAR) / BAR))
    if b < 11 + 0.3: return zoom_cam('A', KEY['A5b'], KEY['F0'], ease((t - 11 * BAR) / (0.3 * BAR)))
    k = ease(min(1.0, (t - 11.3 * BAR) / (1.7 * BAR)))
    return zoom_cam('A', KEY['F0'], KEY['A0'], k)

# ---------------- 2D 도구 ----------------
FONTD = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'fonts')
_PF = {}
def pf(size, bold=True):
    k = (size, bold)
    if k not in _PF:
        fn = ('Galmuri11-Bold.ttf' if bold else 'Galmuri11.ttf') if size % 11 == 0 else 'Galmuri9.ttf'
        _PF[k] = ImageFont.truetype(os.path.join(FONTD, fn), size)
    return _PF[k]
_GL = {}
def glyph(s, size, bold):
    k = (s, size, bold)
    if k not in _GL:
        f = pf(size, bold); w = int(ImageDraw.Draw(Image.new('L', (1, 1))).textlength(s, font=f)) + 4
        im = Image.new('L', (w + 8, size + 6), 0); d = ImageDraw.Draw(im); d.fontmode = '1'
        if size == 11 and bold:   # 11px 굵은 글꼴은 5가 6처럼 보여서 숫자만 보통 글꼴 두 번(가로 1칸 겹침)
            import re as _re
            xx = 1
            for run in _re.findall(r'\d+|\D+', s):
                if run[0].isdigit():
                    fr_ = pf(11, False); d.text((xx, 0), run, font=fr_, fill=255); d.text((xx + 1, 0), run, font=fr_, fill=255)
                    xx += d.textlength(run, font=fr_) + 1
                else:
                    d.text((xx, 0), run, font=f, fill=255); xx += d.textlength(run, font=f)
        else:
            d.text((1, 0), s, font=f, fill=255)
        a = np.asarray(im) > 0; ys, xs = np.nonzero(a)
        _GL[k] = (ys, xs, (xs.max() + 1) if len(xs) else 0, (ys.max() + 1) if len(ys) else 0)
    return _GL[k]
def ntext(img, s, x, y, col, size=11, bold=True, center=False, right=False, outline=True, alpha=1.0):
    ys, xs, w, h = glyph(s, size, bold)
    if not len(xs): return 0
    x = int(round(x - (w / 2 if center else (w if right else 0)))); y = int(round(y))
    H, W = img.shape[:2]; col = np.asarray(col, float)
    def put_(Y, X, c_):
        ok = (Y >= 0) & (Y < H) & (X >= 0) & (X < W)
        img[Y[ok], X[ok]] = img[Y[ok], X[ok]] * (1 - alpha) + c_ * alpha
    if outline:
        for (oy, ox) in ((1, 0), (0, 1), (1, 1), (-1, 0), (0, -1), (2, 1), (1, 2)):
            put_(ys + y + oy, xs + x + ox, INKC)
    put_(ys + y, xs + x, col)
    return w
def rect(img, x0, y0, x1, y1, col, alpha=1.0):
    H, W = img.shape[:2]; x0, y0, x1, y1 = [int(round(v)) for v in (x0, y0, x1, y1)]
    x0, x1 = max(0, x0), min(W, x1); y0, y1 = max(0, y0), min(H, y1)
    if x1 > x0 and y1 > y0: img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - alpha) + np.asarray(col, float) * alpha
def star(img, x, y, k, col=None, r0=2, r1=10):
    col = hx('fee761') if col is None else col
    H, W = img.shape[:2]
    if not (-20 < x < W + 20 and -20 < y < H + 20): return
    r = r0 + (r1 - r0) * k
    for j, a in enumerate(np.linspace(0, 2 * math.pi, 8, endpoint=False)):
        rr = r if j % 2 == 0 else r * 0.6
        line2(img, x + 2 * math.cos(a), y + 2 * math.sin(a), x + rr * math.cos(a), y + rr * math.sin(a), INKC if k > 0.8 else col)
    if k < 0.5 and 2 <= x < W - 3 and 2 <= y < H - 3: img[int(y) - 1:int(y) + 2, int(x) - 1:int(x) + 2] = WHT
def callout(img, s, ax, ay, bx, by, age):
    """흰 상자 + 가는 지시선(최대 2개/장)."""
    if age < 0: return
    k = min(1.0, age / 0.25)
    ys, xs, w, h = glyph(s, 11, True)
    bx = min(max(bx, 6 + w / 2 + 4), 264 - w / 2 - 4)
    x0 = int(bx - w / 2 - 4); y0 = int(by - 3); x1 = int(bx + w / 2 + 4); y1 = int(by + h + 3)
    ex = ax + (bx - ax) * 1.0; ey = by + h / 2
    # 지시선은 점점 뻗음
    lx = ax + (ex - ax) * k; ly = ay + (ey - ay) * k
    line2(img, ax + 1, ay + 1, lx + 1, ly + 1, INKC); line2(img, ax, ay, lx, ly, WHT)
    rect(img, ax - 2, ay - 2, ax + 2, ay + 2, INKC); rect(img, ax - 1, ay - 1, ax + 1, ay + 1, hx('fee761'))
    if k < 1: return
    rect(img, x0 - 1, y0 - 1, x1 + 2, y1 + 2, INKC); rect(img, x0, y0, x1, y1, WHT)
    ntext(img, s, bx, by, hx('181425'), center=True, outline=False)
def arc2(img, cx_, cy_, rx, ry, a0, a1, col, n=18):
    pts = [(cx_ + rx * math.cos(a), cy_ - ry * math.sin(a)) for a in np.linspace(a0, a1, n)]
    for i in range(n - 1):
        line2(img, pts[i][0] + 1, pts[i][1] + 1, pts[i + 1][0] + 1, pts[i + 1][1] + 1, INKC)
        line2(img, *pts[i], *pts[i + 1], col)
    return pts
def proj(cam, P):
    S, Z = cam.proj(np.asarray(P, float).reshape(-1, 3)); return S

# ---------------- 물방울(구멍 밖으로 곧게) ----------------
def drops(fr, cam, s, wx, wy, ppu, blur, region=None):
    """s: 누적 바퀴 수. 구멍 k에서 s_r에 나온 물방울은 그 순간 접선 방향으로 곧게(실험실 기준) 날아감.
    날아간 거리 = 2*pi*R*(s - s_r) → 바깥 통(r=2.75)까지 sqrt(2.75^2-2.5^2) = 1.146(115mm)."""
    img = fr.col; H, W = img.shape[:2]
    DS = 0.011; NJ = 8
    k = np.arange(NH); wet = hash01(k, 7) > 0.55
    k = k[wet]; h = hash01(k, 3)
    jn = np.floor(s / DS - h)                       # 가장 최근에 나온 방울 번호
    J = jn[:, None] - np.arange(NJ)[None, :]
    sr = (J + h[:, None]) * DS                      # 나온 때(바퀴)
    ds = s - sr
    phi = k[:, None] * PITCH + 2 * math.pi * sr     # 나온 자리 각도(그때 구멍 위치)
    L = 2 * math.pi * RD * ds
    ok = (L < 1.146) & (ds >= 0)
    rr = RD + 0.004
    x = rr * np.cos(phi) - L * np.sin(phi); y = rr * np.sin(phi) + L * np.cos(phi)
    P = np.stack([x[ok] + wx, y[ok] + YC + wy, np.full(ok.sum(), ZC - 0.004)], 1)
    if len(P) == 0: return
    S, Z = cam.proj(P)
    rad = max(1, int(round(0.016 * ppu)))           # 물방울 반지름 약 1.6mm
    if blur:   # 빠를 땐 줄무늬
        tdir = np.stack([-np.sin(phi[ok]), np.cos(phi[ok])], 1)
        for (sx, sy), (dx, dy) in zip(S, tdir):
            if 0 <= sx < W and 0 <= sy < H:
                line2(img, sx, sy, sx - dx * 5, sy + dy * 5, BLUEW)
        return
    for (sx, sy) in S:
        if -rad <= sx < W + rad and -rad <= sy < H + rad:
            if rad <= 1:
                xi, yi = int(sx), int(sy)
                if 0 <= xi < W - 1 and 0 <= yi < H - 1: img[yi:yi + 2, xi:xi + 2] = BLUEW
            else:
                x0, x1 = int(sx - rad - 1), int(sx + rad + 2); y0, y1 = int(sy - rad - 1), int(sy + rad + 2)
                if x1 < 0 or y1 < 0 or x0 >= W or y0 >= H: continue
                yy, xx = np.mgrid[max(0, y0):min(H, y1), max(0, x0):min(W, x1)]
                d2 = (xx - sx) ** 2 + (yy - sy) ** 2
                img[yy[d2 <= (rad + 1) ** 2], xx[d2 <= (rad + 1) ** 2]] = INKC
                img[yy[d2 <= rad ** 2], xx[d2 <= rad ** 2]] = hx('0099db')
                hl = d2 <= (rad * 0.45) ** 2
                img[(yy[hl] - max(1, rad // 3)).clip(0, H - 1), (xx[hl] - max(1, rad // 3)).clip(0, W - 1)] = hx('e8f6ff')
def hole_wall(img, cam, th, wx, wy, ppu):
    """확대했을 때 드럼 벽(절개면)을 구멍 틈이 보이게 다시 그림: 벽 조각 사이 빈칸 = 지름 5mm 구멍.
    실제 벽 두께 약 1mm는 화면에서 3px도 안 돼서 선 굵기만 약 2.6mm로 키움(구멍 간격·지름은 그대로)."""
    H, W = img.shape[:2]
    wpx = max(2, int(round(0.026 * ppu)))
    dh = HOLE_R / RD
    for k in range(NH):
        a0 = k * PITCH + th + dh; a1 = (k + 1) * PITCH + th - dh
        aa = np.linspace(a0, a1, 4)
        P = np.stack([wx + RD * np.cos(aa), YC + wy + RD * np.sin(aa), np.full(4, ZC)], 1)
        S = proj(cam, P)
        if not ((S[:, 0] > -10) & (S[:, 0] < W + 10) & (S[:, 1] > -10) & (S[:, 1] < H + 10)).any(): continue
        for i in range(3):
            (x0, y0), (x1, y1) = S[i], S[i + 1]
            for o in (-1, wpx):
                line2(img, x0, y0 + o, x1, y1 + o, INKC); line2(img, x0 + o, y0, x1 + o, y1, INKC)
            for o in range(wpx):
                cc = hx('ffffff') if o == 0 else (hx('5a6988') if o < wpx - 1 else hx('3a4466'))
                line2(img, x0, y0 + o, x1, y1 + o, cc); line2(img, x0 + o, y0, x1 + o, y1, cc)
def cloth_water(fr, cam, s, th, wx, wy, ppu):
    """빨래 속 물: 드럼과 같이 돌며 바깥(구멍 쪽)으로 밀려남."""
    img = fr.col; H, W = img.shape[:2]
    k = np.arange(NH * 2); hole = (k // 2); h = hash01(k, 11)
    fr_ = (s / 0.008 + h) % 1.0
    r = 2.27 + 0.22 * fr_
    a = hole * PITCH + (hash01(k, 5) - 0.5) * PITCH * 0.5 * (1 - fr_) + th
    P = np.stack([r * np.cos(a) + wx, r * np.sin(a) + YC + wy, np.full(len(k), ZC + 0.002)], 1)
    S, Z = cam.proj(P)
    rad = max(1, int(round(0.009 * ppu)))
    for (sx, sy) in S:
        xi, yi = int(sx), int(sy)
        if rad <= 1:
            if 0 <= xi < W - 1 and 0 <= yi < H - 1: img[yi:yi + 1, xi:xi + 1] = hx('86c8f0')
        elif rad <= xi < W - rad and rad <= yi < H - rad:
            img[yi - rad:yi + rad, xi - rad:xi + rad] = hx('0099db')
            img[yi - rad:yi - rad + 1, xi - rad:xi] = hx('e8f6ff')

# ---------------- 계기판(위) ----------------
def hud(img, cx, sid, t):
    info = INFO[sid]; r = info['r']; idx = info['k']
    steps = 10 - int(round(math.log2(r)))
    # 이전 단계 값(구르기용)
    prev_r = PLAN[idx - 1][1] if idx > 0 else 1
    u = cx.u
    y0 = 156
    rect(img, 4, y0 - 3, 266, y0 + 17, hx('0e1222'), 0.82)
    rect(img, 4, y0 - 3, 266, y0 - 2, hx('3a4466'))
    # 가운데: 10칸 막대
    for j in range(10 if sid != 'fr0' else 0):
        x = 68 + j * 11
        on = j < steps
        pop = on and j == steps - 1 and u < 0.3 and idx > 1
        col = ORG if on else hx('262b44')
        rect(img, x, y0 + 2 - (2 if pop else 0), x + 9, y0 + 12, INKC)
        rect(img, x + 1, y0 + 3 - (2 if pop else 0), x + 8, y0 + 11, hx('fee761') if pop else col)
    # 오른쪽: 화면 속 회전수(구르며 바뀜)
    if sid == 'fr0':
        k = min(1.0, t / 1.7); v = RPM * (1 - (1 - k) ** 3)
    else:
        v1 = RPM / r; v0 = RPM / prev_r
        k = min(1.0, u / 0.3); v = math.exp(math.log(max(v0, 0.01)) * (1 - k) + math.log(v1) * k)
    roll = 0 if u >= 0.3 else int(3 * math.sin(math.pi * min(1, u / 0.3)))
    if sid != 'fr0':
        ntext(img, fmt_rpm(v), 236, y0 + 1 - roll, hx('fee761'), right=True)
        ntext(img, 'rpm', 239, y0 + 1, hx('c0cbdc'), bold=False)
    else:   # 첫 마디: 큰 회전수 세기(0 → 1,400, 처음 1.7초)
        rect(img, 182, y0 - 8, 266, y0 + 20, hx('0e1222'), 0.9)
        ntext(img, f'{int(v):,}', 232, y0 - 6, ORG, size=22, right=True)
        ntext(img, 'rpm', 235, y0 + 3, hx('fee761'))
    # 왼쪽: 속도 칩(바뀌는 박에 '2배 빨리!' 0.35초)
    if idx >= 2 and u < 0.35:
        txt = '2배 빨리!' if r > 1 else '실제 속도!'
        w = glyph(txt, 11, True)[2]
        rect(img, 6, y0 - 1, 6 + w + 8, y0 + 15, INKC); rect(img, 7, y0, 6 + w + 7, y0 + 14, ORG)
        ntext(img, txt, 10, y0 + 1, WHT, outline=False)
    elif idx == 1 and u < 0.35:
        rect(img, 6, y0 - 1, 70, y0 + 15, INKC); rect(img, 7, y0, 69, y0 + 14, hx('124e89'))
        ntext(img, '확 느리게!', 11, y0 + 1, WHT, outline=False)
    else:
        txt = '실제' if r == 1 else f'1/{r}'
        ntext(img, txt, 10, y0 + 1, ORG if r == 1 else hx('86c8f0'))
    # 장 답(빨강 한 줄): 장 둘째 마디부터
    ch = info['ch']; ans = CH[ch]['ans']
    if ans:
        first = min(i for i, p in enumerate(PLAN) if p[2] == ch)
        if idx > first:
            ntext(img, ans, 135, y0 + 22, hx('ff5a4a'), center=True)

# ---------------- 그리기 ----------------
def P2(cam, p): return proj(cam, p)[0]
def draw3(cx):
    sid = cx.seg['key']; info = INFO[sid]; r = info['r']; ch = info['ch']
    t = cx.t; s = cx.mt; th = 2 * math.pi * s; u = cx.u
    shot = 'A'
    revpf = 1.0 / (30 * REAL_PERIOD * r)
    blur = revpf > 0.08
    # 통 흔들림(과장): 드럼 위상에 맞춰 원을 그림. 실제 속도에선 프레임마다 위상이 크게 바뀌어 떨림으로 보임
    amp = {4: 0.06, 5: 0.03}.get(ch, 0.012 if r == 1 else 0.02)
    wx, wy = amp * math.cos(th + 0.6), amp * math.sin(th + 0.6) * 0.7
    cam = cam_for(cx, t)
    ppu = 240.0 / cam.ortho
    ms = cached(('stage', shot), lambda: stage(shot)) + cached(('cab', shot), lambda: cabinet(shot))
    ms = ms + tub_meshes(shot, wx, wy) + drum_meshes(shot, th, wx, wy, blur) + damper_meshes(shot, wx, wy) + pump_meshes(shot, wx, wy)
    ms += water_meshes(shot, wx, wy, 1.0 if ch == 5 else 0.3)
    fr = render(ms, cam, M, bg=BG)
    img = fr.col
    # 콘크리트 단면: 자갈 알갱이 점(월드 위치 기준이라 움직여도 붙어 있음)
    cm = fr.oid == 204
    if cm.any():
        q = np.floor(fr.P[cm] * 14)
        n = np.sin(q[:, 0] * 12.99 + q[:, 1] * 78.23 + q[:, 2] * 37.7) * 43758.5
        n = n - np.floor(n)
        c_ = img[cm]
        c_[n > 0.86] = hx('57525a'); c_[n < 0.07] = hx('d8d0c4')
        img[cm] = c_
    # 스프링(3D 나선 선)
    for (pa, pb) in spring_ends(s, wx, wy):
        n = 140; tt = np.linspace(0, 1, n); ax_ = pb - pa; L = np.linalg.norm(ax_); u_ = ax_ / L
        v1 = np.cross(u_, [0, 0, 1.0]); v1 /= np.linalg.norm(v1); v2 = np.cross(u_, v1)
        ang = tt * 2 * math.pi * 12
        coil = (pa[None] + u_[None] * (0.15 + (L - 0.3) * tt)[:, None]) + 0.13 * (np.cos(ang)[:, None] * v1 + np.sin(ang)[:, None] * v2)
        line3(fr, pa, pa + u_ * 0.15, hx('c0cbdc')); line3(fr, pb - u_ * 0.15, pb, hx('c0cbdc'))
        for i in range(n - 1):
            line3(fr, coil[i], coil[i + 1], hx('e4e9f2') if math.cos(ang[i]) > 0 else hx('5a6988'))
    bs = cx.beat_since; kb = bs / 0.22
    C0 = P2(cam, (wx, YC + wy, ZC))
    if ch in (1, 2) and ppu > 110 and not blur: hole_wall(img, cam, th, wx, wy, ppu)
    if ch in (1, 2) and ppu > 60: drops(fr, cam, s, wx, wy, ppu, blur)
    if ch in (1, 2): cloth_water(fr, cam, s, th, wx, wy, ppu)
    if blur and ppu < 60:   # 빠르게 도는 표시: 드럼 둘레 흰 호
        rx = RD * ppu * 1.05; ry = rx * math.cos(math.radians(14.4775))
        for j in range(3):
            a0 = -t * 9.0 + j * 2 * math.pi / 3
            pts = arc2(img, C0[0], C0[1], rx, ry, a0, a0 + 0.9, WHT)
            arrow2(img, pts[-2][0], pts[-2][1], pts[-1][0], pts[-1][1], WHT, 4)
    if ch == 1:
        hp = P2(cam, ring_pt(HOLE_A, RD)); tw_ = P2(cam, ring_pt(HOLE_A + 8, RT_IN))
        if sid == 'fr1':
            callout(img, '구멍 지름 5mm', hp[0], hp[1], 78, 352, u - 2 * BEAT)
        else:
            callout(img, '구멍 지름 5mm', hp[0], hp[1], 78, 352, 1.0)
            callout(img, '바깥 통 벽', tw_[0], tw_[1], 200, 196, u - 2.6 * BEAT)
        if bs < 0.22: star(img, hp[0], hp[1], kb)
    if ch == 2:
        for j, a in enumerate((-80, -50, -20)):
            a_ = math.radians(a); push = 3 if bs < 0.12 else 0
            p0 = P2(cam, (wx + 1.95 * math.cos(a_), YC + wy + 1.95 * math.sin(a_), ZC + 0.01))
            p1 = P2(cam, (wx + 2.40 * math.cos(a_), YC + wy + 2.40 * math.sin(a_), ZC + 0.01))
            for o, cc in ((1, INKC), (0, ORG)):
                arrow2(img, p0[0] + o, p0[1] + o, p1[0] + o + push * math.cos(a_), p1[1] + o - push * math.sin(a_), cc, 5, 3)
        lp = P2(cam, ring_pt(-50, 2.3))
        if sid == 'fr3':
            callout(img, '빨래', lp[0], lp[1], 64, 206, u - 0.5 * BEAT)
            if u > 3 * BEAT:
                gk = min(1, (u - 3 * BEAT) / 0.3)
                rect(img, 160, 344, 262, 368, INKC); rect(img, 161, 345, 261, 367, ORG)
                ntext(img, f'{G_FORCE * gk:,.0f} G', 211, 350, WHT, center=True, outline=False)
        else:
            dp = P2(cam, ring_pt(-28, RD))
            callout(img, '빨래', lp[0], lp[1], 64, 206, 1.0)
            callout(img, '드럼 벽', dp[0], dp[1], 208, 212, u - 0.5 * BEAT)
            if u > 3 * BEAT:
                rect(img, 150, 344, 262, 368, INKC); rect(img, 151, 345, 261, 367, hx('124e89'))
                ntext(img, f'시속 {RIM_KMH:,.0f}km', 206, 350, WHT, center=True, outline=False)
        if bs < 0.22: star(img, lp[0], lp[1], kb)
    if ch == 3:
        am = math.radians(-25)
        mp = P2(cam, (wx + 1.36 * math.cos(am), YC + wy + 1.36 * math.sin(am), -2.45))
        aa = math.pi / 2 + th + 2 * math.pi / 3 * 2
        spp = P2(cam, (wx + 1.3 * math.cos(aa), YC + wy + 1.3 * math.sin(aa), ZB - 0.1))
        shp = P2(cam, (wx + 0.25, YC + wy, -2.2))
        stp = P2(cam, (wx + 0.95 * math.cos(-1.2), YC + wy + 0.95 * math.sin(-1.2), -2.38))
        if sid == 'fr5':
            callout(img, '세 갈래 받침', spp[0], spp[1], 70, 196, u - 1 * BEAT)
            callout(img, '축 + 베어링', shp[0], shp[1], 200, 360, u - 2 * BEAT)
        else:
            callout(img, '자석 회전자', mp[0], mp[1], 205, 196, u - 1 * BEAT)
            callout(img, '코일(고정자)', stp[0], stp[1], 80, 362, u - 2 * BEAT)
        if bs < 0.22: star(img, mp[0], mp[1], kb)
        rx = 1.62 * ppu; ry = rx * 0.97
        pts = arc2(img, C0[0], C0[1], rx, ry, th + 0.4, th + 1.9, hx('fee761'))
        arrow2(img, pts[-2][0], pts[-2][1], pts[-1][0], pts[-1][1], hx('fee761'), 5)
    if ch == 4:
        cp = P2(cam, (0.3, YC + wy + 3.0, ZC)); spr = P2(cam, (2.45, 7.25, -1.2)); dpp = P2(cam, (1.45 + wx * 0.5, 1.35, 0.0))
        if sid == 'fr7':
            callout(img, '콘크리트 25kg', cp[0], cp[1], 66, 196, u - 1 * BEAT)
            callout(img, '스프링', spr[0], spr[1], 222, 196, u - 2.5 * BEAT)
            if bs < 0.25: star(img, cp[0], cp[1], bs / 0.25, ORG, 3, 14)
        else:
            callout(img, '콘크리트 25kg', cp[0], cp[1], 66, 196, 1.0)
            callout(img, '마찰 댐퍼', dpp[0], dpp[1], 214, 378, u - 0.8 * BEAT)
            if bs < 0.22: star(img, dpp[0], dpp[1], kb)
        # 흔들림 표시(통 왼쪽 옆, 통과 같이 움직임)
        sx_ = P2(cam, (-RT_OUT - 0.25 + wx, YC + wy, ZC))
        for o, cc in ((1, INKC), (0, hx('fee761'))):
            arrow2(img, sx_[0] + o, sx_[1] + o, sx_[0] + o, sx_[1] - 10 + o, cc, 3)
            arrow2(img, sx_[0] + o, sx_[1] + o, sx_[0] + o, sx_[1] + 10 + o, cc, 3)
    if ch == 5:
        yo = YC + wy - math.sqrt(RT_OUT ** 2 - 0.81)
        path = [(-0.6, YC + wy - RT_IN + 0.06, ZC), (0.9, yo + 0.05, ZC), (0.9, 1.6, ZC), (PUMP[0] - 0.25, PUMP[1] + 0.3, ZC),
                (PUMP[0] + 0.45, PUMP[1], ZC), (2.7, PUMP[1], ZC)]
        S = proj(cam, path)
        for i in range(len(S) - 1):
            chevrons(img, S[i][0], S[i][1], S[i + 1][0], S[i + 1][1], t * 1.6, hx('2ce8f5'), gap=8, size=3)
        pp = P2(cam, (PUMP[0], PUMP[1] + 0.3, PUMP[2])); wp = P2(cam, (-0.3, YC + wy - RT_IN + 0.06, ZC))
        if sid == 'fr9':
            callout(img, '모인 물', wp[0], wp[1], 70, 210, u - 2 * BEAT)
            callout(img, '배수 펌프', pp[0], pp[1], 205, 350, u - 3 * BEAT)
        else:
            callout(img, '배수 펌프', pp[0], pp[1], 205, 350, 1.0)
        if bs < 0.22: star(img, pp[0], pp[1], kb)
    if ch in (0, 6) and sid != 'fr13' and bs < 0.18:
        for a in (30, 150, 270):
            p = P2(cam, (wx + 1.9 * math.cos(math.radians(a) + th), YC + wy + 1.9 * math.sin(math.radians(a) + th), ZC))
            star(img, p[0], p[1], bs / 0.18, r1=7)
    # 끝판 요소(첫 화면에도 흐리게): '구독 + 댓글' 알약
    if sid in ('fr0', 'fr11', 'fr12', 'fr13'):
        last = sid == 'fr13' and u < 3 * BEAT
        al = 1.0 if last else 0.22; y_ = 258 if last else 414
        w = glyph('구독 + 댓글', 11, True)[2]
        rect(img, 135 - w / 2 - 9, y_ - 3, 135 + w / 2 + 9, y_ + 15, INKC, al)
        rect(img, 135 - w / 2 - 8, y_ - 2, 135 + w / 2 + 8, y_ + 14, ORG, al)
        ntext(img, '구독 + 댓글', 135, y_, WHT, center=True, outline=False, alpha=al)
        if last: ntext(img, '댓글에 "다음" 남기면 출처', 135, 276, WHT, center=True)
    hud(img, cx, sid, t)
    return img
