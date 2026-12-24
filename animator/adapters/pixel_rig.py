"""도트 캐릭터 뼈대 v2 (만약에·Bit science용, 시험 단계).
옛 pixel_puppet(막대 인형)의 한계 — 무릎이 안 굽고, 체중 이동이 없고, 얼굴이 점 두 개 — 를 푸는 새 리그.

  - 3/4 시점 몸: 골반·가슴·목·머리, 팔(위팔·아래팔·손), 다리(허벅지·정강이·발)
  - 다리는 두 뼈 IK: 발을 땅에 '고정'하고 골반 높이에 따라 무릎이 실제로 굽음
  - 걸음: 발이 땅에 붙어 있는 동안 안 미끄러지고, 들린 발은 호를 그리며 다음 자리로. 골반 높이는 디딘 다리 길이에서 계산(자연스러운 위아래 반동)
  - 체중 이동: 서 있을 때 골반이 한쪽 발 위로 옮겨 가고 반대쪽 무릎이 풀림(콘트라포스토), 어깨는 반대로 기울어짐
  - 얼굴: 눈(뜸·반·감음·웃음·놀람), 눈동자 시선, 눈썹 4종, 입 7종(말하기 포함), 볼 홍조
  - 머리카락·후드 끈은 몸보다 늦게 따라옴(follow)
  - 그림: 본래 해상도에서 각 부위를 따로 그려 1픽셀 외곽선 + 밝은 면·그늘(손으로 찍은 도트처럼 또렷하게, 번짐 없음)

  rig = RigPose(...)  →  pose_at(t, plan) 로 시간마다 자세 계산  →  draw_rig(img, pose, look)
모든 계산은 시간 t만 보고 함(공장 병렬 렌더 안전).
"""
import math, os, sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import animator as A

LOOK = dict(skin=((247, 206, 168), (214, 160, 125), (255, 228, 200)), hair=((58, 36, 28), (36, 22, 18), (96, 64, 46)),
            top=((232, 84, 72), (176, 52, 52), (255, 132, 112)), pants=((48, 58, 104), (32, 38, 72), (72, 86, 140)),
            shoe=((235, 235, 240), (170, 170, 186), (255, 255, 255)), sole=((60, 50, 60),) * 3,
            line=(18, 12, 28), eye=(30, 22, 40), white=(250, 250, 255), mouth=(140, 40, 56), tongue=(232, 104, 110), blush=(255, 150, 150))

# ---------------------------------------------------------------- 걸음 계획(상태 없음)
class Walk:
    """x0에서 x1까지 t0~t1 동안 걷기. 걸음 수를 정수로 맞춰 멈출 때 두 발이 모두 땅에 있음."""
    def __init__(self, t0, t1, x0, x1, leg, up=0.45, down=0.55, stride_k=1.05):
        self.t0, self.t1, self.x0, self.x1 = t0, t1, x0, x1
        self.up, self.down = min(up, (t1 - t0) / 2), min(down, (t1 - t0) / 2)
        self.D = abs(x1 - x0); self.dir = 1 if x1 >= x0 else -1
        self.tot = A._trap_integral(t1 + 10, t0, t1, self.up, self.down)       # 최고속도·초
        S0 = stride_k * leg                                                    # 한 주기(두 걸음) 이동량
        self.cycles = max(1, round(self.D / S0)); self.S = self.D / self.cycles  # 정수 주기 → 멈출 때 두 발 다 디딤
    def frac(self, t): return A._trap_integral(t, self.t0, self.t1, self.up, self.down) / self.tot
    def x(self, t): return self.x0 + self.dir * self.D * self.frac(t)
    def phase(self, t): return self.cycles * self.frac(t)                     # 0..cycles
    def speed(self, t): return A.speed_trap(t, self.t0, self.t1, self.up, self.down)

STANCE = 0.62    # 한 발이 땅에 있는 비율(걷기는 디딤이 더 김)

