"""엔진 편(2세대, 3D 도트). 직렬 4기통 DOHC 절개도. 실제 비율: 보어 86mm, 행정 86mm, 커넥팅로드 145mm(단위 0.1m=1).
시간 구조와 자막은 1세대 ep_engine과 같고(비트 스레드 132bpm 15마디), 그림만 새로."""
import numpy as np, math, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pix3d import *
from lab3d import *

ENGINE3 = True

# ---------- 쇼츠 화면 배치: 샷을 화면에서 px칸 위로(음수면 아래로) 평행 이동 ----------
def lift_shot(sh, px, H=480):
    """(eye, target, fov) 샷을 카메라 위쪽 방향으로 옮겨 그림이 화면에서 px칸 올라가게(정사영 도트 배율 기준)."""
    if not px: return sh
    e = np.asarray(sh[0], float); tg = np.asarray(sh[1], float); fv = sh[2]
    d = e - tg; dist = np.linalg.norm(d); f = -d / dist
    r = np.cross(f, (0.0, 1.0, 0.0)); r /= np.linalg.norm(r); up = np.cross(r, f)
    ortho = dist * math.tan(math.radians(fv) / 2); ppu = round((H / 2) / ortho * 2) / 2
    w = px / ppu
    return (tuple(e - up * w), tuple(tg - up * w), fv)
REAL_PERIOD = 2 * 60 / 2000
CYCLE_BEATS = 4
TAGC = {'흡입': (40, 120, 220), '압축': (110, 90, 200), '폭발': (220, 40, 60), '배기': (120, 110, 130)}
def stage_tags(n):
    out = []; names = [('1 흡입|INTAKE', '흡입'), ('2 압축|COMPRESS', '압축'), ('3 폭발|POWER', '폭발'), ('4 배기|EXHAUST', '배기')]
    for k in range(n):
        lab_, key = names[k % 4]; out.append((2 * k, 2 * k + 2, lab_, TAGC[key]))
    return out
SEGMENTS = [
    dict(id='real', bars=1, label='실제 속도', sub='2,000rpm · 4기통',
         caps=[(0, '자동차 엔진은', '1초에 67번 쾅!', '67 bangs a second')]),
    dict(id='slow', bars=6, slow=2, sub='2,000rpm을 느리게 · 1번 실린더',
         caps=[(0, '밸브 열리고 내려가며', '공기+연료를 빨아들임', 'Intake'), (2, '피스톤이 올라가며', '꽉 눌러 압축', 'Compression'),
               (4, '점화플러그 불꽃!', '쾅, 피스톤을 민다', 'Power: the bang'), (6, '다시 올라가며', '탄 가스를 밀어냄', 'Exhaust'),
               (8, '네 박자가 한 세트,', '크랭크는 두 바퀴', '4 strokes = 2 turns'), (16, '밸브는 캠축이 눌러', '제때 열고 닫는다', 'Cams time the valves')],
         tags=stage_tags(12)),
    dict(id='crank', bars=4, slow=2, sub='크랭크축 확대',
         caps=[(0, '위아래 움직임을', '크랭크가 회전으로', 'Up-down to round'), (8, '반전! 힘은 4번 중 1번', '나머지는 관성으로', '1 power stroke in 4')],
         tags=stage_tags(8)),
    dict(id='four', bars=4, slow=1, sub='실린더 4개 · 1-3-4-2 순서',
         caps=[(0, '4기통은 박자마다', '하나씩 차례로 쾅', 'Firing order 1-3-4-2'), (8, '쉬지 않고 번갈아', '힘이 끊기지 않는다', 'Smooth, steady power')]),
]
SFX = {'real': [(0.0, 'buzz', 0.8), (0.25, 'buzz', 0.6), (0.5, 'buzz', 0.8), (0.75, 'buzz', 0.6)],
       'slow': [(0.0, 'whoosh', 0.6), (0.25, 'click', 0.4), (0.5, 'hit', 0.55), (0.75, 'hiss', 0.6)],
       'crank': [(0.0, 'whoosh', 0.4), (0.25, 'click', 0.35), (0.5, 'hit', 0.5), (0.75, 'hiss', 0.5)],
       'four': [(0.0, 'hit', 0.45), (0.25, 'hit', 0.45), (0.5, 'hit', 0.45), (0.75, 'hit', 0.45)]}

# ---------- 치수 ----------
Y0 = 1.55                       # 크랭크축 높이(바닥에서)
BR, CR, RL = 0.43, 0.43, 1.45   # 보어 반지름, 크랭크 반지름, 로드 길이
CH = 0.30                       # 핀에서 피스톤 윗면까지
DECK = Y0 + 2.30                # 헤드 아랫면
XS = [-1.44, -0.48, 0.48, 1.44] # 1~4번 실린더
OFF = {0: 0.0, 1: 0.75, 2: 0.25, 3: 0.5}  # 점화 순서 1-3-4-2 → 각 실린더 위상 지연(사이클)
BX0, BX1, BZ = -2.1, 2.1, 0.75
HTOP = DECK + 1.12; CTOP = DECK + 1.66
VTILT = math.radians(20); VZ = 0.2

