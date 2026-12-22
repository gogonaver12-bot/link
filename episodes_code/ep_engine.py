"""자동차 엔진(4행정 가솔린) 원리. 실린더를 앞에서 자른 단면.
구조: 실린더 헤드(캠축 2개, 흡기·배기 밸브와 스프링, 점화플러그) / 실린더 블록(라이너, 냉각수 통로) /
피스톤(링 2개)·커넥팅로드 / 크랭크축(균형추)·오일팬.
크랭크각 θ(0~720°): 0 상사점에서 흡입 시작, 180 압축, 360 점화·폭발, 540 배기. 캠축은 크랭크의 절반 속도.
피스톤 위치: 슬라이더-크랭크 식 y = r·cosθ + √(l² − r²·sin²θ)."""
import numpy as np, math
from dp_core import *

RPM = 2000
REAL_PERIOD = 2 * 60 / RPM          # 한 사이클(크랭크 2바퀴) = 0.06초
CYCLE_BEATS = 4                      # 1행정 = 1박, 한 사이클 = 1마디
STROKE_TAGS = [('1 흡입', c('2a6ad0')), ('2 압축', c('c89a20')), ('3 폭발', c('d83a2a')), ('4 배기', c('6a7080'))]
def tags(n_strokes, bps):
    return [(k * bps, (k + 1) * bps, *STROKE_TAGS[k % 4]) for k in range(n_strokes)]

SEGMENTS = [
    dict(id='real', bars=1, label='실제 속도', sub='2,000rpm · 실린더 1개',
         caps=[(0, '자동차 엔진은', '연료를 터뜨려 돈다', 'Fuel burns, crank turns')]),
    dict(id='slow', bars=6, slow=2, sub='2,000rpm을 느리게',
         caps=[(0, '밸브 열리고 내려가며', '공기+연료를 빨아들임', 'Intake'),
               (2, '피스톤이 올라가며', '꽉 눌러 압축', 'Compression'),
               (4, '점화플러그 불꽃!', '쾅, 피스톤을 민다', 'Power: the bang'),
               (6, '다시 올라가며', '탄 가스를 밀어냄', 'Exhaust'),
               (8, '네 박자가 한 세트,', '크랭크는 두 바퀴', '4 strokes = 2 turns'),
               (16, '밸브는 캠축이 눌러', '제때 열고 닫는다', 'Cams time the valves')],
         tags=tags(12, 2)),
    dict(id='crank', bars=4, slow=2, sub='크랭크축 확대',
         caps=[(0, '위아래 움직임을', '크랭크가 회전으로', 'Up-down to round'),
               (8, '힘은 네 번 중 한 번', '나머지는 관성으로', '1 power stroke in 4')],
         tags=tags(8, 2)),
    dict(id='four', bars=4, slow=1, sub='실린더 4개 · 1-3-4-2 순서',
         caps=[(0, '4기통은 박자마다', '하나씩 차례로 쾅', 'Firing order 1-3-4-2'),
               (8, '쉬지 않고 번갈아', '힘이 끊기지 않는다', 'Smooth, steady power')]),
]
SFX = {
    'real': [(0.0, 'buzz', 0.8), (0.25, 'buzz', 0.6), (0.5, 'buzz', 0.8), (0.75, 'buzz', 0.6)],
    'slow': [(0.0, 'whoosh', 0.6), (0.25, 'click', 0.4), (0.5, 'hit', 0.55), (0.75, 'hiss', 0.6)],
    'crank': [(0.0, 'whoosh', 0.4), (0.25, 'click', 0.35), (0.5, 'hit', 0.5), (0.75, 'hiss', 0.5)],
    'four': [(0.0, 'hit', 0.45), (0.25, 'hit', 0.45), (0.5, 'hit', 0.45), (0.75, 'hit', 0.45)],
}

# ---------- 치수(픽셀) ----------
CX, CY = 67, 188          # 크랭크축 중심
R, LROD = 12, 34          # 크랭크 반지름, 커넥팅로드 길이
HEAD_B = 130              # 실린더 헤드 아랫면(연소실 천장)
BORE_L, BORE_R = 49, 85   # 실린더 안쪽 벽
VI, VE = 57, 77           # 흡기·배기 밸브 x
CAM_Y = 88

def pin_y(theta_deg):
    th = math.radians(theta_deg)
    return CY - (R * math.cos(th) + math.sqrt(LROD ** 2 - (R * math.sin(th)) ** 2))

def lift_in(th):
    th = (th + 20) % 720
    return math.sin(math.pi * th / 240) if th < 240 else 0.0      # -20°~220° 열림
def lift_ex(th):
    th = (th - 500) % 720
    return math.sin(math.pi * th / 240) if th < 240 else 0.0      # 500°~740° 열림