def foot_state(w, t, which):
    """발 하나의 (x, 들림 높이 0..1, 디딤 여부). which 0=가까운 발, 1=먼 발(반 주기 늦게)."""
    ph = w.phase(t) + (0.0 if which == 0 else 0.5)
    k = math.floor(ph); p = ph - k
    plant = lambda kk: w.x0 + w.dir * (kk + 0.35 - (0.0 if which == 0 else 0.5)) * w.S
    lo = w.x0 + w.dir * (-0.15 if which == 0 else 0.15) * w.S                # 걷기 전 서 있던 자리
    hi = w.x1 + w.dir * (0.0 if which == 0 else -0.3) * w.S
    clampx = (lambda v: min(max(v, min(lo, hi)), max(lo, hi)))
    if p < STANCE:
        return clampx(plant(k)), 0.0, True
    s = (p - STANCE) / (1 - STANCE)                                            # 들린 발 0..1
    xa, xb = clampx(plant(k)), clampx(plant(k + 1))
    return A.lerp(xa, xb, A.ease_inout(s)), math.sin(math.pi * s) ** 0.9, False

# ---------------------------------------------------------------- 자세
def two_bone(hip, foot, a, b, bend_dir):
    """두 뼈 IK: 엉덩이·발 위치 → 무릎 위치. bend_dir=+1이면 무릎이 오른쪽(앞)으로."""
    dx, dy = foot[0] - hip[0], foot[1] - hip[1]; d = math.hypot(dx, dy)
    d = min(max(d, abs(a - b) + 1e-3), a + b - 1e-3)
    ang = math.atan2(dy, dx); al = math.acos((a * a + d * d - b * b) / (2 * a * d))
    k = ang - bend_dir * al
    return (hip[0] + a * math.cos(k), hip[1] + a * math.sin(k))