def pin_y(theta):
    return Y0 + CR * math.cos(theta) + math.sqrt(RL ** 2 - (CR * math.sin(theta)) ** 2)

def lift(ph, kind):
    """밸브 들림 0~1. 흡입 0~0.27, 배기 0.73~1.0(약간 겹침)."""
    if kind == 'in': a, b = -0.02, 0.27
    else: a, b = 0.73, 1.02
    p = ph if not (kind == 'in' and ph > 0.9) else ph - 1
    if kind == 'ex' and ph < 0.1: p = ph + 1
    if a <= p <= b: return math.sin(math.pi * (p - a) / (b - a)) ** 1.5
    return 0.0

# ---------- 고정 부품 ----------
def section_x(xc):
    """x=xc 단면(블록·헤드·캠커버). 손으로 그린 절개도처럼 평평한 단면 + 물길 구멍."""
    ms = []
    d = 0.015
    def piece(poly, mat='cut', dz=0.0):
        m = extrude(poly, d, mat, oid=300, pattern=hatch if mat == 'cut' else None)
        # extrude는 xy평면 → x축 단면으로 돌림: (z, y) 평면에 놓기
        return m.xf(chain(T(xc - d / 2 - dz, 0, 0), Ry(-math.pi / 2)))
    yb, yd = Y0 - 0.25, DECK
    for s in (-1, 1):
        poly = [(BZ, yb), (0.62, yb), (0.62, Y0 + 1.15), (BR + 0.02, Y0 + 1.15), (BR + 0.02, yd), (BZ, yd)]
        poly = [(s * z, y) for (z, y) in poly]
        if s < 0: poly = poly[::-1]
        ms.append(piece(poly))
        # 물길(냉각수) 구멍
        jz = s * 0.62
        ms.append(box(0.012, 0.6, 0.07, 'cut2', oid=301).xf(T(xc - 0.02, Y0 + 1.75, jz)))
    # 헤드 단면: 연소실 지붕(펜트루프), 흡·배기 포트
    hy0, hy1 = DECK, HTOP
    left = [(-BZ, hy0), (-BR - 0.02, hy0), (-0.28, hy0 + 0.10), (-0.42, hy0 + 0.22), (-BZ, hy0 + 0.22)]
    ms.append(piece(left[::-1]))
    upl = [(-BZ, hy0 + 0.40), (-0.36, hy0 + 0.40), (-0.12, hy0 + 0.20), (-0.06, hy1), (-BZ, hy1)]
    ms.append(piece(upl[::-1]))
    right = [(BR + 0.02, hy0), (BZ, hy0), (BZ, hy0 + 0.22), (0.42, hy0 + 0.22), (0.28, hy0 + 0.10)]
    ms.append(piece(right))
    upr = [(0.12, hy0 + 0.20), (0.36, hy0 + 0.40), (BZ, hy0 + 0.40), (BZ, hy1), (0.06, hy1)]
    ms.append(piece(upr))
    # 캠커버 단면(얇은 껍데기)
    cv = [(-BZ, hy1), (-BZ + 0.07, hy1), (-BZ + 0.07, CTOP - 0.07), (BZ - 0.07, CTOP - 0.07), (BZ - 0.07, hy1), (BZ, hy1), (BZ, CTOP), (-BZ, CTOP)]
    ms.append(piece(cv, 'cut'))
    # 오일팬 단면
    pan = [(-0.7, Y0 - 0.25), (-0.64, Y0 - 0.25), (-0.6, Y0 - 0.85), (0.6, Y0 - 0.85), (0.64, Y0 - 0.25), (0.7, Y0 - 0.25), (0.66, Y0 - 0.91), (-0.66, Y0 - 0.91)]
    ms.append(piece(pan[::-1]))
    oil = [(-0.6, Y0 - 0.85), (0.6, Y0 - 0.85), (0.6, Y0 - 0.66), (-0.6, Y0 - 0.66)]
    ms.append(piece(oil, 'oil', dz=-0.004))
    return ms

