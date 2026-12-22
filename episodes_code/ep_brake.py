"""자동차 브레이크(유압 디스크 브레이크 + ABS) 원리.
구조: 브레이크 페달(지렛대) → 푸시로드 → 브레이크 부스터(진공 배력 장치, 둥근 통) → 탠덤 마스터 실린더(피스톤 2개, 위에 브레이크액 통)
→ 강철 브레이크 관(브레이크액, 압력 전달) → 플로팅 캘리퍼(피스톤 1개, 슬라이드 핀) → 패드 2장(마찰재+철판)이
벤틸레이티드 디스크(주철, 가운데 냉각 날개, 드릴 구멍) 양쪽을 집음 → 바퀴 허브.
파스칼 원리: 액체 속 압력은 어디서나 같음 → 넓이 4배 피스톤에서 힘 4배(위키백과 Hydraulic brake 예: 10N→40N).
마찰로 운동 에너지가 열로. ABS: 바퀴 속도 센서+톤 링, 잠기려 하면 밸브가 압력을 풀었다 다시 잡음(최대 초당 15번).
장면 좌표 135x240, 그림은 y 76~214."""
import numpy as np, math
from dp_core import *

ABS_RATE = 15                        # 초당 최대 15번(위키백과 Anti-lock braking system)
REAL_PERIOD = 1 / ABS_RATE           # 속도표 기준 = ABS 한 번
CYCLE_BEATS = 1                      # slow=1이면 1박 = ABS 한 번

SEGMENTS = [
    dict(id='real', bars=1, slow=4, label='실제 속도', sub='밟으면 바퀴가 멈춤',
         caps=[(0, '달리는 차를', '무엇이 멈출까?', 'What stops a car?')],
         tags=[(1, 4, '브레이크!', c('c83028'))]),
    dict(id='flow', bars=3, slow=4, label='압력 전달', sub='실제론 순식간',
         caps=[(0, '페달을 밟으면', '액체가 압력을 전달', 'Pedal pushes the fluid'),
               (4, '압력이 캘리퍼까지', '패드가 디스크를 꽉', 'Pressure clamps the pads'),
               (8, '발을 떼면 압력이', '빠지고 패드가 풀림', 'Release: pads let go')],
         tags=[t for k in range(3) for t in ((4 * k, 4 * k + 1, '1 밟기', c('2a6ad0')), (4 * k + 1, 4 * k + 3, '2 패드가 꽉', c('c83028')), (4 * k + 3, 4 * k + 4, '3 놓기', c('6a7080')))]),
    dict(id='pascal', bars=2, slow=2, label='원리 확대', sub='파스칼의 원리',
         caps=[(0, '작게 밀어도', '면적 4배면 힘 4배', 'Area x4 = force x4'),
               (3, '압력은 액체 어디나', '똑같이 퍼지니까', "Pascal's law"),
               (6, '대신 큰 피스톤은', '조금만 움직인다', 'Big piston moves less')],
         tags=[(0, 8, '압력은 어디서나 같다', c('b0781c'))]),
    dict(id='clamp', bars=3, slow=4, label='확대 · 느리게', sub='패드와 디스크',
         caps=[(0, '패드가 디스크를 잡아', '움직임을 열로 바꿈', 'Friction: motion to heat'),
               (5, '디스크가 달아오르고', '날개·구멍으로 식힘', 'Vents cool the disc')],
         tags=[(0, 5, '마찰 → 열', c('c8501c')), (5, 12, '바람이 열을 식힘', c('2a6ad0'))]),
    dict(id='lock', bars=1, slow=2, label='ABS 없으면', sub='바퀴가 잠김',
         caps=[(0, 'ABS 없으면 바퀴 잠김', '미끄러져 조향 불가', 'Locked wheel skids')],
         tags=[(0, 4, '잠김: 미끄러짐', c('c83028'))]),
    dict(id='abs', bars=3, slow=1, sub='ABS · 1박 = 1번',
         caps=[(0, 'ABS가 1초에 15번까지', '풀었다 잡았다', 'Up to 15 pulses a second'),
               (6, '바퀴가 계속 굴러서', '핸들로 피할 수 있다', 'Wheel grips, you steer')],
         tags=[(0, 12, 'ABS: 잡기·풀기 반복', c('2a9a4a'))]),
]
SFX = {   # 세기는 음악 대비 낮게(트루 피크 -1dB 아래 유지)
    'real': [(0.0, 'whoosh', 0.42), (0.25, 'clunk', 0.38), (0.27, 'hiss', 0.38), (0.6, 'hiss', 0.21)],
    'flow': [(0.0, 'clunk', 0.38), (0.03, 'hiss', 0.25), (0.28, 'tick', 0.34), (0.75, 'hiss', 0.17)],
    'pascal': [(0.0, 'clunk', 0.29), (0.35, 'tick', 0.21)],
    'clamp': [(0.0, 'hit', 0.25), (0.25, 'hiss', 0.21), (0.5, 'hiss', 0.21), (0.75, 'hiss', 0.21)],
    'lock': [(0.0, 'hiss', 0.42), (0.5, 'hiss', 0.38)],
    'abs': [(0.0, 'tick', 0.34), (0.5, 'tick', 0.29)],
}

# ---------- 색 ----------
RED = np.array([c('2e0606'), c('5c0c0c'), c('8e1814'), c('bc2a22'), c('e05a44'), c('ff9c80')])
TIRE = np.array([c('0b0c0f'), c('16181d'), c('22252c'), c('30343d'), c('454a55')])
PAD = np.array([c('2a2420'), c('3e352c'), c('544838'), c('6e604a')])
FLUID = np.array([c('3a2606'), c('6a460e'), c('a06c16'), c('d8a028'), c('ffd264')])
PAINT = np.array([c('0e1a30'), c('18294a'), c('233c68'), c('34548a'), c('5a7cb4'), c('a0c0ec')])
RUBBER = c('0a0a0c'); DARK = c('08060c'); HOT = c('ffb040')
PLASTIC = c('c8c2ac')

def glow_col(g):
    stops = [(0.0, c('3a0c06')), (0.35, c('7a1606')), (0.6, c('c03a08')), (0.82, c('f07018')), (1.0, c('ffc050'))]
    for (a, ca), (b, cb) in zip(stops, stops[1:]):
        if g <= b: k = (g - a) / (b - a); return ca * (1 - k) + cb * k
    return stops[-1][1]