def pose_at(t, H, x, ground, facing=1, walk=None, beats=(), talk=None, seed=0, look_at=None, mood=None):
    """시간 t의 관절 위치(본래 픽셀 좌표)와 얼굴 상태. H = 머리끝~발 키(px).
    walk = Walk 객체 또는 None, beats = [(반응, 시작초[, 세기])...], talk = 입 열림 함수 t→0..1, look_at = (x, y) 또는 None, mood = 기본 표정."""
    leg = 0.42 * H; a_, b_ = leg * 0.52, leg * 0.50
    P = dict(H=H, facing=facing, face=mood or 'neutral')
    sp = walk.speed(t) if walk else 0.0
    px = walk.x(t) if walk else x
    # 발 위치
    feet = []
    for i in (0, 1):
        if walk:
            fx, lift, st = foot_state(walk, t, i)
        else:
            fx, lift, st = px + facing * (0.10 if i == 0 else -0.08) * leg, 0.0, True
        feet.append([fx, ground - lift * 0.16 * leg - (1.5 if i == 1 else 0), lift, st])
    # 체중 이동(서 있을 때): 골반이 한 발 위로 갔다가 돌아옴
    idl = A.idle(t, seed); still = 1.0 - min(1.0, sp * 3)
    shift = idl['sway'] / 0.07                                                # -1..1
    rx = react = A.react_many(beats, t) if beats else dict(lift=0, squash=0, lean=0, head_pitch=0, head_yaw=0, arms=0, shake=0, face=None)
    # 골반 x: 걸을 땐 몸 위치, 서 있을 땐 두 발 사이에서 체중 쪽으로
    mid = (feet[0][0] + feet[1][0]) / 2
    pel_x = A.lerp(px, mid + shift * abs(feet[0][0] - feet[1][0]) * 0.45, still)
    # 골반 높이: 디딘 다리가 닿을 수 있는 높이(뒤집힌 진자) — 자연스러운 걸음 반동이 저절로 생김
    reach = (a_ + b_) * A.lerp(0.965, 0.995, still)                            # 서 있을 땐 다리가 거의 펴짐
    hy = []
    for f in feet:
        if f[3]:
            dx = abs(f[0] - pel_x); hy.append(ground - math.sqrt(max(1.0, reach * reach - dx * dx)))
    pel_y = max(hy) if hy else ground - reach
    if walk:   # 만화식 걸음 반동: 발이 닿는 순간(두 발 디딤) 몸 높이의 약 4%만큼 내려앉았다 올라옴 → 무릎도 그때 더 굽음
        php = walk.phase(t); pel_y += 0.04 * H * sp * (0.5 + 0.5 * math.cos(4 * math.pi * php)) ** 1.5
    pel_y += 0.012 * leg * still * abs(shift)                                  # 체중 옮길 때 살짝 내려앉음(풀린 무릎이 굽음)
    pel_y -= rx['lift'] * 0.35 * leg - max(0.0, -rx['squash']) * 0.6 * leg     # 놀람 펄쩍·움츠림
    pel_y += 0.012 * leg * idl['breath'] * still
    P['pelvis'] = (pel_x, pel_y)
    # 엉덩이 좌우(3/4: 가까운 엉덩이가 앞으로)
    hw = 0.09 * H; tilt = shift * 0.13 * still + (feet[1][2] - feet[0][2]) * 0.12   # 체중 반대쪽 골반이 내려감
    hips = [(pel_x + facing * hw * 0.35, pel_y + tilt * hw), (pel_x - facing * hw * 0.35, pel_y - tilt * hw - 1)]
    P['hips'] = hips
    P['knees'] = [two_bone(hips[i], feet[i][:2], a_, b_, facing) for i in (0, 1)]
    P['feet'] = [tuple(f[:2]) for f in feet]; P['foot_lift'] = [f[2] for f in feet]
    # 몸통: 앞으로 기울기(속도·가속), 반동 뒤 출렁, 놀람 뒤로
    lean = 0.06 * sp + (A.settle(t, walk.t1, 0.12, 2.0, 0.35) if walk else 0) - rx['lean'] * 0.7 + tilt * 0.3
    tl = 0.30 * H
    chest = (pel_x + facing * math.sin(lean) * tl, pel_y - math.cos(lean) * tl)
    P['chest'] = chest; P['lean'] = lean
    # 어깨: 엉덩이와 반대로 기울어짐(체중 이동), 걸을 땐 반대로 비틀림
    sw = 0.15 * H; stilt = -tilt * 1.4
    sh = [(chest[0] + facing * sw * 0.45, chest[1] + 0.05 * tl + stilt * sw), (chest[0] - facing * sw * 0.5, chest[1] + 0.04 * tl - stilt * sw - 1)]
    P['shoulders'] = sh
    # 팔: 걸음과 반대로 흔들림(겹침 동작), 반응·가리키기
    ph = walk.phase(t) if walk else 0.0
    swing = 0.55 * sp * math.sin(math.tau * (ph - 0.04))
    up = A.follow(lambda q: A.react_many(beats, q)['arms'], t, 0.07, 6) if beats else 0.0   # 팔은 몸 반응보다 살짝 늦고 부드럽게(1프레임에 확 오르지 않게)
    ua, la = 0.17 * H, 0.16 * H
    arms = []
    for i, s in ((0, -1), (1, 1)):
        base = math.pi / 2 + facing * (s * swing) - facing * up * (2.3 if i == 0 else 1.6) + 0.08 * idl['breath'] * still
        elb = (sh[i][0] + ua * math.cos(base), sh[i][1] + ua * math.sin(base))
        bend = 0.35 + 0.25 * sp + 0.3 * abs(swing) * (1 if s * swing < 0 else 0.2) - 0.2 * up
        k2 = base - facing * bend
        hand = (elb[0] + la * math.cos(k2), elb[1] + la * math.sin(k2))
        arms.append((elb, hand))
    P['arms'] = arms
    # 머리: 목 위, 시선 방향으로 돌고, 걸음 반동을 늦게 따라감
    neck = (chest[0] + facing * 0.01 * H, chest[1] - 0.04 * H)
    g = A.gaze(t, seed, spread=(0.7, 0.35))
    ex, ey = g['eye_x'], g['eye_y']
    if look_at is not None:
        ex = max(-1, min(1, (look_at[0] - neck[0]) / (0.5 * H))) * facing; ey = max(-1, min(1, (look_at[1] - neck[1]) / (0.5 * H)))
    hp = 0.5 * g['head_pitch'] * still + rx['head_pitch'] + 0.25 * ey
    hy_ = rx['head_yaw'] + 0.3 * ex
    bob_lag = A.follow(lambda q: (pose_core_y(q, walk, ground, a_, b_) if walk else 0.0), t, 0.07, 5) - (pose_core_y(t, walk, ground, a_, b_) if walk else 0.0)
    head_c = (neck[0] + facing * (0.02 * H + hp * 0.03 * H), neck[1] - 0.17 * H + bob_lag * 0.5)   # (떨림은 도트에서 깜빡이는 오류처럼 보여 뺌)
    P['neck'] = neck; P['head'] = head_c; P['head_tilt'] = 0.15 * shift * still - 0.6 * hp * 0.3; P['yaw'] = hy_; P['pitch'] = hp
    P['eye'] = (ex, ey)
    P['blink'] = A.blink(t, seed, tuple(b[1] + 0.05 for b in beats if b[0] in ('surprise', 'flinch')))
    P['face'] = rx['face'] or P['face']
    P['mouth'] = talk(t) if talk else 0.0
    # 머리카락 끝·후드 끈: 머리/가슴을 늦게 따라감
    hx_f = A.follow(lambda q: _head_x(q, walk, x, H, facing), t, 0.12, 6)
    P['hair_lag'] = (hx_f - _head_x(t, walk, x, H, facing)) + 0.0
    return P