def section_z():
    """z=0 긴 단면(4기통 화면)."""
    ms = []; d = 0.015
    def piece(poly, mat='cut', zz=0.0):
        return extrude(poly, d, mat, oid=310, pattern=hatch if mat == 'cut' else None).xf(T(0, 0, -d / 2 + zz))
    yb, yd = Y0 - 0.25, DECK
    xs = [BX0] + sum([[x - BR - 0.02, x + BR + 0.02] for x in XS], []) + [BX1]
    for k in range(5):
        a, b = xs[2 * k], xs[2 * k + 1]
        ms.append(piece([(a, Y0 + 1.15), (b, Y0 + 1.15), (b, yd), (a, yd)]))
    for x in (-1.92, -0.96, 0.0, 0.96, 1.92):
        w = 0.07 if abs(x) < 1.9 else 0.18
        x0, x1 = (x - w, x + w) if abs(x) < 1.9 else ((BX0, BX0 + 0.18) if x < 0 else (BX1 - 0.18, BX1))
        ms.append(piece([(x0, yb), (x1, yb), (x1, Y0 - 0.22), (x0, Y0 - 0.22)]))
        ms.append(piece([(x0, Y0 + 0.22), (x1, Y0 + 0.22), (x1, Y0 + 1.15), (x0, Y0 + 1.15)]))
    hy0, hy1 = DECK, HTOP
    # 헤드·커버는 더 깊이(z=-0.45) 잘라 흡기 밸브·캠이 보이게(계단식 절개)
    ms.append(piece([(BX0, hy0), (BX1, hy0), (BX1, hy0 + 0.12), (BX0, hy0 + 0.12)], zz=-0.45))
    ms.append(piece([(BX0, hy1 - 0.08), (BX1, hy1 - 0.08), (BX1, hy1), (BX0, hy1)], zz=-0.45))
    ms.append(piece([(BX0, hy0), (BX0 + 0.12, hy0), (BX0 + 0.12, CTOP), (BX0, CTOP)], zz=-0.45))
    ms.append(piece([(BX1 - 0.12, hy0), (BX1, hy0), (BX1, CTOP), (BX1 - 0.12, CTOP)], zz=-0.45))
    ms.append(piece([(BX0, CTOP - 0.07), (BX1, CTOP - 0.07), (BX1, CTOP), (BX0, CTOP)], zz=-0.45))
    # 데크(블록 윗면) 단면: 연소실 지붕
    for x in XS:
        ms.append(piece([(x - BR, hy0), (x + BR, hy0), (x + 0.06, hy0 + 0.12), (x - 0.06, hy0 + 0.12)], 'cut2', zz=-0.02))
    ms.append(piece([(BX0 + 0.1, Y0 - 0.25), (BX1 - 0.1, Y0 - 0.25), (BX1 - 0.16, Y0 - 0.91), (BX0 + 0.16, Y0 - 0.91)][::-1]))
    ms.append(extrude([(BX0 + 0.2, Y0 - 0.85), (BX1 - 0.2, Y0 - 0.85), (BX1 - 0.2, Y0 - 0.66), (BX0 + 0.2, Y0 - 0.66)], d, 'oil', oid=311).xf(T(0, 0, -d / 2 - 0.004)))
    return ms

def shell(clip, cliph=None):
    """블록·헤드·커버·오일팬 바깥 껍데기(잘린 쪽은 안 보이게)."""
    cliph = clip if cliph is None else cliph
    ms = []
    ms.append(box(BX1 - BX0, DECK - (Y0 - 0.25), 2 * BZ, 'alu', clip=clip, cap='dark', oid=1).xf(T(0, (DECK + Y0 - 0.25) / 2, 0)))
    ms.append(box(BX1 - BX0 + 0.04, HTOP - DECK, 2 * BZ + 0.04, 'alu2', clip=cliph, cap='dark', oid=2).xf(T(0, (HTOP + DECK) / 2, 0)))
    ms.append(box(BX1 - BX0 - 0.1, CTOP - HTOP, 2 * BZ - 0.1, 'black', clip=cliph, cap='dark', oid=3).xf(T(0, (CTOP + HTOP) / 2, 0)))
    ms.append(box(BX1 - BX0 - 0.2, 0.66, 1.4, 'alu', clip=clip, cap='dark', oid=4).xf(T(0, Y0 - 0.58, 0)))
    # 갈비(보강 리브)와 볼트
    for x in np.linspace(BX0 + 0.3, BX1 - 0.3, 6):
        ms.append(box(0.06, 1.6, 0.05, 'alu', clip=clip, oid=5).xf(T(x, Y0 + 0.6, BZ + 0.02)))
        ms.append(cyl(0.045, 0.05, 6, 'steel', clip=cliph, oid=6).xf(chain(T(x, HTOP - 0.08, BZ + 0.03), Rx(math.pi / 2))))
    # 실린더 라이너(보어 안쪽 면)
    for x in XS:
        ms.append(tube(BR + 0.03, BR, DECK - (Y0 + 1.15), 28, 'steel', y0=Y0 + 1.15, clip=clip, cap='cut', oid=7).xf(T(x, 0, 0)))
    # 흡기 다기관(뒤쪽 -z), 배기 다기관(앞 +z)
    for x in XS:
        ms.append(cyl(0.12, 0.7, 12, 'alu', clip=clip, oid=8).xf(chain(T(x, DECK + 0.68, -BZ - 0.36), Rx(-math.pi / 2 + 0.7))))
        ms.append(cyl(0.11, 0.7, 12, 'iron', clip=clip, oid=9).xf(chain(T(x, DECK + 0.28, BZ + 0.3), Rx(math.pi / 2 + 0.6))))
    ms.append(cyl(0.2, 4.1, 16, 'alu', clip=clip, oid=8).xf(chain(T(0, DECK + 0.95, -BZ - 0.78), Rz(math.pi / 2))))
    ms.append(cyl(0.14, 3.6, 12, 'iron', clip=clip, oid=9).xf(chain(T(0.2, DECK - 0.05, BZ + 0.55), Rz(math.pi / 2))))
    return ms