GLOW_LUT = np.array([glow_col(i / 31) for i in range(32)])

def wrap(a): return (a + np.pi) % (2 * np.pi) - np.pi

def rect(img, x0, y0, x1, y1, col):
    x0, y0, x1, y1 = int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1))
    img[max(0, y0):max(0, min(H, y1)), max(0, x0):max(0, min(W, x1))] = col

def blk(img, x0, y0, x1, y1, ramp, bevel=1):
    """테두리(검은 선) + 빛 받은 판."""
    x0, y0, x1, y1 = int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1))
    rect(img, x0 - 1, y0 - 1, x1 + 1, y1 + 1, DARK)
    box_shade(img, x0, y0, x1, y1, ramp, bevel)

def hcyl(img, x0, y0, x1, y1, ramp):
    """가로로 누운 원통(피스톤 등): 위가 밝음."""
    x0, y0, x1, y1 = int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1))
    if x1 <= x0 or y1 <= y0: return
    rect(img, x0 - 1, y0 - 1, x1 + 1, y1 + 1, DARK)
    m = (XX >= x0) & (XX < x1) & (YY >= y0) & (YY < y1)
    cyl_shade(img, m, YY - (y0 + y1 - 1) / 2, (y1 - y0) / 2 + 0.5, ramp)

# ---------- 바퀴(앞에서 본 모습): 타이어·휠·디스크·캘리퍼 ----------
WCACHE = {}
def wheel(img, cx, cy, R, ang, heat=0.0, parts=('tire', 'rim', 'spokes', 'disc', 'caliper', 'hub'), samples=None,
          tone=False, cal_ang=-0.62, cal_glow=0.0):
    x0, x1 = max(0, int(cx - R - 2)), min(W, int(cx + R + 3)); y0, y1 = max(76, int(cy - R - 2)), min(215, int(cy + R + 3))
    key = (cx, cy, R, x0, x1, y0, y1)
    if key not in WCACHE:
        X = XX[y0:y1, x0:x1] + 0.5 - cx; Y = YY[y0:y1, x0:x1] + 0.5 - cy
        rr = np.hypot(X, Y); th = np.arctan2(Y, X)
        WCACHE[key] = (X, Y, rr, th, rr / R, np.cos(th + 2.356), THR[y0:y1, x0:x1])
    X, Y, rr, th, r, lit, thr = WCACHE[key]
    out = img[y0:y1, x0:x1]
    full = 'tire' in parts
    mask = (r < 1.0) if full else (r < 0.62)
    angs = samples if samples else [ang]
    acc = np.zeros(out.shape)
    for a in angs:
        sub = out.copy(); t = th - a
        if full:
            m = r < 0.70; v = np.clip(0.18 + 0.12 * lit * r + (thr - 0.5) * 0.12, 0, 0.99)
            sub[m] = STEEL_DARK[(v * 4).astype(int)][m]
        # 디스크 면: 가공 자국 동심원 + 빛 + 마찰면(패드 닿는 고리)은 더 반질
        dm = (r < 0.62) & (r >= 0.19)
        ring = (r >= 0.36)
        v = 0.42 + 0.08 * np.sin(rr * 2.7) + 0.16 * lit + 0.1 * ring + (thr - 0.5) * 0.22
        sub[dm] = METAL[np.clip((v * 6).astype(int), 0, 5)][dm]
        rim_e = dm & ((r > 0.605) | ((r > 0.355) & (r < 0.37)))
        sub[rim_e] = METAL[1]
        hr = max(0.7, R * 0.016)
        for (rh, off) in ((0.43, 0.0), (0.5, 0.5), (0.565, 0.0)):
            N = 18 if R > 60 else 12
            ph = (t * N / (2 * np.pi) - off) % 1.0
            arc = np.minimum(ph, 1 - ph) * (2 * np.pi / N) * rr
            hole = dm & (np.abs(rr - rh * R) < hr) & (arc < hr)
            sub[hole] = STEEL_DARK[0]
        if heat > 0.02:
            edge = np.clip(1 - np.abs(r - 0.49) / 0.14, 0, 1)
            hv = heat * np.where(ring, 0.35 + 0.65 * edge, 0.15 * np.clip((r - 0.19) / 0.17, 0, 1))
            g = np.clip(hv + (thr - 0.5) * 0.1 + 0.04 * np.sin(rr * 2.7), 0, 1)
            em = dm & (g > 0.2)
            k = np.clip((g - 0.2) * 1.5, 0, 0.85)[..., None]
            gl = GLOW_LUT[(g * 31).astype(int)]
            sub[em] = np.clip(sub * (1 - 0.7 * k) + gl * k, 0, 255)[em]
        # 모자(허브에 붙는 가운데)와 볼트
        hm = r < 0.19
        v = 0.3 + 0.18 * lit + (thr - 0.5) * 0.2
        sub[hm] = METAL[np.clip((v * 6).astype(int), 0, 5)][hm]
        if tone:
            # 톤 링(실제로는 디스크 뒤 허브에 있음: 투시로 보여 줌)
            tt = (t * 24 / (2 * np.pi)) % 1.0
            tm = (r > 0.25) & (r < 0.31 + 0.04 * (tt < 0.5))
            sub[tm] = np.where((tt < 0.5)[..., None], c('6ad8e8'), c('2a7a8a'))[tm]
        for j in range(5):
            aa = a + j * 2 * np.pi / 5
            bx, by = 0.13 * R * math.cos(aa), 0.13 * R * math.sin(aa)
            sub[np.hypot(X - bx, Y - by) < max(1.0, 0.028 * R)] = METAL[4]
        # 캘리퍼(고정)
        if 'caliper' in parts:
            dc = wrap(th - cal_ang); u = rr * np.cos(dc); w = rr * np.sin(dc)
            se = ((u - 0.58 * R) / (0.13 * R)) ** 4 + (w / (0.26 * R)) ** 4
            cm = se < 1
            ccx, ccy = 0.58 * R * math.cos(cal_ang), 0.58 * R * math.sin(cal_ang)
            pc = ((X - ccx) * -0.707 + (Y - ccy) * -0.707) / (0.25 * R)
            v = np.clip(0.5 + 0.3 * pc + 0.25 * (1 - se) + (thr - 0.5) * 0.2 + cal_glow * 0.25, 0, 0.99)
            sub[cm] = RED[(v * 6).astype(int)][cm]
            sub[cm & (se > 0.6)] = RED[1]
            for s_ in (-0.15, 0.15):
                bx, by = 0.58 * R * math.cos(cal_ang + s_ * 1.0), 0.58 * R * math.sin(cal_ang + s_ * 1.0)
                sub[np.hypot(X - bx, Y - by) < max(0.8, 0.02 * R)] = METAL[3]
            mask = mask | cm
        if 'spokes' in parts:
            s5 = (t * 5 / (2 * np.pi)) % 1.0; s5 = np.where(s5 > 0.5, s5 - 1, s5); dth = s5 * 2 * np.pi / 5
            hw = (0.075 + 0.06 * (1 - r / 0.7)) * R
            e = dth * rr / hw
            sm = (np.abs(e) < 1) & (r > 0.15) & (r < 0.72)
            thc = th - dth
            ndl = np.sign(e) * (-np.sin(thc) * -0.707 + np.cos(thc) * -0.707)
            v = np.clip(0.55 + 0.35 * e * e * ndl + 0.12 * np.cos(thc + 2.356) + (thr - 0.5) * 0.15, 0, 0.99)
            sub[sm] = METAL[(v * 6).astype(int)][sm]
            sub[sm & (np.abs(e) < 0.16) & (r > 0.24) & (r < 0.64)] = METAL[1]
            sub[sm & (np.abs(e) > 0.86)] = METAL[0]
        if 'hub' in parts and full:
            hb = r < 0.16
            v = np.clip(0.35 + 0.3 * lit + (thr - 0.5) * 0.15, 0, 0.99)
            sub[hb] = METAL[(v * 6).astype(int)][hb]
            for j in range(5):
                aa = a + j * 2 * np.pi / 5 + 0.63
                bx, by = 0.115 * R * math.cos(aa), 0.115 * R * math.sin(aa)
                d_ = np.hypot(X - bx, Y - by)
                sub[d_ < 0.03 * R] = METAL[1]; sub[d_ < 0.018 * R] = METAL[4]
            cap = r < 0.07
            v = np.clip(0.5 + 0.45 * lit * (1 - r / 0.07) + (thr - 0.5) * 0.1, 0, 0.99)
            sub[cap] = METAL[(v * 6).astype(int)][cap]
            sub[(r < 0.074) & (r > 0.06)] = METAL[1]
        if 'rim' in parts:
            rm = (r >= 0.70) & (r < 0.79)
            q = (r - 0.70) / 0.09
            v = np.clip(0.45 + 0.35 * lit * np.sin(np.pi * q) + 0.2 * np.sin(np.pi * q) + (thr - 0.5) * 0.15, 0, 0.99)
            sub[rm] = METAL[(v * 6).astype(int)][rm]
            sub[(r >= 0.70) & (r < 0.715)] = METAL[0]
        if full:
            tm = r >= 0.79
            q = (r - 0.79) / 0.21
            v = np.clip(0.12 + 0.5 * np.sin(np.pi * q) * (0.55 + 0.45 * lit) + (thr - 0.5) * 0.15, 0, 0.99)
            sub[tm] = TIRE[(v * 5).astype(int)][tm]
            tr = (t * 44 / (2 * np.pi)) % 1.0
            sub[tm & (r > 0.94) & (tr < 0.32)] = TIRE[0]
            sub[tm & (r > 0.975)] = RUBBER
        acc += sub
    out[mask] = (acc / len(angs))[mask]
    return mask

