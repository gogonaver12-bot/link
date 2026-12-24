"""애니메이터 — 영상 쇼츠 전용 움직임 모듈 (numpy만, 상태 없음).

모든 함수는 '시간 t(초)'만 보고 값을 돌려준다. 공장들이 프레임을 여러 프로세스로 나눠 그리기 때문에
앞 프레임을 기억하는 방식(누적 물리)은 쓰지 않는다. 같은 t → 항상 같은 결과.

묶음
  1. 이징·보간      ease_*, ramp, remap, Track(키프레임)
  2. 자연스러운 흔들림  vnoise, fbm, drift
  3. 2차 동작       spring_step, follow(늦게 따라오기), overlap, squash_stretch, settle
  4. 카메라         CamPath(키프레임 카메라, 최소 0.8초 이동, 미세 숨쉬기)
  5. 캐릭터         walk/run(속도 램프 → 위상 적분), idle, blink, gaze, react, talk_mouth
  6. 장면·넘김      PROFILES, plan_scenes(줄 → 4.5~5초 장면), transition(0.8초 부드러운 넘김)
  7. 박자          beat_hit, nearest_beat
정지 그림 검사는 stillcheck.py.
"""
import math, functools
import numpy as np

TAU = math.tau

# ============================================================ 1. 이징·보간
def clamp01(x):
    return 0.0 if x <= 0 else 1.0 if x >= 1 else float(x)

def ramp(x, a, b):
    """x가 a→b 구간에서 0→1 (밖은 0 또는 1)."""
    return clamp01((x - a) / (b - a)) if b != a else float(x >= b)

def remap(x, a, b, c, d):
    return c + (d - c) * ramp(x, a, b)

def lerp(a, b, k):
    if isinstance(a, (tuple, list, np.ndarray)):
        return np.asarray(a, float) * (1 - k) + np.asarray(b, float) * k
    return a + (b - a) * k

def ease_linear(x): return clamp01(x)
def ease_smooth(x): x = clamp01(x); return x * x * (3 - 2 * x)                       # smoothstep
def ease_smoother(x): x = clamp01(x); return x * x * x * (x * (6 * x - 15) + 10)       # 시작·끝 가속도까지 0
def ease_in(x): x = clamp01(x); return x * x * x
def ease_out(x): x = clamp01(x); return 1 - (1 - x) ** 3
def ease_inout(x):
    x = clamp01(x); return 4 * x * x * x if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2
def ease_out_back(x, s=1.4):
    """끝에서 살짝 넘쳤다 돌아옴(오버슈트)."""
    x = clamp01(x) - 1; return 1 + x * x * ((s + 1) * x + s)
def ease_in_back(x, s=1.4):
    """시작 전에 살짝 반대로(예비 동작)."""
    x = clamp01(x); return x * x * ((s + 1) * x - s)
def ease_inout_back(x, s=1.2):
    x = clamp01(x); s2 = s * 1.525
    return ((2 * x) ** 2 * ((s2 + 1) * 2 * x - s2)) / 2 if x < 0.5 else ((2 * x - 2) ** 2 * ((s2 + 1) * (2 * x - 2) + s2) + 2) / 2

def spring_step(t, freq=2.2, zeta=0.45):
    """0에서 1로 튀어 가는 스프링(감쇠 진동) 계단 응답. t<0이면 0. freq=초당 진동수, zeta<1이면 출렁임."""
    if t <= 0: return 0.0
    w = TAU * freq
    if zeta >= 1:
        return 1 - (1 + w * t) * math.exp(-w * t)
    wd = w * math.sqrt(1 - zeta * zeta)
    return 1 - math.exp(-zeta * w * t) * (math.cos(wd * t) + zeta / math.sqrt(1 - zeta * zeta) * math.sin(wd * t))

EASES = {'linear': ease_linear, 'smooth': ease_smooth, 'smoother': ease_smoother, 'in': ease_in, 'out': ease_out,
         'inout': ease_inout, 'back': ease_out_back, 'anticipate': ease_in_back, 'inout_back': ease_inout_back}