def gas_color(th):
    """연소실 가스 색: 흡입=옅은 청회, 압축=진해짐, 폭발=불꽃→주황, 배기=회색 연기."""
    if th < 180: return c('3a5a7a'), 0.25 + 0.35 * th / 180
    if th < 360: return c('4a6a88'), 0.6 + 0.35 * (th - 180) / 180
    if th < 540:
        k = (th - 360) / 180
        return FIRE[4] * (1 - k) ** 2 + FIRE[2] * (1 - (1 - k) ** 2) * (1 - k) + c('5a4a44') * k, 1.0
    return c('5e6066'), 0.8 - 0.5 * (th - 540) / 180

def draw_engine(img, th, cx, blur=False, show_labels=False, arrows=True):
    st = cx.state
    # 블록(주철 회색) + 냉각수 통로
    box_shade(img, 30, 112, 105, 172, METAL[1:5])
    for (x0, x1) in ((37, 44), (90, 97)):
        img[116:166, x0:x1] = COOL[1]
        wv = (np.sin((YY[116:166, x0:x1] + cx.t * 30) * 0.5) > 0.6)
        img[116:166, x0:x1][wv] = COOL[3]
    # 라이너(실린더 벽)
    img[HEAD_B:172, BORE_L - 3:BORE_L] = METAL[4]; img[HEAD_B:172, BORE_R:BORE_R + 3] = METAL[2]
    # 실린더 헤드(알루미늄 밝은 회색)
    box_shade(img, 24, 98, 111, HEAD_B, METAL[2:6])
    box_shade(img, 44, 78, 91, 99, METAL[2:6])                    # 캠 덮개(헤드 커버)
    img[80:97, 47:88] = c('16181e')                               # 덮개 속(어두움)
    # 흡기·배기 통로(헤드 안 비스듬한 관)
    def port(pts, col):
        d, _ = seg_dist(pts); m = d < 4.2; img[m] = col; return m
    pin_m = port([(0, 106), (40, 112), (VI - 2, HEAD_B - 2)], c('1a2a3e'))
    pex_m = port([(135, 106), (95, 112), (VE + 2, HEAD_B - 2)], c('2a2a30'))
    # 연소실 + 실린더 속(피스톤 위)
    py = pin_y(th) if not blur else None
    samples = [th] if not blur else [th + k * 40 for k in range(8)]
    piston_layers = []
    for s_th in samples:
        piston_layers.append(pin_y(s_th))
    top_now = piston_layers[0] - 8
    gcol, dens = gas_color(th % 720)
    cyl = (XX >= BORE_L) & (XX < BORE_R) & (YY >= HEAD_B - 3) & (YY < 172)
    img[cyl] = c('0c0e14')
    gas = cyl & (YY < (top_now if not blur else HEAD_B + 6))
    gv = np.clip(dens * 0.8 + (THR - 0.5) * 0.4 + 0.15 * np.sin(XX * 0.7 + YY * 0.5 + cx.t * 9), 0, 1)
    img[gas] = (BG * (1 - gv) + gcol * gv)[..., :][gas] if False else (np.einsum('ij,k->ijk', 1 - gv, BG) + np.einsum('ij,k->ijk', gv, gcol))[gas]
    # 폭발 순간 번쩍임(연소실 안쪽에서 바깥으로)
    thm = th % 720
    if 360 <= thm < 420 and not blur:
        k = (thm - 360) / 60
        fl = gas & (np.hypot(XX - 67, YY - HEAD_B) < 4 + 30 * k)
        img[fl] = FIRE[min(4, int(4 - k * 2))]
    # 피스톤(여러 위치를 겹치면 실제 속도 흐림)
    for j, pyj in enumerate(piston_layers):
        a = 1.0 if not blur else 0.28
        ptop = int(round(pyj - 8)); pbot = int(round(pyj + 9))
        m = (XX >= BORE_L) & (XX < BORE_R) & (YY >= ptop) & (YY < pbot)
        sub = np.zeros((H, W, 3)); sub[:] = img
        cyl_shade(sub, m, XX - 67, 18, METAL[1:6])
        for ry in (ptop + 2, ptop + 4):
            if 0 <= ry < H: sub[ry, BORE_L:BORE_R] = STEEL_DARK[1]
        img[m] = img[m] * (1 - a) + sub[m] * a
    # 커넥팅로드 + 크랭크핀 + 균형추
    for j, s_th in enumerate(samples):
        a = 1.0 if not blur else 0.25
        thr = math.radians(s_th)
        cpx, cpy = CX + R * math.sin(thr), CY - R * math.cos(thr)
        pyj = pin_y(s_th)
        sub = img.copy()
        # 균형추(크랭크핀 반대쪽 반원)
        ang = np.arctan2(XX - CX, -(YY - CY))
        dang = (ang - (thr + math.pi) + math.pi) % (2 * math.pi) - math.pi
        cw = (np.hypot(XX - CX, YY - CY) < 17) & (np.abs(dang) < 1.25)
        cyl_shade(sub, cw, XX - CX, 17, STEEL_DARK)
        web = np.hypot(XX - CX, YY - CY) < 6; sub[web] = METAL[3]
        rod_m = tube(sub, [(67, pyj), (cpx, cpy)], 3.6, METAL)
        pin = np.hypot(XX - cpx, YY - cpy) < 3.5; sub[pin] = METAL[5]; sub[np.hypot(XX - cpx, YY - cpy) < 1.5] = METAL[2]
        sub[np.hypot(XX - 67, YY - pyj) < 2] = METAL[5]
        m = cw | web | rod_m | pin
        img[m] = img[m] * (1 - a) + sub[m] * a
    # 크랭크케이스 테두리 + 오일
    case = (np.hypot(XX - CX, (YY - 190) * 1.25) < 33) & (YY > 172)
    rim = case & ~(np.hypot(XX - CX, (YY - 190) * 1.25) < 31)
    img[rim] = METAL[2]
    oil = case & ~rim & (YY > 205 + np.sin(XX * 0.4 + cx.t * 3))
    img[oil] = OIL[np.clip(((THR[oil] * 2 + 1)).astype(int), 0, 3)]
    # 캠축(크랭크의 절반 속도) + 밸브 + 스프링
    cam_th = math.radians(th / 2)
    for (vx, lift_fn, phase_off) in ((VI, lift_in, 0.0), (VE, lift_ex, 0.0)):
        L = lift_fn(th % 720) * 6
        # 캠: 기본원 + 돌기(돌기가 아래를 향할 때 밸브가 가장 많이 내려감)
        base = np.hypot(XX - vx, YY - CAM_Y) < 5
        if vx == VI: lob_a = cam_th - math.radians(110)
        else: lob_a = cam_th - math.radians(380)
        lx, ly = vx + 3.5 * math.sin(lob_a + math.pi), CAM_Y - 3.5 * math.cos(lob_a + math.pi)
        lob = np.hypot(XX - lx, YY - ly) < 3.4
        cam = base | lob
        cyl_shade(img, cam, XX - vx, 6, METAL[0:4]); outline(img, cam, c('050608'))
        img[np.hypot(XX - vx, YY - CAM_Y) < 1.5] = METAL[4]
        # 밸브 스템·스프링·머리
        top = int(CAM_Y + 5 + L); seat = HEAD_B - 1 + int(L)
        img[top:seat, vx] = METAL[4]; img[top:seat, vx + 1] = METAL[2]
        for k in range(5):
            yy = int(top + 3 + k * 2)
            if yy < HEAD_B - 8: img[yy, vx - 3:vx + 5] = c('b8a060') if k % 2 else c('8a7440')
        img[seat - 1:seat + 1, vx - 5:vx + 7] = METAL[4]; img[seat + 1, vx - 4:vx + 6] = METAL[1]
    # 점화플러그(애자 흰색 + 쇠 육각) + 불꽃
    img[84:100, 66:69] = c('f2eee6'); img[84:100, 66] = c('d8d2c8')
    box_shade(img, 64, 100, 71, 108, METAL[2:6]); img[108:HEAD_B, 66:69] = METAL[3]
    if 355 <= thm < 372 and not blur:
        for k in range(6):
            yy = HEAD_B - 1 + k; xx = 67 + int(2 * math.sin(k * 2.7 + cx.t * 60))
            if yy < H: img[yy, xx] = c('cfe8ff')
    # 흐름 입자(흡기는 열렸을 때 안으로, 배기는 밖으로)
    if not blur:
        P = st.setdefault('eng_parts', {'in': np.random.default_rng(1).random(24), 'ex': np.random.default_rng(2).random(24)})
        li, le = lift_in(thm), lift_ex(thm)
        P['in'] = (P['in'] + cx.dt_cyc * 2.6 * li) % 1.0; P['ex'] = (P['ex'] + cx.dt_cyc * 2.6 * le) % 1.0
        for k, u in enumerate(P['in']):
            x = u * (VI - 2); y = 106 + (HEAD_B - 2 - 106) * (u ** 1.6) + (k % 3 - 1)
            xi, yi = int(x), int(y)
            if 0 <= xi < W and pin_m[min(H - 1, yi), xi]: img[yi, xi] = c('9fd0ff') if k % 2 else c('d8f0ff')
        for k, u in enumerate(P['ex']):
            x = VE + 2 + u * (135 - VE - 2); y = HEAD_B - 2 - (HEAD_B - 2 - 106) * (u ** 0.6) + (k % 3 - 1)
            xi, yi = int(x), int(y)
            if 0 <= xi < W and pex_m[min(H - 1, yi), xi]: img[yi, xi] = c('9a9aa0') if k % 2 else c('cfcfd4')
        if arrows:
            if li > 0.2: chevron(img, 22, 109, 0.9, 0.35, c('d8e6ff'), 3); chevron(img, 40, 116, 0.8, 0.6, c('d8e6ff'), 3)
            if le > 0.2: chevron(img, 100, 116, 0.8, -0.6, c('e8e8ec'), 3); chevron(img, 118, 109, 0.9, -0.35, c('e8e8ec'), 3)
            # 피스톤 방향 화살표(옆)
            dirn = -1 if (thm % 360) > 180 else 1
            chevron(img, 113, 150, 0, dirn, c('ffd84a'), 3)
            # 크랭크 회전 화살표
            for k in range(3):
                a2 = math.radians(th) + k * 2.09 + 1.0
                ax, ay = CX + 21 * math.sin(a2), CY - 21 * math.cos(a2)
                chevron(img, ax, ay, math.cos(a2), math.sin(a2), c('ffd84a'), 2)
    if show_labels:
        label(img, '흡기', 2, 90, c('9fd0ff')); label(img, '배기', 2, 78, c('cfcfd4')) if False else label(img, '배기', 112, 118, c('cfcfd4'))
        label(img, '피스톤', 2, 140, c('e8ecf4')); label(img, '크랭크', 2, 196, c('e8ecf4'))
        label(img, '점화플러그', 84, 78, c('fff0c0'))