# ---------- 페달(옆에서 본 지렛대) ----------
def pedal(img, px, py, press, scale=1.0, foot=True):
    """피벗(px,py)에서 아래로 매달린 페달. press 0~1. 반환: 푸시로드 고정점(클레비스)."""
    a = math.radians(-6 + 20 * press)
    dx, dy = math.sin(a), math.cos(a)
    Lp, Lc = 30 * scale, 10 * scale            # 발판까지 30, 푸시로드까지 10 → 지렛대 3배
    pad = (px + dx * Lp, py + dy * Lp); cl = (px + dx * Lc, py + dy * Lc)
    tube(img, [(px, py), (px + dx * (Lp - 2), py + dy * (Lp - 2))], 1.6 * scale + 0.4, METAL)
    # 발판(고무)
    nx, ny = dy, -dx
    pm = np.zeros((H, W), bool)
    for k in np.linspace(-4.5 * scale, 4.5 * scale, 12):
        for j in (0, 1, 2):
            x, y = pad[0] - nx * j * 0.8 + dx * k, pad[1] - ny * j * 0.8 + dy * k
            xi, yi = int(round(x)), int(round(y))
            if 0 <= xi < W and 0 <= yi < H: pm[yi, xi] = True
    img[pm] = TIRE[3]; outline(img, pm, DARK)
    # 피벗 브래킷
    blk(img, px - 3 * scale, py - 4 * scale, px + 3 * scale, py + 1, STEEL_DARK)
    img[int(py), int(px)] = METAL[5]
    if foot:
        x, y = pad[0] - 1, pad[1]; sc = scale
        shoe = np.array([(x, y - 4 * sc), (x + 0.5, y + 3 * sc), (x - 5 * sc, y + 5 * sc), (x - 15 * sc, y + 5 * sc),
                         (x - 16 * sc, y - 1 * sc), (x - 11 * sc, y - 3 * sc), (x - 6 * sc, y - 6 * sc)])
        fm = poly_mask(chaikin_open(np.vstack([shoe, shoe[:1]]), 2))
        v = np.clip(0.55 - (YY - (y - 5 * sc)) / (11 * sc) * 0.5 + (THR - 0.5) * 0.2, 0, 0.99)
        img[fm] = np.array([c('1a1c24'), c('2c303c'), c('3e4454'), c('586074')])[(v * 4).astype(int)][fm]
        sole = fm & ~np.roll(fm, -1, 0); img[sole] = c('8a8478')
        outline(img, fm, DARK)
    return cl, pad