class Track:
    """키프레임 트랙. keys = [(t, 값, 이징이름), ...] — 이징은 '그 키로 들어가는' 구간에 씀.
    값은 숫자 또는 튜플. 이징 'spring'은 키 시간에 도착한 뒤 출렁이며 멈춤."""
    def __init__(self, keys, default_ease='smoother'):
        ks = []
        for k in keys:
            t, v = k[0], k[1]; e = k[2] if len(k) > 2 else default_ease
            ks.append((float(t), np.asarray(v, float) if isinstance(v, (tuple, list)) else float(v), e))
        self.keys = sorted(ks, key=lambda k: k[0])
    def at(self, t):
        ks = self.keys
        if t <= ks[0][0]: return ks[0][1]
        for (t0, v0, _), (t1, v1, e) in zip(ks, ks[1:]):
            if t < t1 or (e == 'spring' and t < t1 + 1.2):
                if e == 'spring':
                    k = spring_step(t - t0, freq=1.6 / max(0.2, t1 - t0), zeta=0.5)
                else:
                    k = EASES[e]((t - t0) / max(1e-6, t1 - t0))
                return lerp(v0, v1, k)
        return ks[-1][1]
    def min_move(self):
        """값이 바뀌는 구간 중 제일 짧은 길이(초). 카메라는 0.8초 이상이어야 '컷처럼' 안 보임."""
        d = [t1 - t0 for (t0, v0, _), (t1, v1, _) in zip(self.keys, self.keys[1:]) if np.any(np.abs(np.asarray(v1) - np.asarray(v0)) > 1e-9)]
        return min(d) if d else float('inf')