def stand():
    ms = []
    for x in (-1.6, 1.6):
        ms.append(box(0.16, Y0 - 0.9, 0.16, 'red', oid=60).xf(T(x, (Y0 - 0.9) / 2, 0)))
        ms.append(box(0.18, 0.12, 2.0, 'red', oid=61).xf(T(x, 0.06, 0)))
        for z in (-0.9, 0.9):
            ms.append(cyl(0.1, 0.08, 10, 'black', oid=62).xf(chain(T(x, 0.08, z), Rz(math.pi / 2))))
    ms.append(box(3.4, 0.14, 0.16, 'red', oid=60).xf(T(0, Y0 - 0.95, 0)))
    return ms

# ---------- 움직이는 부품 ----------
def web_poly():
    pts = []
    for a in np.linspace(math.radians(200), math.radians(340), 9):
        pts.append((0.55 * math.cos(a), 0.55 * math.sin(a)))
    pts += [(0.2, 0.0), (0.2, CR), (0.0, CR + 0.2), (-0.2, CR)][::1]
    pts = [(0.2, CR + 0.05)] + [(0.08, CR + 0.2), (-0.08, CR + 0.2), (-0.2, CR + 0.05)]
    arc = [(0.56 * math.cos(a), 0.56 * math.sin(a)) for a in np.linspace(math.radians(200), math.radians(340), 9)]
    return arc + [(0.2, CR + 0.05), (0.08, CR + 0.2), (-0.08, CR + 0.2), (-0.2, CR + 0.05)]

WEB = web_poly()
def rod_poly(L):
    pts = []
    for a in np.linspace(math.pi, 2 * math.pi, 9): pts.append((0.26 * math.cos(a), 0.26 * math.sin(a)))
    pts += [(0.26, 0.0), (0.12, 0.3), (0.075, L - 0.16)]
    for a in np.linspace(-0.3, math.pi + 0.3, 9): pts.append((0.13 * math.cos(a), L + 0.13 * math.sin(a)))
    pts += [(-0.075, L - 0.16), (-0.12, 0.3), (-0.26, 0.0)]
    return pts
ROD = rod_poly(RL)
PISTON = [(0.0, -0.32), (0.40, -0.32), (0.41, -0.05), (0.425, -0.04), (0.425, 0.02), (0.41, 0.03), (0.425, 0.05), (0.425, 0.10),
          (0.41, 0.11), (0.425, 0.13), (0.425, CH - 0.02), (0.40, CH), (0.0, CH + 0.01)]
VALVE = [(0.0, 0.0), (0.15, 0.0), (0.15, 0.025), (0.05, 0.08), (0.03, 0.14), (0.03, 0.95), (0.0, 0.95)]
CAM = [(0.12 * math.cos(a) + (0.10 * max(0, math.cos(a)) ** 3) * math.cos(a), 0.12 * math.sin(a) + (0.10 * max(0, math.cos(a)) ** 3) * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 28, endpoint=False)]

def moving(ph1, mt, clip_mov=None):
    """ph1: 1번 실린더 사이클 위상. 크랭크각 = 4π·위상."""
    ms = []
    th1 = 4 * math.pi * ph1
    # 크랭크축(1번 기준 각도, 2·3번 핀 180도)
    ms.append(cyl(0.19, BX1 - BX0 + 0.6, 16, 'steel', oid=20).xf(chain(T(0, Y0, 0), Rz(math.pi / 2), Ry(th1))))
    for k, x in enumerate(XS):
        thk = th1 + (math.pi if k in (1, 2) else 0)
        for dx in (-0.27, 0.27):
            ms.append(extrude(WEB, 0.12, 'steel', oid=21).xf(chain(T(x + dx, Y0, 0), Ry(math.pi / 2), Rz(thk))))
        px, py = CR * math.sin(thk), CR * math.cos(thk)
        ms.append(cyl(0.17, 0.44, 12, 'steel', oid=22).xf(chain(T(x, Y0 + py, -px), Rz(math.pi / 2))))
    # 플라이휠(4번 쪽 끝), 타이밍 기어
    fw = cyl(0.95, 0.12, 40, 'steel', oid=23).xf(chain(T(BX1 + 0.4, Y0, 0), Rz(math.pi / 2)))
    ms.append(fw)
    ms.append(cyl(0.22, 0.1, 18, 'brass', oid=24).xf(chain(T(BX1 + 0.18, Y0, 0), Rz(math.pi / 2))))
    for k, x in enumerate(XS):
        phk = (ph1 - OFF[k]) % 1.0; thk = 4 * math.pi * phk
        yp = pin_y(thk); s = CR * math.sin(thk); cy = CR * math.cos(thk)
        # 로드: 크랭크핀(z=-s, y=Y0+cy) → 피스톤핀(z=0, y=yp)
        ang = math.atan2(s, yp - (Y0 + cy))   # z 방향 기울기
        ms.append(extrude(ROD, 0.15, 'alu2', oid=30 + k, clip=clip_mov).copy(bold=True).xf(chain(T(x, Y0 + cy, -s), Ry(math.pi / 2), Rz(-ang))))
        ms.append(lathe(PISTON, 28, 'alu2', oid=40 + k, clip=clip_mov, cap='cut').copy(bold=True).xf(T(x, yp, 0)))
        ms.append(cyl(0.09, 0.62, 10, 'steel', oid=50 + k, clip=clip_mov).xf(chain(T(x, yp, 0), Rz(math.pi / 2))))
    return ms