# ---------- 단면(캘리퍼가 디스크 가장자리를 감싼 모습, 디스크 축은 좌우) ----------
GAP = 1.4
def section(img, ox, oy, k, clamp, spin, heat, t, show=True):
    def X(x): return ox + k * x
    def Y(y): return oy + k * y
    sb = -GAP * clamp                                 # 플로팅: 몸통이 안쪽으로 미끄러짐
    pin_in = GAP * clamp                             # 피스톤(안쪽 패드)은 디스크 쪽으로
    bottom = (214 - oy) / k
    # 디스크(벤틸레이티드: 판 2장 + 가운데 날개) — 회전하면 날개 무늬가 아래로 흐름
    yy0, yy1 = int(Y(0)), 215
    for xx in range(int(X(-4)), int(X(4))):
        lx = (xx + 0.5 - ox) / k
        col_x = (np.arange(yy0, yy1) + 0.5 - oy) / k
        if abs(lx) < 1.4:
            vane = ((col_x + spin) % 6) < 2.6
            colr = np.where(vane[:, None], METAL[2][None], STEEL_DARK[0][None])
        else:
            vv = 0.55 + (0.25 if lx < 0 else -0.05) - 0.1 * (abs(lx) > 3.3)
            colr = np.repeat(METAL[min(5, int(vv * 6))][None], len(col_x), 0)
            colr = colr + ((((col_x * 3 + spin * 3).astype(int)) % 5 == 0)[:, None]) * -14
        if heat > 0.02:
            hz = np.clip(1 - np.maximum(0, col_x - 24) / 22, 0, 1) * heat
            g = np.clip(hz + (THR[yy0:yy1, xx] - 0.5) * 0.2, 0, 1)
            kk = np.clip((g - 0.15) * 1.6, 0, 1)[:, None]
            colr = colr * (1 - kk) + GLOW_LUT[(g * 31).astype(int)] * kk
        img[yy0:yy1, xx] = colr
    img[yy0, int(X(-4)):int(X(4))] = METAL[4]
    # 모자·허브 플랜지(디스크 안쪽이 바깥쪽으로 꺾여 허브에 볼트로)
    if Y(40) < 214:
        blk(img, X(4), Y(40), X(12), Y(43), METAL[1:5])
        blk(img, X(10), Y(40), X(13), Y(bottom) + 2, METAL[1:5])
        if Y(52) < 212: blk(img, X(13), Y(49), X(18), Y(53), METAL[2:6])      # 휠 볼트
    # 마운팅 브래킷(차체 너클에 고정) + 슬라이드 핀
    blk(img, X(-44), Y(-13), X(-37), Y(0), STEEL_DARK)
    hcyl(img, X(-38), Y(-9), X(-28) + sb * k, Y(-5), METAL[1:6])
    # 캘리퍼 몸통(빨간 주철): 안쪽 하우징 + 다리 + 바깥 손가락
    blk(img, X(-32 + sb), Y(-3), X(-12 - GAP + sb), Y(26), RED[1:6])
    blk(img, X(-32 + sb), Y(-11), X(4 + GAP + 12 + sb), Y(-3), RED[1:6])
    blk(img, X(4 + GAP + 6 + sb), Y(-11), X(4 + GAP + 12 + sb), Y(24), RED[1:6])
    # 실린더 구멍(보어) 속: 브레이크액 + 피스톤 + 실(고무)
    back = -28 + sb; pf = -10 - GAP + pin_in; pback = pf - 11
    rect(img, X(back), Y(4), X(-12 - GAP + sb), Y(20), FLUID[0])
    fc = FLUID[3] if clamp > 0.05 else FLUID[2]
    rect(img, X(back), Y(5), X(pback), Y(19), fc)
    if clamp > 0.05:
        m = (XX >= X(back)) & (XX < X(pback)) & (YY >= Y(5)) & (YY < Y(19)) & (THR < 0.25 + 0.2 * math.sin(t * 20))
        img[m] = FLUID[4]
    hcyl(img, X(pback), Y(5), X(pf), Y(19), METAL[1:6])
    rect(img, X(pback + 3), Y(5), X(pback + 3) + 1, Y(19), METAL[1])
    for yy_ in (4, 19):
        rect(img, X(-16 + sb), Y(yy_) - 1, X(-14 + sb), Y(yy_) + 1, RUBBER)   # 피스톤 실
    # 브레이크액 들어오는 구멍(반조 볼트)
    blk(img, X(-36 + sb), Y(9), X(-32 + sb), Y(15), METAL[2:6])
    # 패드: 철판(백플레이트) + 마찰재
    ip_r = -4 - GAP + pin_in
    blk(img, X(ip_r - 6), Y(3), X(ip_r - 4), Y(22), STEEL_DARK)
    blk(img, X(ip_r - 4), Y(4), X(ip_r), Y(21), PAD)
    op_l = 4 + GAP + sb
    blk(img, X(op_l), Y(4), X(op_l + 4), Y(21), PAD)
    blk(img, X(op_l + 4), Y(3), X(op_l + 6), Y(22), STEEL_DARK)
    for (x_, y_) in ((ip_r - 2, 9), (ip_r - 3, 15), (op_l + 2, 12)):
        img[int(Y(y_)), int(X(x_))] = PAD[0]
    # 마찰면 불꽃·열
    if clamp > 0.6 and heat > 0.05:
        rng = np.random.default_rng(int(t * 30))
        for _ in range(int(3 + 6 * heat)):
            yy_ = Y(rng.uniform(4, 21)); side = rng.choice([-1, 1])
            xx_ = X(side * 4) + side * rng.integers(0, 2)
            if 0 <= int(xx_) < W and 76 <= int(yy_) < 215: img[int(yy_), int(xx_)] = HOT if rng.random() < 0.6 else c('fff0b0')
    return {'inlet': (X(-36 + sb), Y(12)), 'sb': sb}