def pose_core_y(t, walk, ground, a_, b_):
    """걸음 반동만 따로(머리 늦게 따라오기용)."""
    reach = (a_ + b_) * 0.965; px = walk.x(t); ys = []
    for i in (0, 1):
        fx, lift, st = foot_state(walk, t, i)
        if st: ys.append(ground - math.sqrt(max(1.0, reach * reach - (fx - px) ** 2)))
    return max(ys) if ys else ground - reach

def _head_x(t, walk, x, H, facing):
    return (walk.x(t) if walk else x)

# ---------------------------------------------------------------- 그리기
def _capsule(d, p0, p1, w, fill):
    d.line([p0, p1], fill=fill, width=max(1, int(round(w))))
    r = w / 2
    for p in (p0, p1): d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=fill)

class Canvas:
    """부위를 하나씩 그려 1px 외곽선 + 밝은 면/그늘을 붙임. 좌표는 본래 픽셀."""
    def __init__(self, W, H, line):
        self.W, self.H, self.line = W, H, np.array(line, np.float32)
        self.rgb = np.zeros((H, W, 3), np.float32); self.a = np.zeros((H, W), bool)
    def part(self, draw_fn, cols, light=(-1, -1), outline=True):
        m = Image.new('1', (self.W, self.H), 0); draw_fn(ImageDraw.Draw(m)); m = np.asarray(m, bool)
        if not m.any(): return m
        base, dark, lite = [np.array(c, np.float32) for c in cols]
        sh = np.zeros_like(m); sh[:-2, :-1] = m[2:, 1:]                       # 아래·오른쪽 2px 안쪽 = 그늘
        hl = np.zeros_like(m); hl[1:, 1:] = m[:-1, :-1]
        dark_m = m & ~sh; lite_m = m & ~hl & ~dark_m
        col = np.broadcast_to(base, self.rgb.shape).copy()
        col[dark_m] = dark; col[lite_m] = lite
        if outline:
            dil = m.copy(); dil[1:] |= m[:-1]; dil[:-1] |= m[1:]; dil[:, 1:] |= m[:, :-1]; dil[:, :-1] |= m[:, 1:]
            ring = dil & ~m; self.rgb[ring] = self.line; self.a |= ring
        self.rgb[m] = col[m]; self.a |= m
        return m
    def px(self, pts, col):
        for (x, y) in pts:
            x, y = int(round(x)), int(round(y))
            if 0 <= x < self.W and 0 <= y < self.H: self.rgb[y, x] = col; self.a[y, x] = True