def draw_four(img, th, cx):
    """실린더 4개(옆으로), 1-3-4-2 순서로 한 박에 하나씩 폭발."""
    order = [1, 3, 4, 2]
    shaft_y = 186
    img[shaft_y - 1:shaft_y + 2, 8:127] = METAL[3]
    for idx in range(4):
        n = idx + 1
        k = order.index(n)
        th_i = (th - k * 180) % 720
        x0 = 10 + idx * 30; x1 = x0 + 24; xm = (x0 + x1) // 2
        box_shade(img, x0 - 3, 112, x1 + 3, 172, METAL[1:5])
        box_shade(img, x0 - 4, 100, x1 + 4, 120, METAL[2:6])
        r, l = 9, 26
        t_ = math.radians(th_i)
        py = shaft_y - (r * math.cos(t_) + math.sqrt(l * l - (r * math.sin(t_)) ** 2))
        img[120:172, x0:x1] = c('0c0e14')
        gcol, dens = gas_color(th_i)
        gm = (XX >= x0) & (XX < x1) & (YY >= 120) & (YY < py - 6)
        img[gm] = BG * (1 - dens * 0.8) + gcol * dens * 0.8
        if 360 <= th_i < 440:
            kk = (th_i - 360) / 80
            img[gm & (THR < 1 - kk)] = FIRE[3]
        pm = (XX >= x0) & (XX < x1) & (YY >= py - 6) & (YY < py + 7)
        cyl_shade(img, pm, XX - xm, 12, METAL[1:6])
        cpx, cpy = xm + r * math.sin(t_), shaft_y - r * math.cos(t_)
        tube(img, [(xm, py), (cpx, cpy)], 2.6, METAL)
        img[np.hypot(XX - cpx, YY - cpy) < 2.6] = METAL[5]
        text(img, str(n), xm, 88, c('ffd84a') if 360 <= th_i < 540 else c('8a90b0'), F12, center=True)
        if 360 <= th_i < 400:
            text(img, '쾅', xm, 196, c('ffffff'), F12, center=True)
    label(img, '크랭크축 하나를 같이 돌림', 8, 204, c('c8d0e0'))

def draw(img, cx):
    s = cx.seg['id']
    if s == 'real':
        th = (cx.t / REAL_PERIOD) * 720
        draw_engine(img, th % 720, cx, blur=True, show_labels=True, arrows=False)
        return
    th = cx.ph * 720
    if s == 'slow':
        draw_engine(img, th, cx, show_labels=cx.u < cx.beat * 4)
    elif s == 'crank':
        base = img.copy(); draw_engine(base, th, cx)
        z = 1 + 0.9 * min(1.0, cx.u / 0.6)
        zi = zoom(base, CX, CY + 4, z); img[76:216] = zi[76:216]
        if cx.u > 0.6:
            label(img, '크랭크핀', 4, 200, c('ffe0a0')); label(img, '균형추', 96, 200, c('c8d0e0'))
    elif s == 'four':
        draw_four(img, th, cx)