# ---------- 장면별 ----------
def road(img, y0, s, v_px, dt, n=8):
    rng = np.random.default_rng(5)
    tex = rng.random((214 - y0, 512))
    acc = np.zeros((214 - y0, W))
    xs = np.arange(W)
    for k in range(n):
        off = s + v_px * dt * k / n
        idx = ((xs + off).astype(int)) % 512
        acc += tex[:, idx]
    v = acc / n
    col = np.array([c('16181e'), c('22252d'), c('30333c'), c('454852')])
    img[y0:214] = col[np.clip((v * 2.2 + 0.4 - np.arange(214 - y0)[:, None] * 0.03).astype(int), 0, 3)]
    img[y0] = c('5a5e68')

def real_kin(t, beat):
    """실제 제동: 시속 60km(16.7m/s), 1박째 밟고 약 1.8초 만에 멈춤(약 0.95g)."""
    R_m = 0.315; w0 = 16.7 / R_m
    tp, ts = beat * 1 + 0.08, beat * 4 - 0.18
    al = w0 / (ts - tp)
    if t < tp: return w0 * t, w0
    if t < ts: u = t - tp; return w0 * tp + w0 * u - 0.5 * al * u * u, w0 - al * u
    u = ts - tp; return w0 * tp + w0 * u - 0.5 * al * u * u, 0.0

def draw_real(img, cx):
    t = cx.u; beat = cx.beat
    CXW, CYW, R = 72, 147, 52
    px_per_rad = R
    ang, w = real_kin(t, beat)
    tp, ts = beat + 0.08, beat * 4 - 0.18
    # 차체: 앞쪽이 숙여졌다가(노즈 다이브) 멈추면 출렁
    if t < tp: dip = 0.0
    elif t < ts: dip = 2.2 * (1 - math.exp(-(t - tp) / 0.12))
    else: dip = 2.2 * math.exp(-(t - ts) / 0.35) * math.cos(2 * math.pi * (t - ts) / 0.45)
    dip = int(round(dip))
    road(img, 199, ang * px_per_rad, w * px_per_rad, 1 / FPS)
    img[199:202, 20:126] = img[199:202, 20:126] * 0.5      # 차 그림자
    # 차체 옆면(바퀴 아치)
    rr = np.hypot(XX - CXW, YY - CYW - dip)
    body = (YY >= 76) & (YY < 150 + dip) & (rr > R + 6)
    v = np.clip(0.45 - (YY - 110) * 0.006 + 0.15 * np.sin(XX * 0.02) + (THR - 0.5) * 0.15, 0, 0.99)
    img[body] = PAINT[(v * 6).astype(int)][body]
    arch = (rr > R + 4) & (rr <= R + 6) & (YY < 150 + dip)
    img[arch] = PAINT[0]
    img[(YY >= 76) & (YY < 150 + dip) & (rr <= R + 4)] = c('060608')
    img[(YY == 149 + dip) & body] = PAINT[0]; img[(YY == 120 + dip) & body] = PAINT[4]
    # 바퀴: 셔터 동안 각도를 여러 개 겹쳐 실제 속도 흐림
    n = 10 if w > 3 else 1
    samples = [ang + w * (k / n) / FPS for k in range(n)]
    heat = min(0.35, max(0.0, (t - tp) / (ts - tp)) * 0.35) if t > tp else 0
    if t > ts: heat = 0.35 - 0.05 * (t - ts)
    wheel(img, CXW, CYW, R, ang, heat=heat, samples=samples, cal_glow=1.0 if t > tp else 0)
    # 운전석 발(작은 창)
    blk(img, 2, 78, 34, 112, np.array([c('0a1024'), c('0e1630'), c('121c3a'), c('18244a')]))
    press = np.clip((t - beat) / 0.1, 0, 1)
    pedal(img, 26, 82, press, 0.8)
    if press > 0.5:
        for k in range(2): chevron(img, 9 + k * 4, 104, 1, -0.3, c('ffd84a'), 2)
    label(img, '페달', 3, 114, c('e8ecf4'))

def flow_state(ph):
    """한 사이클 동안: 밟기(0~0.08), 압력 앞이 관을 따라감(0.03~0.28), 꽉(~0.75), 놓기(0.75~0.95)."""
    press = np.clip(ph / 0.08, 0, 1) if ph < 0.75 else np.clip(1 - (ph - 0.75) / 0.12, 0, 1)
    front = np.clip((ph - 0.03) / 0.25, 0, 1) if ph < 0.75 else 1.0
    pres = 1.0 if ph < 0.75 else np.clip(1 - (ph - 0.75) / 0.1, 0, 1)
    clamp = np.clip((ph - 0.26) / 0.04, 0, 1) if ph < 0.75 else np.clip(1 - (ph - 0.76) / 0.08, 0, 1)
    return float(press), float(front), float(pres), float(clamp)