def draw_rig(img, P, look=None, scale=1):
    """img(H,W,3 0..255)에 캐릭터를 그림. P = pose_at(...) 결과."""
    L = dict(LOOK, **(look or {})); Hh, Ww = img.shape[:2]; H = P['H']; f = P['facing']
    cx0 = int(P['pelvis'][0] - H); cy0 = int(P['head'][1] - 0.3 * H); cw, ch = int(2 * H), int(1.6 * H)
    sh = lambda p: (p[0] - cx0, p[1] - cy0)
    C = Canvas(cw, ch, L['line'])
    lw = 0.115 * H; aw = 0.088 * H
    # 먼 팔
    elb, hand = P['arms'][1]
    C.part(lambda d: _capsule(d, sh(P['shoulders'][1]), sh(elb), aw, 1), [tuple(int(v * 0.8) for v in c) for c in L['top']])
    C.part(lambda d: _capsule(d, sh(elb), sh(hand), aw * 0.9, 1), [tuple(int(v * 0.85) for v in c) for c in L['skin']])
    # 먼 다리
    def leg(i, dim):
        k = (lambda c: tuple(int(v * dim) for v in c))
        C.part(lambda d: _capsule(d, sh(P['hips'][i]), sh(P['knees'][i]), lw, 1), [k(c) for c in L['pants']])
        C.part(lambda d: _capsule(d, sh(P['knees'][i]), sh(P['feet'][i]), lw * 0.9, 1), [k(c) for c in L['pants']])
        fx, fy = sh(P['feet'][i]); toe = f * 0.12 * H; tip = 0.04 * H * P['foot_lift'][i]
        C.part(lambda d: d.polygon([(fx - f * 0.03 * H, fy - 0.05 * H), (fx + toe, fy - 0.035 * H - tip), (fx + toe, fy + 0.005 * H - tip), (fx - f * 0.035 * H, fy + 0.01 * H)], fill=1), [k(c) for c in L['shoe']])
    leg(1, 0.82)
    # 몸통(후드티): 골반~가슴 사다리꼴
    pl, ch_ = P['pelvis'], P['chest']; s0, s1 = P['shoulders']
    hb = 0.125 * H
    ta, tb = (s0[0] + f * 0.02 * H, s0[1] - 0.01 * H), (s1[0] - f * 0.03 * H, s1[1] - 0.01 * H)
    tr, tl_ = (ta, tb) if ta[0] >= tb[0] else (tb, ta)                       # 위 두 점을 x 순서로(뒤집혀 모래시계가 되지 않게)
    C.part(lambda d: d.polygon([sh((pl[0] - hb * 0.9, pl[1] + 0.02 * H)), sh((pl[0] + hb * 0.9, pl[1] + 0.02 * H)), sh(tr), sh(tl_)], fill=1), L['top'])
    C.part(lambda d: d.polygon([sh((pl[0] - hb * 0.8, pl[1] - 0.005 * H)), sh((pl[0] + hb * 0.8, pl[1] - 0.005 * H)),
                                sh((pl[0] + hb * 0.8, pl[1] + 0.045 * H)), sh((pl[0] - hb * 0.8, pl[1] + 0.045 * H))], fill=1), L['pants'])
    # 후드 주머니·끈(끈은 늦게 따라 흔들림)
    lag = P['hair_lag']
    cx_, cy_ = sh((ch_[0] + f * 0.03 * H, ch_[1] + 0.035 * H))
    C.px([(cx_ - 0.012 * H * k + lag * 0.3, cy_ + j) for k in (1, -1) for j in range(int(0.07 * H))], (250, 240, 236))
    # 후드 깃(목 둘레)
    nk = sh(P['neck']); C.part(lambda d: d.ellipse([nk[0] - 0.09 * H, nk[1] - 0.025 * H, nk[0] + 0.09 * H, nk[1] + 0.05 * H], fill=1), L['top'])
    # 가까운 다리
    leg(0, 1.0)
    # 머리
    hc = sh(P['head']); R = 0.165 * H; yaw = max(-1, min(1, P['yaw'])); pit = P['pitch']; tilt = P['head_tilt']
    C.part(lambda d: d.ellipse([hc[0] - R, hc[1] - R * 1.02, hc[0] + R, hc[1] + R * 0.98], fill=1), L['skin'])
    # 뒷머리·옆머리(얼굴 반대쪽으로), 늦게 따라오는 머리끝
    bx = hc[0] - f * R * (0.35 + 0.25 * yaw)
    C.part(lambda d: d.chord([hc[0] - R * 1.06, hc[1] - R * 1.12, hc[0] + R * 1.06, hc[1] + R * 0.5], 180, 360, fill=1), L['hair'])
    C.part(lambda d: d.ellipse([bx - R * 0.55, hc[1] - R * 0.85, bx + R * 0.45, hc[1] + R * 0.35], fill=1), L['hair'])
    tx_, ty_ = bx - f * R * 0.55 + lag * 0.8, hc[1] + R * 0.25            # 뒷머리 끝(목덜미): 몸보다 늦게 흔들림
    C.part(lambda d: d.polygon([(bx - f * R * 0.1, hc[1] - R * 0.2), (tx_ - f * R * 0.15, ty_ + R * 0.1), (bx + f * R * 0.2, hc[1] + R * 0.15)], fill=1), L['hair'])
    # 얼굴: 3/4 기준 얼굴 중심이 앞쪽으로, yaw·pitch로 이동
    fx_ = hc[0] + f * R * (0.28 + 0.3 * yaw); fy_ = hc[1] + R * (0.12 + 0.35 * pit) + tilt * R * 0.2
    face = P['face']; bl = P['blink']; ex, ey = P['eye']
    # 앞머리(얼굴 위 가림)
    C.part(lambda d: d.polygon([(hc[0] - R * 0.9, hc[1] - R * 0.55), (fx_ - f * R * 0.5, hc[1] - R * 0.32 + pit * R * 0.2), (fx_ + f * R * 0.05, hc[1] - R * 0.42),
                                (fx_ + f * R * 0.55, hc[1] - R * 0.36 + pit * R * 0.2), (hc[0] + f * R * 0.95, hc[1] - R * 0.6), (hc[0], hc[1] - R * 1.08)], fill=1), L['hair'])
    def eye(cx, cy, w, near):
        h = R * 0.36 * (1 - bl); ww = w
        if face == 'shock': h *= 1.25; ww *= 1.15
        if face == 'laugh' and bl < 0.5:
            C.px([(cx + i, cy - 1 - (1 if abs(i) < ww * 0.4 else 0)) for i in np.arange(-ww, ww + 0.1, 0.5)], L['eye']); return
        if h < 1.5:
            C.px([(cx + i, cy) for i in np.arange(-ww, ww + 0.1, 0.5)], L['eye']); return
        C.part(lambda d: d.ellipse([cx - ww, cy - h, cx + ww, cy + h], fill=1), (L['white'],) * 3, outline=False)
        pr = ww * (0.55 if face != 'shock' else 0.4)
        qx, qy = cx + ex * ww * 0.45 * f, cy + ey * h * 0.35
        C.part(lambda d: d.ellipse([qx - pr, qy - h * 0.8, qx + pr, qy + h * 0.8], fill=1), (L['eye'],) * 3, outline=False)
        C.px([(qx - pr * 0.3, qy - h * 0.35)], L['white'])                     # 눈 반짝
        C.px([(cx + i, cy - h - 0.6) for i in np.arange(-ww, ww + 0.1, 0.5)], L['line'])   # 윗눈꺼풀 선
    e1 = (fx_ + f * R * 0.32, fy_ - R * 0.08); e2 = (fx_ - f * R * 0.3, fy_ - R * 0.1)
    eye(*e1, R * 0.2, True); eye(*e2, R * 0.16 * (1 - 0.25 * yaw * f), False)
    # 눈썹
    by_ = {'neutral': (0, 0), 'shock': (-0.22, 0.05), 'laugh': (-0.08, -0.05), 'sad': (0.02, 0.28), 'angry': (0.06, -0.3), 'think': (-0.12, 0.15)}.get(face, (0, 0))
    for (ex_, ey_), w_, sgn in ((e1, R * 0.22, 1), (e2, R * 0.17, -1)):
        yb = ey_ - R * (0.5 - by_[0]); sl = by_[1] * sgn * f
        C.px([(ex_ + i, yb + sl * i / max(1, w_) * R * 0.25) for i in np.arange(-w_, w_ + 0.1, 0.5)], L['hair'][1])
    # 입
    mx, my = fx_ + f * R * 0.05, fy_ + R * 0.42; mo = P['mouth']
    shape = face
    if mo > 0.15 and face in ('neutral', 'think'): shape = 'talk'
    if shape == 'shock':
        C.part(lambda d: d.ellipse([mx - R * 0.12, my - R * 0.08, mx + R * 0.12, my + R * 0.22], fill=1), (L['mouth'],) * 3, outline=False)
    elif shape == 'laugh':
        C.part(lambda d: d.chord([mx - R * 0.25, my - R * 0.12, mx + R * 0.25, my + R * 0.3], 0, 180, fill=1), (L['mouth'],) * 3, outline=False)
        C.px([(mx + i, my + R * 0.18) for i in np.arange(-R * 0.1, R * 0.1, 0.5)], L['tongue'])
    elif shape == 'talk':
        h = R * (0.05 + 0.2 * mo)
        C.part(lambda d: d.ellipse([mx - R * 0.13, my - h * 0.4, mx + R * 0.13, my + h], fill=1), (L['mouth'],) * 3, outline=False)
    elif shape == 'sad':
        C.px([(mx + i, my + abs(i) * 0.25) for i in np.arange(-R * 0.16, R * 0.16, 0.5)], L['line'])
    else:
        C.px([(mx + i, my - (i * f > 0) * 0.6) for i in np.arange(-R * 0.13, R * 0.14, 0.5)], L['line'])
    if face in ('laugh', 'shock', 'think') or True:
        C.px([(e1[0] + f * R * 0.08 + i, e1[1] + R * 0.33) for i in range(-1, 2)], L['blush'])
    # 가까운 팔(몸 앞)
    elb, hand = P['arms'][0]
    C.part(lambda d: _capsule(d, sh(P['shoulders'][0]), sh(elb), aw, 1), L['top'])
    C.part(lambda d: _capsule(d, sh(elb), sh(hand), aw * 0.9, 1), L['skin'])
    hx, hy = sh(hand); C.part(lambda d: d.ellipse([hx - aw * 0.75, hy - aw * 0.7, hx + aw * 0.75, hy + aw * 0.8], fill=1), L['skin'])
    # 붙이기 + 발밑 그림자
    gy = int(round(max(P['feet'][0][1], P['feet'][1][1]))) + 1
    sx0 = int(min(P['feet'][0][0], P['feet'][1][0]) - 0.1 * H); sx1 = int(max(P['feet'][0][0], P['feet'][1][0]) + 0.12 * H)
    if 0 <= gy < Hh: img[gy, max(0, sx0):min(Ww, sx1)] *= 0.55
    ys, xs = np.nonzero(C.a); ty, tx = ys + cy0, xs + cx0; ok = (ty >= 0) & (ty < Hh) & (tx >= 0) & (tx < Ww)
    img[ty[ok], tx[ok]] = C.rgb[ys[ok], xs[ok]]
    return img