def valvetrain(ph1, mode):
    ms = []
    for k, x in enumerate(XS):
        if mode == 'x' and k != 0: continue
        phk = (ph1 - OFF[k]) % 1.0
        for kind, zs in (('in', -1), ('ex', 1)):
            L = lift(phk, kind) * 0.09
            tilt = zs * VTILT
            base = np.array([0, DECK + 0.14, zs * 0.26])
            dirv = np.array([0, math.cos(tilt), zs * math.sin(tilt)])
            pos = base - dirv * L
            cl = None if (mode == 'x' or kind == 'in') else CLIPZ
            mat = 'steel' if kind == 'ex' else 'alu2'
            DXS = (-0.005,) if mode == 'x' else (-0.17, 0.17)
            for dx in DXS:
                ms.append(lathe(VALVE, 12, mat, oid=70 + k, clip=cl).xf(chain(T(x + dx, *pos[1:]) if False else T(x + dx, pos[1], pos[2]), Rx(tilt))))
                # 리테이너(스프링 위 받침)
                top = pos + dirv * 0.72
                ms.append(cyl(0.07, 0.03, 10, 'steel', oid=72, clip=cl).xf(chain(T(x + dx, top[1], top[2]), Rx(tilt))))
                tb = pos + dirv * 0.95
                ms.append(cyl(0.13, 0.15, 14, 'alu2', y0=0.0, oid=73, clip=cl).xf(chain(T(x + dx, tb[1], tb[2]), Rx(tilt))))
            # 캠: 캠축은 크랭크 절반 속도. 로브가 아래(밸브 쪽)를 볼 때 최대 들림.
            peak = 0.125 if kind == 'in' else 0.875
            camang = -2 * math.pi * (phk - peak) / 1.0 * 0.5 * 2
            cpos = base + dirv * (0.95 + 0.15 + 0.12)
            for dx in DXS:
                ms.append(extrude(CAM, 0.1, 'steel', oid=74, clip=cl).xf(chain(T(x + dx, cpos[1], cpos[2]), Ry(math.pi / 2), Rz(tilt), Rz(math.pi / 2 + math.pi + camang))))
    for zs in (-1, 1):
        tilt = zs * VTILT
        base = np.array([0, DECK + 0.14, zs * 0.26]); dirv = np.array([0, math.cos(tilt), zs * math.sin(tilt)])
        cpos = base + dirv * 1.22
        ms.append(cyl(0.05, BX1 - BX0 + 0.3, 8, 'steel', oid=75, clip=CLIPX if mode == 'x' else (CLIPZ if zs > 0 else None)).xf(chain(T(0, cpos[1], cpos[2]), Rz(math.pi / 2))))
    # 점화플러그
    for k, x in enumerate(XS):
        ms.append(cyl(0.045, 0.12, 8, 'steel', oid=80).xf(T(x, DECK + 0.2, 0)))
        ms.append(cyl(0.07, 0.12, 6, 'steel', oid=81).xf(T(x, DECK + 0.36, 0)))
        ms.append(cyl(0.05, 0.36, 10, 'white', oid=82).xf(T(x, DECK + 0.6, 0)))
        ms.append(cyl(0.065, 0.22, 10, 'black', oid=83).xf(T(x, HTOP + 0.15, 0)))
    return ms

def springs(fr, ph1, clip_x=None, only=None):
    """밸브 스프링: 3D 나선을 선으로."""
    for k, x in enumerate(XS):
        if only is not None and k not in only: continue
        phk = (ph1 - OFF[k]) % 1.0
        for kind, zs in (('in', -1), ('ex', 1)):
            L = lift(phk, kind) * 0.09
            tilt = zs * VTILT
            base = np.array([0, DECK + 0.14, zs * 0.26]); dirv = np.array([0, math.cos(tilt), zs * math.sin(tilt)])
            side = np.array([0, -math.sin(tilt) * zs * 0 + (-zs * math.sin(tilt)), math.cos(tilt)]) * 0 + np.cross(dirv, [1, 0, 0])
            for dx in ((-0.005,) if clip_x is not None else (-0.17, 0.17)):
                if clip_x is None and kind == 'ex': continue
                a = base + dirv * 0.42; b = base + dirv * (0.72) - dirv * L
                n = 60; tt = np.linspace(0, 1, n); ang = tt * 2 * math.pi * 6
                Pp = (a[None] * (1 - tt[:, None]) + b[None] * tt[:, None]) + 0.065 * (np.cos(ang)[:, None] * np.array([1, 0, 0]) + np.sin(ang)[:, None] * side[None])
                Pp[:, 0] += x + dx
                col = np.where((np.cos(ang) > 0)[:, None], hx('34b49a'), hx('146056'))
                for i in range(len(Pp) - 1):
                    line3(fr, Pp[i], Pp[i + 1], col[i])