LINE = None
def draw_flow(img, cx, show_labels):
    global LINE
    st = cx.state; ph = cx.ph
    press, front, pres, clamp = flow_state(ph)
    # 디스크 회전(잡히면 느려짐)
    sp = st.get('flow_spin', 0.0); st['flow_spin'] = sp + (1 / FPS) * (22 - 14 * clamp)
    # 아래: 캘리퍼 단면
    heat = 0.15 * clamp
    secinfo = section(img, 92, 152, 1.5, clamp, st['flow_spin'], heat, cx.t)
    # 위: 페달 → 부스터 → 마스터 실린더
    cl, pad = pedal(img, 9, 84, press, 1.0)
    push = 3.0 * press
    # 부스터(검은 통, 단면 창: 진공 / 대기, 다이어프램)
    bm = ((ell(32, 96, 8.5, 13) < 1) & (np.abs(XX - 32) < 7.5))
    v = np.clip(0.4 - (YY - 84) * 0.012 + (THR - 0.5) * 0.2, 0, 0.99)
    img[bm] = STEEL_DARK[(v * 4).astype(int)][bm]; outline(img, bm, DARK)
    win = (XX >= 27) & (XX < 38) & (YY >= 88) & (YY < 104)
    img[win] = c('141a2a')
    dx_ = int(31 + push * 0.7)
    img[win & (XX > dx_)] = c('0c1020')                   # 앞쪽 = 진공(더 어두움)
    img[88:104, dx_] = c('b8b0a0'); img[88:104, dx_ + 1] = c('6a6458')   # 다이어프램(고무막)
    if press > 0.3 and ph < 0.75:
        chevron(img, 28, 92, 1, 0, c('cfe8ff'), 2)        # 뒤쪽으로 공기 들어옴(배력)
    tube(img, [cl, (26 + push * 0.5, 96)], 1.1, METAL)   # 푸시로드
    # 마스터 실린더(알루미늄) + 단면 보어
    hcyl(img, 40, 91, 81, 102, METAL[2:6])
    blk(img, 39, 88, 42, 105, METAL[1:5])                 # 플랜지
    rect(img, 43, 93, 79, 100, FLUID[2])
    if pres > 0.05:
        m = (XX >= 43 + push) & (XX < 79) & (YY >= 93) & (YY < 100)
        img[m] = FLUID[3]; img[m & (THR < 0.2 + 0.25 * pres)] = FLUID[4]
    for (p0, wdt) in ((43 + push, 5), (59 + push * 0.9, 4)):       # 탠덤 피스톤 2개
        hcyl(img, p0, 93, p0 + wdt, 100, METAL[1:6])
    for k in range(4):                                     # 스프링
        x = int(49 + push + k * 2.4 * (1 - 0.1 * press))
        img[94:99:2, x] = METAL[3]; img[95:100:2, x + 1] = METAL[3]
    for k in range(5):
        x = int(64 + push * 0.9 + k * 2.8)
        if x < 78: img[94:99:2, x] = METAL[3]; img[95:100:2, x + 1] = METAL[3]
    # 브레이크액 통(반투명 플라스틱)
    res = (XX >= 50) & (XX < 73) & (YY >= 80) & (YY < 91)
    img[res & (THR < 0.5)] = PLASTIC * 0.55 + img[res & (THR < 0.5)] * 0.45
    lvl = 84 + 0.6 * math.sin(cx.t * 5)
    fl = res & (YY > lvl)
    img[fl] = FLUID[np.clip((2 + (THR[fl] > 0.6)).astype(int), 0, 4)]
    outline(img, res, c('8a8470'))
    rect(img, 50, 82, 52, 83, c('dcd6c0')); rect(img, 50, 87, 52, 88, c('dcd6c0'))     # MAX/MIN 눈금
    blk(img, 57, 77, 66, 80, TIRE[1:])                     # 뚜껑
    for x in (54, 68): rect(img, x, 91, x + 2, 93, FLUID[2])
    # 브레이크 관(강철) + 속의 브레이크액, 압력 앞부분이 퍼져 나감
    inlet = secinfo['inlet']
    pts = chaikin_open([(80, 96), (100, 96), (106, 100), (106, 118), (100, 123), (22, 123), (16, 128), (16, 164), (21, 170), (inlet[0] - 4, 170), inlet], 2)
    key = (round(inlet[0], 1),)
    if LINE is None or LINE[0] != key:
        d, uu = seg_dist([tuple(p) for p in pts]); LINE = (key, d, uu, pts)
    _, d, uu, pts = LINE
    tm = d < 2.4
    v = np.clip(0.55 - (d / 2.4) * 0.4 + (THR - 0.5) * 0.15, 0, 0.99)
    img[tm] = METAL[(v * 6).astype(int)][tm]; outline(img, tm, DARK)
    core = d < 1.0
    lit_ = core & (uu <= front) & (pres > 0.05)
    img[core] = FLUID[1]
    img[lit_] = FLUID[3]
    # 압력 앞 번쩍
    if 0 < front < 1 and ph < 0.75:
        img[core & (np.abs(uu - front) < 0.03)] = FLUID[4]
    # 화살표: 압력이 흘러가는 동안
    n = len(pts)
    def at(u):
        i = min(n - 2, int(u * (n - 1))); p, q = pts[i], pts[i + 1]
        dd = q - p; ln = math.hypot(*dd) or 1
        return p, dd / ln
    if ph < 0.75 and front < 1:
        for kk in range(4):
            u = front - kk * 0.09
            if 0 < u < 1:
                p, dv = at(u); nrm = np.array([-dv[1], dv[0]])
                q = p + nrm * 5
                chevron(img, q[0], q[1], dv[0], dv[1], c('ffd84a'), 3)
    elif ph < 0.75 and clamp > 0.5:
        # 압력은 어디서나 같음: 관 전체가 숨쉬듯 밝음
        if (cx.t * 4) % 1 < 0.5: img[core] = FLUID[4]
        ix, iy = inlet
        chevron(img, 62 + (cx.t * 12) % 6, 196, 1, 0, c('ffd84a'), 3)        # 피스톤이 안쪽 패드를 →
        chevron(img, 126 - (cx.t * 12) % 6, 196, -1, 0, c('ffd84a'), 3)      # 몸통이 바깥 패드를 당김 ←
    elif ph >= 0.75:
        for kk in range(3):
            u = 1 - ((ph - 0.75) / 0.2 + kk * 0.15)
            if 0 < u < 1:
                p, dv = at(u); q = p + np.array([-dv[1], dv[0]]) * 5
                chevron(img, q[0], q[1], -dv[0], -dv[1], c('8a90b0'), 2)
    if show_labels:
        label(img, '페달', 2, 120, c('e8ecf4'))
        label(img, '마스터 실린더', 42, 108, c('e8ecf4'))
        label(img, '브레이크액', 76, 80, FLUID[4])
        label(img, '캘리퍼', 24, 128, c('ff9c80'))
        label(img, '패드', 108, 190, c('d8c8a8'))
        label(img, '디스크', 54, 202, c('c4ccd8'))