# ============================================================ 2. 자연스러운 흔들림
def _h(i, seed):
    x = (int(i) * 374761393 + int(seed) * 668265263) & 0xFFFFFFFF
    x = ((x ^ (x >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((x ^ (x >> 16)) & 0xFFFF) / 32767.5 - 1.0

def vnoise(t, seed=0):
    """부드러운 1D 값 노이즈, -1..1, 1초에 대략 한 번 방향이 바뀜."""
    i = math.floor(t); f = t - i; f = f * f * f * (f * (f * 6 - 15) + 10)
    return _h(i, seed) * (1 - f) + _h(i + 1, seed) * f

def fbm(t, seed=0, octaves=3):
    s, a, fr, n = 0.0, 1.0, 1.0, 0.0
    for o in range(octaves):
        s += a * vnoise(t * fr, seed + o * 17); n += a; a *= 0.5; fr *= 2.03
    return s / n

def drift(t, amp=1.0, speed=0.35, seed=0):
    """손으로 든 카메라 같은 아주 느린 흔들림(2축)."""
    return amp * fbm(t * speed, seed), amp * fbm(t * speed, seed + 101)

# ============================================================ 3. 2차 동작
def follow(fn, t, lag=0.12, n=10):
    """fn(t)를 lag초쯤 늦게, 부드럽게 따라감(머리카락·꼬리·안테나·옷자락). 상태 없이 과거 샘플 가중 평균."""
    if lag <= 0: return fn(t)
    dt = lag * 3.0 / n; ws = 0.0; acc = None
    for i in range(n):
        w = math.exp(-(i * dt) / lag); v = np.asarray(fn(t - i * dt), float)
        acc = v * w if acc is None else acc + v * w; ws += w
    r = acc / ws
    return float(r) if np.ndim(r) == 0 else r

def overlap(fn, t, delay=0.06):
    """같은 동작을 조금 늦게(겹침 동작). 팔이 몸보다, 손이 팔보다 늦게."""
    return fn(t - delay)

def settle(t, t0, amp=1.0, freq=3.0, zeta=0.35):
    """t0에 충격을 받은 뒤 출렁이다 멈추는 값(착지·멈춤·부딪힘 뒤 흔들림). 0에서 시작해 0으로 돌아옴."""
    u = t - t0
    if u <= 0: return 0.0
    w = TAU * freq; wd = w * math.sqrt(max(1e-6, 1 - zeta * zeta))
    return amp * math.exp(-zeta * w * u) * math.sin(wd * u)

def squash_stretch(v, k=0.25, limit=0.35):
    """속도/충격 v(-1..1, +면 늘어남) → (가로배율, 세로배율). 부피 유지."""
    s = 1 + max(-limit, min(limit, k * v))
    return 1 / math.sqrt(s), s

def anticipate_move(t, t0, t1, a, b, antic=0.12, over=0.10):
    """a→b 이동: t0 전에 반대쪽으로 살짝 움츠렸다가(예비), t1에서 살짝 넘치고(오버슈트) 자리 잡음."""
    if t < t0 - 0.18:
        return a
    d = np.asarray(b, float) - np.asarray(a, float) if not np.isscalar(a) else b - a
    if t < t0:   # 예비 동작
        return lerp(a, a - d * antic, ease_smooth(ramp(t, t0 - 0.18, t0)))
    k = (t - t0) / max(1e-6, t1 - t0)
    if k <= 1:
        return lerp(a - d * antic, b, ease_out_back(k, 1.0 + over * 10))
    return lerp(a, b, 1.0 + settle(t, t1, over, 2.5, 0.4))

# ============================================================ 4. 카메라
class CamPath:
    """키프레임 카메라(cx, cy, zoom, rot). 키 사이는 smootherstep, 미세 숨쉬기(drift) 포함.
    규칙: 이동은 최소 0.8초, 박 위에서 시작해 박 위에서 끝나게 키를 고른다.
    주의: 카메라만 움직이고 그림 속은 멈춰 있으면 '정지 그림'으로 판정된다 — 그림 속 무언가도 항상 움직여야 함."""
    MIN_MOVE = 0.8
    def __init__(self, keys, breathe=0.004, seed=0):
        """keys = [(t, (cx, cy, zoom, rot)[, ease]), ...]"""
        self.tr = Track(keys); self.breathe = breathe; self.seed = seed
        mm = self.tr.min_move()
        if mm < self.MIN_MOVE - 1e-6:
            raise ValueError(f'카메라 이동이 {mm:.2f}초 — 최소 {self.MIN_MOVE}초(빠른 이동은 컷처럼 보임)')
    def at(self, t):
        cx, cy, z, r = self.tr.at(t)
        dx, dy = drift(t, 1.0, 0.3, self.seed)
        return cx + dx * self.breathe * 60, cy + dy * self.breathe * 60, z * (1 + self.breathe * fbm(t * 0.25, self.seed + 7)), r

def warp_view(img, cx, cy, zoom, rot=0.0, nearest=False):
    """그림 배열(H,W,C)을 카메라(가운데 기준 비율 cx,cy ∈ -0.5..0.5, zoom≥1, rot 라디안)로 다시 뽑기."""
    H, W = img.shape[:2]
    ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
    x = (xs - W / 2) / zoom; y = (ys - H / 2) / zoom
    if rot:
        c, s = math.cos(-rot), math.sin(-rot); x, y = x * c - y * s, x * s + y * c
    x = x + W / 2 + cx * W; y = y + H / 2 + cy * H
    if nearest:
        xi = np.clip(np.round(x).astype(int), 0, W - 1); yi = np.clip(np.round(y).astype(int), 0, H - 1)
        return img[yi, xi]
    x0 = np.clip(np.floor(x).astype(int), 0, W - 2); y0 = np.clip(np.floor(y).astype(int), 0, H - 2)
    fx = np.clip(x - x0, 0, 1)[..., None]; fy = np.clip(y - y0, 0, 1)[..., None]
    a = img[y0, x0] * (1 - fx) + img[y0, x0 + 1] * fx; b = img[y0 + 1, x0] * (1 - fx) + img[y0 + 1, x0 + 1] * fx
    return (a * (1 - fy) + b * fy).astype(img.dtype)

# ============================================================ 5. 캐릭터
def _trap_integral(t, t0, t1, up, down):
    """속도 0→1(up초)→1→0(down초) 사다리꼴의 0..t 적분(이동량, 단위: 최고속도·초)."""
    def F(x):
        if x <= t0: return 0.0
        a = t0 + up; b = t1 - down
        if x <= a: return (x - t0) ** 2 / (2 * up)
        s = up / 2
        if x <= b: return s + (x - a)
        s += b - a
        if x <= t1: u = x - b; return s + u - u * u / (2 * down)
        return s + down / 2
    return F(t)

def speed_trap(t, t0, t1, up=0.35, down=0.45):
    """사다리꼴 속도(0..1). 걷기 시작·멈춤이 갑자기가 아니라 0.35/0.45초에 걸쳐."""
    up = min(up, (t1 - t0) / 2); down = min(down, (t1 - t0) / 2)
    if t <= t0 or t >= t1: return 0.0
    if t < t0 + up: return ease_smooth((t - t0) / up)
    if t > t1 - down: return ease_smooth((t1 - t) / down)
    return 1.0

def walk(t, t0=-1e9, t1=1e9, cadence=1.9, amp=0.6, up=0.35, down=0.45, run=False, seed=0):
    """걷기/달리기 한 벌(리그와 무관한 숫자). cadence = 초당 걸음 주기(왼+오 한 번).
    돌려주는 값(라디안/비율): phase, speed, dist(이동량, 최고속도·초 단위), leg_l, leg_r, knee_l, knee_r,
    arm_l, arm_r, bob(몸 높이, 걸음 닿을 때 가장 낮음), sway(좌우 쏠림), lean(앞 기울기), head_pitch(머리 반대 끄덕임).
    걷기 시작·멈춤에 속도가 램프로 붙고, 걸음 폭도 속도에 비례해 자연스럽게 줄었다 늘었다 함."""
    if t1 - t0 > 1e8: sp = 1.0; dist = t; up = down = 0
    else: sp = speed_trap(t, t0, t1, up, down); dist = _trap_integral(t, t0, t1, min(up, (t1 - t0) / 2), min(down, (t1 - t0) / 2))
    if run: cadence *= 1.45; amp *= 1.55
    ph = (dist * cadence + 0.25 * (seed % 4)) % 1.0
    s = math.sin(TAU * ph); s_arm = math.sin(TAU * (ph - 0.04))   # 팔은 다리보다 살짝 늦게(겹침)
    A = amp * (0.25 + 0.75 * sp) * min(1.0, sp / 0.2)   # 속도 0으로 갈 때 다리도 0으로(멈출 때 툭 끊김 방지)
    bob_amp = (0.14 if not run else 0.24) * sp   # 걸음 닿을 때 몸 높이의 약 3~5% 내려감
    bob = bob_amp * (abs(math.cos(TAU * ph)) - 0.5) * 2 if not run else bob_amp * (abs(math.cos(TAU * ph)) ** 0.6 - 0.4)
    return dict(phase=ph, speed=sp, dist=dist,
                leg_l=A * s, leg_r=-A * s,
                knee_l=A * 1.2 * max(0.0, -math.sin(TAU * ph - 0.6)), knee_r=A * 1.2 * max(0.0, math.sin(TAU * ph - 0.6)),
                arm_l=-A * 0.8 * s_arm, arm_r=A * 0.8 * s_arm,
                bob=bob, sway=0.04 * sp * math.sin(TAU * ph / 1.0 + 0.5) * (1 if not run else 0.5),
                lean=(0.04 if not run else 0.2) * sp + 0.05 * (speed_trap(t + 0.12, t0, t1, up, down) - sp),
                head_pitch=-0.4 * bob)

def idle(t, seed=0, energy=1.0):
    """가만히 서 있을 때도 살아 있게: 숨쉬기(약 4초 주기), 3~5초마다 체중 옮기기, 고개 미세 움직임.
    (제미나이 평가 12-23: 너무 작으면 '멈춘 화면'으로 보임 → 몸 높이의 1~2%는 움직이게)"""
    br = math.sin(TAU * t / (3.6 + 0.6 * (seed % 3)) + seed)
    shift = math.sin(TAU * t / (4.2 + seed % 2) + seed * 1.7); shift = math.copysign(abs(shift) ** 0.6, shift)   # 한쪽에 머물다 옮김
    return dict(breath=br * 0.5 + 0.5, bob=0.05 * br * energy, chest=0.03 * br * energy,
                sway=(0.05 * shift + 0.02 * fbm(t * 0.3, seed)) * energy, head_yaw=0.14 * fbm(t * 0.35, seed + 3) * energy,
                head_pitch=0.06 * fbm(t * 0.3, seed + 5) * energy, arm_l=0.08 * br * energy, arm_r=0.08 * br * energy)

@functools.lru_cache(maxsize=64)
def _blink_times(seed, horizon=120.0):
    rng = np.random.default_rng(1000 + seed); t = rng.uniform(0.3, 2.0); out = []
    while t < horizon:
        out.append(t)
        if rng.random() < 0.15: out.append(t + rng.uniform(0.22, 0.32))   # 두 번 연속 깜빡
        t += float(np.clip(rng.lognormal(math.log(3.2), 0.45), 1.4, 7.0))
    return tuple(out)

def blink(t, seed=0, force_at=()):
    """눈꺼풀 닫힘 0(뜸)..1(감음). 간격이 2~6초로 불규칙, 가끔 두 번 연속. 감기 0.05초, 유지 0.03초, 뜨기 0.09초.
    force_at = 강제로 깜빡일 시각들(놀람 직후, 장면 시작 등)."""
    best = 0.0
    for b in tuple(_blink_times(seed)) + tuple(force_at):
        u = t - b
        if u < -0.08 or u > 0.26: continue
        if u < 0: v = ease_in((u + 0.07) / 0.07)          # 감기 0.07초
        elif u < 0.06: v = 1.0                            # 감은 채 0.06초(초당 10장으로 봐도 보이게)
        else: v = 1 - ease_out((u - 0.06) / 0.12)         # 뜨기 0.12초
        best = max(best, v)
    return best

def gaze(t, seed=0, spread=(0.35, 0.18), hold=(0.6, 2.2)):
    """시선(눈) x,y -1..1 과 고개 yaw,pitch. 눈이 먼저 빠르게(0.07초) 움직이고 고개는 0.18초 늦게 절반만 따라감."""
    rng = np.random.default_rng(500 + seed)
    ts, pts = [0.0], [(0.0, 0.0)]
    while ts[-1] < t + 1:
        ts.append(ts[-1] + rng.uniform(*hold)); pts.append((rng.uniform(-1, 1) * spread[0], rng.uniform(-1, 1) * spread[1]))
    def eye(tt):
        i = max(0, np.searchsorted(ts, tt) - 1)
        k = ease_out(ramp(tt, ts[i], ts[i] + 0.07)); p0 = pts[max(0, i - 1)]; p1 = pts[i]
        return (lerp(p0[0], p1[0], k), lerp(p0[1], p1[1], k))
    ex, ey = eye(t); hx, hy = follow(lambda q: np.array(eye(q)), t, 0.18, 8)
    return dict(eye_x=ex, eye_y=ey, head_yaw=hx * 0.55, head_pitch=hy * 0.5)

def react_many(beats, t):
    """반응 여러 개를 이어 붙임: beats = [(종류, 시작초[, 세기]), ...] → react 값 합(얼굴은 가장 최근 것)."""
    tot = dict(lift=0.0, squash=0.0, lean=0.0, head_pitch=0.0, head_yaw=0.0, arms=0.0, shake=0.0, face=None)
    for b in sorted(beats, key=lambda b: b[1]):
        z = react(b[0], t, b[1], b[2] if len(b) > 2 else 1.0)
        for k in tot:
            if k == 'face':
                if z['face']: tot['face'] = z['face']
            else: tot[k] += z[k]
    return tot

def react(kind, t, t0, strength=1.0):
    """반응 동작. t0 = 반응 시작 시각. 돌려주는 값(없으면 0):
    lift(몸 위로), squash(세로 배율-1), lean(뒤로+/앞으로-), head_pitch, head_yaw, arms(팔 들기 0..1), shake(떨림), face(표정 이름)
    kind: surprise(움찔→펄쩍→출렁 멈춤), laugh(어깨 들썩, 점점 잦아듦), sad(축 처짐), nod, no(도리도리), flinch(움찔 뒤로), cheer(만세), think(고개 갸웃), look(둘러보기), point(가리키기)"""
    u = t - t0; z = dict(lift=0.0, squash=0.0, lean=0.0, head_pitch=0.0, head_yaw=0.0, arms=0.0, shake=0.0, face=None)
    if u < -0.25: return z
    S = strength
    if kind == 'surprise':
        antic = ease_smooth(ramp(u, -0.22, 0.0)) * (1 - ease_smooth(ramp(u, 0.0, 0.07)))   # 0.22초 움츠림(초당 10장으로 봐도 2장 이상 보이게)
        pop = spring_step(u, 2.4, 0.38)
        z.update(lift=S * (0.35 * pop * math.exp(-max(0, u) * 1.4) - 0.18 * antic), squash=S * (-0.2 * antic + 0.12 * settle(u, 0, 1, 3.2, 0.35)),
                 lean=S * 0.18 * pop * math.exp(-max(0, u) * 0.9), head_pitch=-S * 0.25 * pop * math.exp(-max(0, u) * 0.8) + S * 0.12 * antic,
                 arms=S * (0.75 * ease_out_back(ramp(u, 0.03, 0.42), 1.4) * (1 - ease_inout(ramp(u, 1.0, 1.8))) - 0.25 * antic),   # 팔도 먼저 살짝 내렸다가 0.4초에 걸쳐 올림(1프레임에 확 올라가 보이지 않게)
                 shake=S * 0.03 * ramp(u, 0.25, 0.4) * math.exp(-max(0, u - 0.4) * 2.5), face='shock' if u > 0 else None)
    elif kind == 'laugh':
        env = ramp(u, 0, 0.15) * math.exp(-max(0, u) * 0.55)
        z.update(lift=S * 0.08 * env * abs(math.sin(u * 15)), lean=S * 0.12 * env + S * 0.06 * env * math.sin(u * 7.5),
                 head_pitch=-S * 0.15 * env, squash=S * 0.05 * env * math.sin(u * 15), face='laugh' if u > 0 else None)
    elif kind == 'sad':
        k = ease_inout(ramp(u, 0, 0.9))
        z.update(lift=-S * 0.12 * k, lean=-S * 0.15 * k, head_pitch=S * 0.35 * k + 0.03 * math.sin(u * 1.6), arms=-0.1 * k, face='sad' if u > 0 else None)
    elif kind == 'nod':
        z.update(head_pitch=S * 0.22 * math.sin(max(0, u) * 9) * math.exp(-max(0, u) * 2.2))
    elif kind == 'no':
        z.update(head_yaw=S * 0.35 * math.sin(max(0, u) * 11) * math.exp(-max(0, u) * 1.8))
    elif kind == 'flinch':
        p = spring_step(u, 3.5, 0.4) * math.exp(-max(0, u) * 1.6)
        z.update(lean=S * 0.3 * p, lift=-S * 0.06 * p, squash=-S * 0.08 * p, arms=S * 0.5 * p, shake=S * 0.02 * math.exp(-max(0, u) * 4), face='shock' if u > 0 else None)
    elif kind == 'cheer':
        p = spring_step(u, 2.0, 0.4)
        z.update(lift=S * 0.25 * abs(math.sin(max(0, u) * 7)) * math.exp(-max(0, u) * 0.6), arms=S * p, squash=S * 0.06 * settle(u, 0, 1, 3.5, 0.3), face='laugh' if u > 0 else None)
    elif kind == 'look':   # 고개를 크게 돌려 둘러보고 돌아옴(서 있는 구간에 넣는 연기)
        k = ease_inout(ramp(u, 0, 0.45)) - ease_inout(ramp(u, 1.1, 1.6))
        z.update(head_yaw=S * 0.45 * k + S * 0.06 * settle(u, 0.45, 1, 2.5, 0.4), head_pitch=-S * 0.08 * k, lean=S * 0.04 * k)
    elif kind == 'point':  # 한쪽 팔로 가리키기(예비 동작 → 0.35초 뻗기 → 살짝 출렁)
        a_ = ease_smooth(ramp(u, -0.12, 0.0)) * (1 - ease_smooth(ramp(u, 0.0, 0.1)))
        down = 1 - ease_inout(ramp(u, 1.3, 1.9))   # 1.3초 가리킨 뒤 0.6초에 걸쳐 팔을 내림
        z.update(arms=S * (0.55 * ease_out_back(ramp(u, 0.02, 0.37), 1.3) * down - 0.15 * a_), head_pitch=-S * 0.12 * ease_out(ramp(u, 0, 0.3)) * down, lean=S * 0.05 * ease_out(ramp(u, 0, 0.4)) * down)
    elif kind == 'think':
        k = ease_inout(ramp(u, 0, 0.6))
        z.update(head_yaw=S * 0.18 * k, head_pitch=S * 0.12 * k + 0.02 * math.sin(u * 2), arms=0.3 * k)
    return z

def envelope(samples, sr, fps=30, attack=0.025, release=0.09):
    """목소리 파형 → 프레임별 입 벌림 0..1 (빨리 열리고 천천히 닫힘)."""
    x = np.abs(np.asarray(samples, np.float32)); hop = int(sr / fps)
    n = max(1, len(x) // hop); rms = np.sqrt(np.mean(x[:n * hop].reshape(n, hop) ** 2, axis=1) + 1e-12)
    ref = np.percentile(rms, 95) + 1e-9; v = np.clip(rms / ref, 0, 1) ** 0.7
    out = np.zeros_like(v); a = 1 - math.exp(-1 / (fps * attack)); r = 1 - math.exp(-1 / (fps * release))
    for i in range(1, len(v)):
        out[i] = out[i - 1] + (v[i] - out[i - 1]) * (a if v[i] > out[i - 1] else r)
    return out

def talk_mouth(t, env=None, fps=30, t0=0.0):
    """입 벌림 0..1. env(프레임 배열)가 있으면 그걸, 없으면 말하는 듯한 리듬(음절 약 5.5회/초)."""
    if env is not None:
        i = int((t - t0) * fps); return float(env[i]) if 0 <= i < len(env) else 0.0
    if t < t0: return 0.0
    v = 0.5 + 0.5 * math.sin(TAU * 5.5 * (t - t0)) ; g = 0.6 + 0.4 * vnoise((t - t0) * 2.3, 9)
    return clamp01(v * g * (0.6 + 0.4 * abs(vnoise((t - t0) * 0.9, 4))))

# ============================================================ 6. 장면·넘김
PROFILES = {
    # 민님 말 "화면전환이 너무빨라" → 장면 약 4.5~5초, 넘김 0.8초 부드럽게
    'dot_principle': dict(scene_min=4.5, scene_max=5.0, transition=0.8, hard_cut_ok=False, min_shot=4.0),
    'whatif':        dict(scene_min=4.5, scene_max=5.0, transition=0.8, hard_cut_ok=False, min_shot=4.0),
    'roblox':        dict(scene_min=4.5, scene_max=5.0, transition=0.8, hard_cut_ok=False, min_shot=4.0),
    # 몸 상식 과학 = 참고 쇼츠(뇌전구) 속도: 23.4초 컷 18개, 평균 1.3초. 컷은 빨라도 각 컷 안은 계속 움직임
    'body_science':  dict(scene_min=0.9, scene_max=2.2, transition=0.12, hard_cut_ok=True, min_shot=0.6),
}

def plan_scenes(spans, total, profile='dot_principle'):
    """자막 줄 시간들 [(시작, 끝), ...] → 장면 경계 [(시작, 끝, [줄 번호...]), ...].
    줄을 이어 붙여 scene_min~scene_max(초)가 되게 묶는다(가장 가까운 줄 경계에서 자름)."""
    P = PROFILES[profile]; lo, hi = P['scene_min'], P['scene_max']; mid = (lo + hi) / 2
    starts = [a for a, b in spans] + [total]
    scenes, cur, cs = [], [], 0.0
    for i in range(len(spans)):
        cur.append(i); end = starts[i + 1]
        dur = end - cs
        nxt = (starts[i + 2] - cs) if i + 2 < len(starts) else None
        if dur >= lo and (nxt is None or nxt > hi or abs(dur - mid) <= abs(nxt - mid)):
            scenes.append((cs, end, cur)); cur, cs = [], end
    if cur:
        if scenes and (total - cs) < lo * 0.6:
            a, _, ids = scenes.pop(); scenes.append((a, total, ids + cur))
        else:
            scenes.append((cs, total, cur))
    return scenes

def scene_at(T, scenes):
    for i, (a, b, *_) in enumerate(scenes):
        if a <= T < b or i == len(scenes) - 1 and T >= a: return i
    return 0

def transition_weight(T, cut, dur=0.8):
    """장면 경계 cut 주변 dur초 동안의 섞임 0..1 (가운데가 cut). None이면 넘김 구간 아님."""
    a = cut - dur / 2
    if not (a <= T < a + dur): return None
    return ease_smoother((T - a) / dur)

_BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], float) / 16 + 1 / 32

def transition(prev, new, p, kind='push', direction=1):
    """두 장면 그림(H,W,3 float 또는 uint8) 섞기. p=0..1(이미 이징된 값 권장).
    push: 앞 장면이 살짝 확대되며 빠지고 새 장면이 살짝 큰 상태에서 제자리로 + 섞임(기본, 실사·3D)
    dither: push와 같은 움직임에 도트 디더 섞임(도트 그림 — 반투명 섞임 대신 칸이 바뀜)
    slide: 옆으로 밀어내기(카메라가 옆으로 도는 느낌, 같은 세계 안 이동)
    flash: 흰 번쩍(박 강세에만, 0.25초 이하)"""
    prev = np.asarray(prev, np.float32); new = np.asarray(new, np.float32); H, W = new.shape[:2]
    if kind in ('push', 'dither'):
        nn = kind == 'dither'
        a = warp_view(prev, 0, 0, 1 + 0.35 * p, 0, nn); b = warp_view(new, 0, 0, 1.15 - 0.15 * p, 0, nn)
        if nn:
            th = np.tile(_BAYER, (H // 4 + 1, W // 4 + 1))[:H, :W]
            return np.where((th < p)[..., None], b, a)
        return a * (1 - p) + b * p
    if kind == 'slide':
        off = int(round(W * p)) * direction
        out = np.empty_like(new)
        if direction > 0:
            out[:, :W - off] = prev[:, off:]; out[:, W - off:] = new[:, :off]
        else:
            off = -off; out[:, off:] = prev[:, :W - off]; out[:, :off] = new[:, W - off:]
        return out
    if kind == 'flash':
        m = 1 - abs(2 * p - 1); base = prev if p < 0.5 else new
        hi = 255.0 if base.max() > 1.5 else 1.0
        return base * (1 - m * 0.85) + hi * m * 0.85
    raise ValueError(kind)

# ============================================================ 7. 박자
def beat_hit(t, beats, decay=0.12, pre=0.0):
    """가장 최근 박에서의 강세 1→0 (지수 감소). pre>0이면 박 직전 미리 살짝 올라옴."""
    if not len(beats): return 0.0
    i = int(np.searchsorted(beats, t + pre, 'right')) - 1
    if i < 0: return 0.0
    return math.exp(-max(0.0, t - beats[i]) / decay)

def nearest_beat(t, beats):
    if not len(beats): return t
    i = int(np.argmin(np.abs(np.asarray(beats) - t))); return float(beats[i])