def gas_dots(fr, ph1, mode):
    """흡입·압축·배기 때 연소실 안 알갱이(연료+공기는 파랑·초록, 배기는 회색)."""
    N = 36
    i = np.arange(N)
    for k, x in enumerate(XS):
        if mode == 'x' and k != 0: continue
        phk = (ph1 - OFF[k]) % 1.0
        if 0.5 <= phk < 0.75: continue
        thk = 4 * math.pi * phk
        crown = pin_y(thk) + CH + 0.02; top = DECK + 0.1
        if phk < 0.25: n = int(N * phk / 0.25) + 8; cols = [hx('4e92e6'), hx('44aa52'), hx('9ba6bc')]
        elif phk < 0.5: n = N; cols = [hx('4e92e6'), hx('44aa52'), hx('9ba6bc')]
        else: n = int(N * (1 - (phk - 0.75) / 0.25)) + 6; cols = [hx('82766c'), hx('645a52'), hx('b0a498')]
        jit = math.floor(ph1 * 240)
        u = hash01(i[:n], 1 + jit * 0.01); v = hash01(i[:n], 2); w = hash01(i[:n], 3 + jit * 0.013)
        y = crown + (top - crown) * v
        r = (BR - 0.04) * np.sqrt(u); a = w * 2 * math.pi
        if mode == 'x':
            px = x + np.abs(r * np.cos(a)) * 0.95; pz = r * np.sin(a)
        else:
            px = x + r * np.cos(a); pz = -np.abs(r * np.sin(a))
        P = np.stack([px, y, pz], 1)
        C = np.array(cols)[(i[:n] % 3)]
        points(fr, P, C, 2)

def gas(ph1, clip, which):
    """연소실 가스 덩어리(빛나는 재질). 위상에 따라 색."""
    ms = []
    for k, x in enumerate(XS):
        if which is not None and k not in which: continue
        phk = (ph1 - OFF[k]) % 1.0; thk = 4 * math.pi * phk
        crown = pin_y(thk) + CH + 0.01
        h = DECK + 0.12 - crown
        if h <= 0.02: continue
        if 0.5 <= phk < 0.75:
            k2 = (phk - 0.5) / 0.25
            mat = 'fire' if k2 < 0.45 else 'glow'
        else:
            continue
        pat = None
        if mat in ('fire', 'glow'):
            def pat(Pw, ph=phk):
                q = np.floor(Pw * 18)
                n = np.sin(q[:, 0] * 12.99 + q[:, 1] * 78.23 + q[:, 2] * 37.7 + math.floor(ph * 60) * 3.1)
                return np.where(n > 0.985, 1, np.where(n < -0.97, -1, 0))
        if mat == 'gasb':
            dens = 0 if phk < 0.25 else 1
            def pat(Pw, d=dens):
                n = np.sin(Pw[:, 1] * 41 + Pw[:, 2] * 23) * np.sin(Pw[:, 2] * 37 - Pw[:, 1] * 9)
                return np.where(n > 0.3, -1 + d, -2 + d)
        if mat == 'smoke':
            def pat(Pw, ph=phk):
                n = np.sin(Pw[:, 1] * 25 + Pw[:, 2] * 31 + ph * 40)
                return np.where(n > 0.4, -1, -2)
        ms.append(cyl(BR - 0.005, h, 24, mat, y0=crown, clip=clip, emit=True, pattern=pat, outline=False, oid=90 + k).xf(T(x, 0, 0)))
    return ms

# ---------- 화면(샷) ----------
def oshot(target, yaw, elev, half):
    """도트용 정사영 샷: 목표점, 방위(도, 0=앞 +z), 높이각(도), 화면 반높이(단위)."""
    y, e = math.radians(yaw), math.radians(elev)
    d = np.array([math.sin(y) * math.cos(e), math.sin(e), math.cos(y) * math.cos(e)])
    fov = 2 * math.degrees(math.atan(half / 20.0))
    return (tuple(np.asarray(target, float) + d * 20.0), tuple(target), fov)