def draw_pascal(img, cx):
    ph = cx.ph
    push = np.clip(ph / 0.3, 0, 1) if ph < 0.7 else np.clip(1 - (ph - 0.7) / 0.25, 0, 1)
    push = 0.5 - 0.5 * math.cos(math.pi * push)
    ds = 16 * push; db = ds * (12 / 24) ** 2             # 부피 같음: 넓이 4배면 1/4만 움직임
    SL, SR_, BL, BR = 22, 34, 78, 102                      # 작은 실린더(지름 12), 큰 실린더(지름 24)
    top_s = 118 + ds; top_b = 150 - db
    # 벽(쇠)
    for (a, b) in ((SL, SR_), (BL, BR)):
        blk(img, a - 4, 112 if a == SL else 128, a, 200, METAL[1:5]); blk(img, b, 112 if a == SL else 128, b + 4, 200, METAL[1:5])
    blk(img, SL - 4, 200, BR + 4, 206, METAL[1:5])
    # 액체
    fm = (((XX >= SL) & (XX < SR_) & (YY >= top_s)) | ((XX >= BL) & (XX < BR) & (YY >= top_b)) | ((XX >= SL) & (XX < BR) & (YY >= 186))) & (YY < 200)
    img[(XX >= SR_) & (XX < BL) & (YY >= 112) & (YY < 186)] = BG
    blk(img, SR_, 180, BL, 186, METAL[1:5])
    v = np.clip(0.5 + 0.25 * push + (THR - 0.5) * 0.35, 0, 0.99)
    img[fm] = FLUID[(v * 5).astype(int)][fm]
    # 같은 압력: 고르게 흔들리는 점 + 벽을 미는 작은 화살표
    rng = np.random.default_rng(3)
    pts = [(rng.uniform(SL + 1, BR - 1), rng.uniform(150, 199)) for _ in range(140)]
    for (x, y) in pts:
        x2 = int(x + math.sin(cx.t * 9 + x) * 0.8); y2 = int(y + math.cos(cx.t * 8 + y) * 0.8)
        if 0 <= x2 < W and 0 <= y2 < H and fm[y2, x2]: img[y2, x2] = FLUID[4] if push > 0.3 else FLUID[3]
    if push > 0.3:
        for (x, y, dx, dy) in ((SL + 2, 170, -1, 0), (SR_ - 3, 170, 1, 0), (BL + 2, 170, -1, 0), (BR - 3, 170, 1, 0),
                               (50, 197, 0, 1), (66, 197, 0, 1), (90, 197, 0, 1)):
            chevron(img, x, y, dx, dy, c('fff4d0'), 2)
    # 피스톤
    hcyl(img, SL, top_s - 6, SR_, top_s, METAL[1:6])
    hcyl(img, BL, top_b - 8, BR, top_b, METAL[1:6])
    tube(img, [(28, top_s - 6), (28, 96 + ds)], 1.6, METAL)
    # 큰 피스톤 위: 패드가 디스크를 미는 모습
    blk(img, BL + 1, top_b - 11, BR - 1, top_b - 8, STEEL_DARK)
    blk(img, BL + 2, top_b - 15, BR - 2, top_b - 11, PAD)
    blk(img, 66, 124, 116, 131, METAL[2:6])
    for x in range(68, 114, 6): img[126:129, x + int(cx.t * 18) % 6] = METAL[1]
    # 힘 화살표: 작은 힘(누름) → 큰 힘(피스톤을 밀어 올림)
    ay = 96 + ds
    for k in range(2): chevron(img, 28, ay - 8 + k * 4, 0, 1, c('ffd84a'), 3)
    text(img, '10N', 36, int(ay) - 12, c('ffd84a'), F12, box=c('0a1024'))
    if push > 0.25:
        for k in range(3):
            chevron(img, 90, 180 - k * 5 - db, 0, -1, c('ffffff'), 6)
        text(img, '40N', 108, 140, c('ff9c60'), F12, box=c('0a1024'))
        for k in range(2): chevron(img, 116, 160 - k * 4, 0, -1, c('ff9c60'), 3)
    label(img, '면적 1', 8, 204, c('c8d0e0'))
    label(img, '면적 4', 72, 204, c('c8d0e0'))

def draw_clamp(img, cx):
    st = cx.state; u = cx.u; bar = cx.beat * 4
    ph = cx.ph
    clamp = float(np.clip(ph / 0.05, 0, 1)) if cx.cyc == 0 else 1.0
    heat = min(0.95, 0.12 + 0.85 * min(1.0, u / cx.seg_len) ** 0.8)
    pulse = math.exp(-cx.beat_since / 0.18)
    if cx.cyc == 0:
        w = 30 * (1 - 0.45 * (u / bar))
        st['cl_spin'] = st.get('cl_spin', 0.0) + w / FPS
        section(img, 96, 102, 2, clamp, st['cl_spin'], heat * (0.85 + 0.15 * pulse), cx.t)
        # 열 아지랑이(디스크 위로 올라감)
        # 디스크 옆으로 피어오르는 열(아지랑이)
        for k in range(10):
            side = -1 if k % 2 else 1
            age = (cx.t * 0.9 + k / 10) % 1.0
            y = int(212 - age * 50)
            for j in range(4):
                x = int(96 + side * (12 + j * 0.7) + 2.5 * math.sin(cx.t * 7 + k * 1.3 + j * 0.9))
                yy = y - j * 2
                if 160 <= yy < 214 and THR[yy, x] < heat * (1 - age): img[yy, x] = glow_col(0.45 + 0.3 * heat)
        for k in range(6):
            x = 100 + int(3 * math.sin(cx.t * 5 + k * 1.7)) + (k % 3) * 6 - 6
            y = int(96 - ((cx.t * 22 + k * 9) % 18))
            if 76 <= y < 214 and 0 <= x < W: img[y, x] = glow_col(0.5 + 0.4 * heat) * (0.6 + 0.4 * pulse)
        if u < cx.beat * 2:
            label(img, '피스톤', 48, 158, c('e8ecf4'))
            label(img, '패드', 112, 160, c('d8c8a8'))
    else:
        uu = u - bar
        k = min(1.0, uu / max(bar, cx.seg_len - bar))
        w = 2.4 * (1 - k) ** 1.5 + 0.05 * math.sin(uu * 3)
        st['cl_ang'] = st.get('cl_ang', 0.0) + w / FPS
        wheel(img, 68, 152, 90, st['cl_ang'], heat=min(0.82, heat) * (0.92 + 0.08 * pulse), parts=('disc', 'caliper'), cal_glow=0.6)
        # 냉각: 날개 사이로 바람이 바깥쪽으로(디스크가 펌프처럼)
        for j in range(8):
            a = st['cl_ang'] + j * math.pi / 4 + 0.3
            rpos = 20 + ((cx.t * 26 + j * 5) % 40)
            x, y = 68 + rpos * math.cos(a), 152 + rpos * math.sin(a)
            if 78 < y < 212: chevron(img, x, y, math.cos(a), math.sin(a), c('c8ecff'), 3)
        if uu < cx.beat * 2:
            label(img, '식히는 바람', 2, 198, c('9fd8ff'))
            label(img, '캘리퍼', 98, 80, c('ff9c80'))