SHOT = {
    'real': oshot((0.2, 3.7, 0.0), -45, 30, 5.2),
    'slow': oshot((-1.44, 4.75, 0.15), -90, 14.4775, 4.9),
    'cams': oshot((-1.44, 5.2, 0.0), -90, 14.4775, 2.45),
    'crank': oshot((-1.44, 3.1, 0.0), -90, 14.4775, 2.9),
    'four': oshot((0.35, 4.0, 0.0), 0, 14.4775, 4.9),
}
# 쇼츠 배치: 위 자막(원본 y 0~150)·아래 가림(원본 y 440~) 피해 엔진을 원본 y 약 160~420 안에
SHOT_LIFT = {'real': -14, 'slow': 12, 'cams': 20, 'crank': 30, 'four': -20}
SHOT = {k: lift_shot(v, SHOT_LIFT.get(k, 0)) for k, v in SHOT.items()}
def drift(sh, t, ax=0.06, ay=0.04):
    e, tg, fv = sh
    o = np.array([ax * math.sin(t * 0.7), ay * math.sin(t * 0.53 + 1.0), 0.0])
    return (tuple(np.asarray(e) + o), tuple(np.asarray(tg) + o), fv)
CLIPX = ((-1, 0, 0), 1.44)     # x < -1.44 잘라냄
CLIPZ = ((0, 0, 1), 0.0)       # z > 0 잘라냄
CLIPZH = ((0, 0, 1), -0.45)    # 헤드는 더 깊이
_static = {}

def static(mode):
    if mode not in _static:
        clip = CLIPX if mode == 'x' else CLIPZ
        ms = lab(width=26, depth=20, wall_z=-6.5) + [shadow(0, 0, 2.6, 1.3)] + stand() + shell(clip, None if mode == 'x' else CLIPZH)
        ms += section_x(-1.44) if mode == 'x' else section_z()
        _static[mode] = ms
    return _static[mode]

def scene(cx, ph1, mode, which_gas=None):
    clip = CLIPX if mode == 'x' else CLIPZ
    ms = list(static(mode))
    ms += moving(ph1, cx.mt, clip_mov=None)
    ms += valvetrain(ph1, mode)
    ms += gas(ph1, clip, [0] if mode == 'x' else which_gas)
    return ms

def cam_for(cx):
    sid = cx.seg['id']; u = cx.u; b = cx.beat; t = cx.t
    if sid == 'real':
        sh = SHOT['real']; k = u / cx.seg_len
        return Cam(*drift(sh, t, 0.15, 0.08)[:2], fov=sh[2] * (1 - 0.06 * k))
    if sid == 'slow':
        if u < b: return cam_blend(SHOT['real'], SHOT['slow'], 1 - (1 - u / b) ** 3)
        if 15 * b <= u < 16 * b: return cam_blend(SHOT['slow'], SHOT['cams'], 1 - (1 - (u - 15 * b) / b) ** 3)
        if u >= 16 * b:
            if u > cx.seg_len - b: return cam_blend(SHOT['cams'], SHOT['crank'], 1 - (1 - (u - (cx.seg_len - b)) / b) ** 3)
            sh = drift(SHOT['cams'], t, 0.03, 0.02); return Cam(*sh[:2], fov=sh[2])
        sh = drift(SHOT['slow'], t); return Cam(*sh[:2], fov=sh[2])
    if sid == 'crank':
        if u > cx.seg_len - b: return cam_blend(SHOT['crank'], SHOT['four'], 1 - (1 - (u - (cx.seg_len - b)) / b) ** 3)
        sh = drift(SHOT['crank'], t); return Cam(*sh[:2], fov=sh[2])
    sh = drift(SHOT['four'], t, 0.12, 0.05); return Cam(*sh[:2], fov=sh[2])

def draw3(cx):
    sid = cx.seg['id']
    ph1 = cx.ph
    mode = 'z' if sid == 'four' or (sid == 'crank' and cx.u > cx.seg_len - cx.beat * 0.5) or sid == 'real' else 'x'
    cam = cam_for(cx)
    if sid == 'real':
        # 실제 속도: 한 프레임 동안 크랭크가 반 바퀴 넘게 돈다 → 4장 겹쳐 흐림
        acc = None
        for j in range(4):
            phj = (ph1 + cx.dt_cyc * j / 4) % 1.0
            fr = pix3d_render(scene(cx, phj, 'z'), cam)
            acc = fr.col if acc is None else acc + fr.col
        img = acc / 4
        return img
    fr = pix3d_render(scene(cx, ph1, mode, which_gas=None), cam)
    img = fr.col
    springs(fr, ph1, clip_x=-1.44 if mode == 'x' else None, only=[0] if mode == 'x' else [0, 1, 2, 3])
    gas_dots(fr, ph1, mode)
    phk = ph1
    W, H = 270, 480
    # 2D 설명: 흐름 화살표, 불꽃, 피스톤 방향
    if sid in ('slow', 'crank') and mode == 'x':
        S, Z = cam.proj(np.array([[-1.44, DECK + 0.25, -0.75], [-1.44, DECK + 0.45, -1.4], [-1.44, DECK + 0.25, 0.75], [-1.44, DECK + 0.2, 1.4],
                                  [-1.44, DECK + 0.05, 0.0], [-1.44, pin_y(4 * math.pi * ph1) + CH, 0.0], [-1.44, Y0, 0.0]]))
        if ph1 < 0.27:
            chevrons(img, S[1][0], S[1][1], S[0][0], S[0][1], cx.t, hx('4e92e6'))
        if 0.73 < ph1:
            chevrons(img, S[2][0], S[2][1], S[3][0], S[3][1], cx.t, hx('ff9420'))
        if 0.5 <= ph1 < 0.56:
            k = (ph1 - 0.5) / 0.06; sx, sy = S[4]
            r = 4 + 10 * k
            for a in np.linspace(0, 2 * math.pi, 10, endpoint=False):
                line2(img, sx, sy, sx + r * math.cos(a), sy + r * math.sin(a) * 0.8, hx('fffbe0') if k < 0.5 else hx('ffd060'))
        # 피스톤 움직임 화살표(옆)
        down = (ph1 % 0.5) < 0.25
        px, py = S[5]; ax = px - 40
        if 0.0 < (ph1 % 0.25) < 0.22:
            for o in ((1, 1), (0, 0)):
                arrow2(img, ax + o[0], py - (8 if down else -8) + o[1], ax + o[0], py + (12 if down else -12) + o[1], hx('05060c') if o[0] else hx('ffffff'), 5, 3)
        cx.tag_xy = (8, int(max(250, min(380, S[5][1] + 10))))
        if sid == 'crank':
            # 크랭크 회전 화살표
            cxp, cyp = S[6]; rr = 46
            a0 = -4 * math.pi * ph1
            pts = [(cxp + rr * math.cos(a0 + a), cyp + rr * math.sin(a0 + a) * 0.95) for a in np.linspace(0, 1.4, 14)]
            for i in range(len(pts) - 1): line2(img, *pts[i], *pts[i + 1], hx('ffd23c'))
            arrow2(img, *pts[-2], *pts[-1], hx('ffd23c'), 5, 1)
    # 박마다 '탁': 지금 일하는 부품(크랭크핀, 캠과 밸브가 닿는 곳)에 노란 번쩍
    if cx.beat_since < 0.11 and mode == 'x' and sid in ('slow', 'crank'):
        th = 4 * math.pi * ph1
        pts = [(-1.44, Y0 + CR * math.cos(th), -CR * math.sin(th))]
        if sid == 'slow' and cx.u >= 16 * cx.beat:
            for zs in (-1, 1):
                tilt = zs * VTILT; base = np.array([0, DECK + 0.14, zs * 0.26]); dv = np.array([0, math.cos(tilt), zs * math.sin(tilt)])
                pts.append((-1.44, *(base + dv * 1.1)[1:]))
        S2, _ = cam.proj(np.array(pts))
        k = 1 - cx.beat_since / 0.11
        for (sx, sy) in S2:
            r = 3 + 6 * (1 - k)
            for a in np.linspace(0, 2 * math.pi, 8, endpoint=False):
                line2(img, sx + 2 * math.cos(a), sy + 2 * math.sin(a), sx + r * math.cos(a), sy + r * math.sin(a), hx('fee761'))
    if sid == 'slow' and cx.u >= 16 * cx.beat and cx.u < cx.seg_len - cx.beat:
        cx.tag_xy = (8, 330)
    if sid == 'four':
        S, Z = cam.proj(np.array([[x, CTOP + 0.35, 0.0] for x in XS] + [[x, DECK - 0.4, 0.0] for x in XS]))
        order = [0, 2, 3, 1]
        k_now = int(((ph1 - 0.5) % 1.0) * 4)  # 지금 폭발 중인 순번
        firing = order[k_now]
        for k in range(4):
            sx, sy = S[k]
            on = (k == firing)
            col = (hx('ff5a3c') if on else hx('2a3358'))
            img[int(sy) - 11:int(sy) + 11, int(sx) - 10:int(sx) + 10] = hx('05060c')
            img[int(sy) - 10:int(sy) + 10, int(sx) - 9:int(sx) + 9] = col
            digit(img, int(sx) - 4, int(sy) - 7, k + 1, hx('ffffff'), 3)
        # 아래 점화 순서 띠
        bx = 135 - 78; by = 405
        for j, kk in enumerate(order):
            on = kk == firing
            img[by - 1:by + 23, bx + j * 42 - 1:bx + j * 42 + 33] = hx('05060c')
            img[by:by + 22, bx + j * 42:bx + j * 42 + 32] = hx('ff5a3c') if on else hx('222a4a')
            digit(img, bx + j * 42 + 12, by + 4, kk + 1, hx('ffffff'), 3)
            if j < 3: arrow2(img, bx + j * 42 + 34, by + 11, bx + j * 42 + 40, by + 11, hx('c0cbdc'), 3)
    return img

def pix3d_render(ms, cam):
    return render(ms, cam, MATS, bg=BG)

DIG = {1: ['01', '11', '01', '01', '11'], 2: ['111', '001', '111', '100', '111'], 3: ['111', '001', '111', '001', '111'], 4: ['101', '101', '111', '001', '001']}
def digit(img, x, y, n, col, s=2):
    rows = DIG[n]
    for j, r in enumerate(rows):
        for i, ch in enumerate(r):
            if ch == '1':
                img[y + j * s:y + j * s + s, x + i * s:x + i * s + s] = col