def abs_profile(ep, tg):
    """(차 속도 0~1, 바퀴 속도 0~1, 압력 0~1, 잠김구간?)"""
    sl = [s for s in ep.segs if s['id'] == 'lock'][0]; sa = [s for s in ep.segs if s['id'] == 'abs'][0]
    if tg < sl['t0']: return None
    vcar = max(0.25, 1 - 0.09 * (tg - sl['t0']))
    if tg < sa['t0']: return vcar, 0.0, 1.0, True
    p = ((tg - sa['t0']) / ep.beat) % 1.0
    slip = 0.04 + 0.38 * math.sin(math.pi * p) ** 2
    if p < 0.45: pr = 0.35 + 0.65 * p / 0.45
    elif p < 0.6: pr = 1 - 0.65 * (p - 0.45) / 0.15
    else: pr = 0.35
    return vcar, vcar * (1 - slip), pr, False

def draw_abs(img, cx):
    ep = cx.ep; st = cx.state; t = cx.t
    CXW, CYW, R = 46, 160, 38
    sl = [s for s in ep.segs if s['id'] == 'lock'][0]
    prof = abs_profile(ep, t); vcar, vw, pr, locked = prof
    V0 = 70.0
    if 'abs_s' not in st or st.get('abs_t', -1) > t: st.update(abs_s=0.0, abs_ang=0.0, abs_t=t, skid=None)
    st['abs_s'] += V0 * vcar / FPS; st['abs_ang'] += V0 * vw / R / FPS
    s = st['abs_s']
    road(img, 198, s, V0 * vcar, 1 / FPS, n=3)
    # 스키드 마크(잠겼을 때 바닥에 남는 검은 줄)
    if locked and st['skid'] is None: st['skid'] = [s, s]
    if st['skid'] is not None:
        if locked: st['skid'][1] = s
        a0 = CXW - (s - st['skid'][0]); a1 = CXW - (s - st['skid'][1])
        x0, x1 = int(max(0, a0)), int(min(W, a1))
        if x1 > x0: img[198:201, x0:x1] = c('050507'); img[198, x0:x1] = c('2a2a2e')
    wheel(img, CXW, CYW, R, st['abs_ang'], heat=0.25, tone=True, cal_glow=pr, cal_ang=-0.7)
    # 연기(잠김)
    if locked or t - sl['t1'] < 0.6:
        fade = 1.0 if locked else max(0.0, 1 - (t - sl['t1']) / 0.6)
        for k in range(9):
            age = (t * 1.6 + k / 9) % 1.0
            x = CXW - 6 - age * 34 + math.sin(k * 2.1) * 3; y = 195 - age * 16
            m = np.hypot(XX - x, YY - y) < 1.5 + age * 4.5
            img[m & (THR < (1 - age) * 0.8 * fade)] = c('9a9ea8') if k % 2 else c('c8ccd4')
    # ABS 센서(톤 링 이빨이 지날 때마다 깜빡)
    sx, sy = CXW + 0.4 * R, CYW
    tooth = ((0 - st['abs_ang']) * 24 / (2 * math.pi)) % 1.0 < 0.5
    blk(img, sx, sy - 2, sx + 6, sy + 2, STEEL_DARK)
    img[int(sy), int(sx)] = c('ffe060') if tooth and not locked else c('5a4a20')
    for k in range(int(sx + 6), 89, 2): img[int(sy) + (1 if k > sx + 14 else 0), k] = c('2a2a30')
    # 그래프: 차 속도(흰 점선), 바퀴 속도(초록), 압력(주황)
    blk(img, 3, 79, 132, 119, np.array([c('080c1c'), c('0a1022'), c('0c1428'), c('101a30')]))
    text(img, '속도', 5, 81, c('8a90b0'), F12); text(img, '압력', 5, 104, c('8a90b0'), F12)
    for x in range(28, 131):
        tg = t - (130 - x) / 40
        p_ = abs_profile(ep, tg)
        if p_ is None: continue
        vc, vwh, pp, lk = p_
        yc = int(99 - vc * 16); yw = int(99 - vwh * 16); yp = int(117 - pp * 10)
        if x % 3: img[yc, x] = c('e8ecf4')
        img[yw, x] = c('40e070'); img[yw - 1, x] = c('208040')
        img[yp, x] = c('ffb040')
    img[80:118, 130] = c('ffd84a')
    # 오른쪽: 밸브(솔레노이드)와 압력 막대
    blk(img, 95, 126, 113, 146, np.array([c('5a3010'), c('8a4a18'), c('b86a28'), c('e0a050')]))
    for y in range(128, 145, 2): img[y, 96:112] = c('6a3a12')
    plunger = 148 + (0 if pr > 0.5 or locked else 4)
    blk(img, 102, 144, 106, plunger + 4, METAL[2:6])
    text(img, '잡기' if (pr > 0.5 or locked) else '풀기', 94, 156, c('ff9060') if (pr > 0.5 or locked) else c('60e090'), F10, box=c('0a1024'))
    blk(img, 119, 124, 129, 192, STEEL_DARK)
    hgt = int(64 * pr)
    rect(img, 120, 191 - hgt, 128, 191, FLUID[3]); rect(img, 120, 191 - hgt, 122, 191, FLUID[4])
    text(img, '압력', 111, 194, FLUID[4], F12)
    if t - sl['t0'] < 2.6:
        label(img, 'ABS 센서', 84, 172, c('6ad8e8'))
        for k in range(int(sx + 6), 84, 2): img[min(213, int(sy + (k - sx - 6) * 0.6)), k] = c('6ad8e8')

def draw(img, cx):
    top = img[:76].copy(); bot = img[215:].copy()
    s = cx.seg['id']
    if s == 'real': draw_real(img, cx)
    elif s == 'flow': draw_flow(img, cx, cx.cyc == 0)
    elif s == 'pascal': draw_pascal(img, cx)
    elif s == 'clamp': draw_clamp(img, cx)
    else: draw_abs(img, cx)
    img[:76] = top; img[215:] = bot
