"""도트(픽셀) 캐릭터 인형 — 만약에·도트 원리 같은 도트 화면에서 사람을 움직일 때.
옆모습(걷기·달리기)과 반응·표정·눈 깜빡임·시선·입 모양을 animator 값으로 그림. 계단 없이 또렷한 도트(안티에일리어싱 없음) + 어두운 외곽선.

  pose = puppet_pose(t, walk=dict(t0=, t1=, ...) 또는 None, react=(종류, 시작초) 또는 None, talk=env 또는 None, seed=)
  draw_puppet(img, x, y_foot, height_px, pose, look=LOOK_DEFAULT, facing=1)
img = (H, W, 3) float 0..255 (만약에 그림 배열 그대로).
"""
import math, os, sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import animator as A

LOOK_DEFAULT = dict(skin=(242, 200, 160), hair=(42, 26, 16), shirt=(230, 80, 70), pants=(42, 48, 80), shoe=(16, 16, 24), line=(10, 6, 24), eye=(16, 12, 20))

def puppet_pose(t, walk=None, react=None, talk=None, talk_t0=0.0, seed=0, run=False):
    """시간 t의 인형 자세(라디안·비율). walk = dict(t0, t1[, cadence, amp]) — 그 구간에만 걷고 앞뒤는 서 있음."""
    p = dict(leg_l=0.0, leg_r=0.0, knee_l=0.0, knee_r=0.0, arm_l=0.0, arm_r=0.0, elbow=0.25, bob=0.0, lean=0.0,
             head_pitch=0.0, head_yaw=0.0, squash=0.0, blink=0.0, eye_x=0.0, eye_y=0.0, mouth=0.0, face='neutral', arms_up=0.0, speed=0.0, dist=0.0)
    if walk:
        w = A.walk(t, walk['t0'], walk['t1'], cadence=walk.get('cadence', 1.9), amp=walk.get('amp', 0.6), run=run, seed=seed)
        for k in ('leg_l', 'leg_r', 'knee_l', 'knee_r', 'arm_l', 'arm_r', 'bob', 'lean', 'head_pitch', 'speed', 'dist'): p[k] = w[k]
        p['squash'] += -0.04 * w['speed'] * max(0.0, -w['bob'] / 0.14)   # 발 닿을 때 몸이 살짝 눌림
        p['head_pitch'] += A.follow(lambda q_: A.walk(q_, walk['t0'], walk['t1'], cadence=walk.get('cadence', 1.9))['bob'], t, 0.08, 6) * 1.5   # 머리는 몸보다 살짝 늦게 끄덕
        p['lean'] += A.settle(t, walk['t1'], 0.14, 2.0, 0.35); p['head_pitch'] += A.settle(t, walk['t1'] + 0.06, 0.12, 2.0, 0.35)
    still = p['speed'] < 0.05
    if still:
        idl = A.idle(t, seed); g = A.gaze(t, seed, spread=(0.6, 0.35))
        p['bob'] += idl['bob'] * 1.6; p['arm_l'] += idl['arm_l'] * 2; p['arm_r'] -= idl['arm_r'] * 2; p['lean'] += idl['sway'] * 1.5
        p['head_pitch'] += g['head_pitch'] * 0.4 + idl['head_pitch']; p['eye_x'], p['eye_y'] = g['eye_x'], g['eye_y']
    force = ()
    if react:
        beats = react if isinstance(react[0], (list, tuple)) else [react]   # 여러 반응 이어 붙이기
        z = A.react_many(beats, t); react = max([b for b in beats if b[1] <= t] or [beats[0]], key=lambda b: b[1])
        p['bob'] += z['lift']; p['lean'] -= z['lean'] * 0.8; p['head_pitch'] += z['head_pitch']; p['squash'] += z['squash']
        p['arms_up'] = z['arms']   # 음수 = 올리기 전 살짝 내림(예비 동작); p['head_yaw'] += z['head_yaw']
        if z['face']: p['face'] = z['face']
        if react[0] == 'surprise' and t > react[1]: p['eye_y'] = -0.6
        force = (react[1] + 0.05,)
    p['blink'] = A.blink(t, seed, force)
    if talk is not None:
        p['mouth'] = A.talk_mouth(t, talk if not isinstance(talk, bool) else None, t0=talk_t0)
    return p

def _limb(d, a, b, w, fill, line):
    d.line([a, b], fill=line, width=w + 2); d.ellipse([b[0] - (w + 2) / 2, b[1] - (w + 2) / 2, b[0] + (w + 2) / 2, b[1] + (w + 2) / 2], fill=line)
    d.line([a, b], fill=fill, width=w); d.ellipse([b[0] - w / 2, b[1] - w / 2, b[0] + w / 2, b[1] + w / 2], fill=fill)

def draw_puppet(img, x, y_foot, height, pose, look=None, facing=1):
    """img에 인형을 그림. height = 머리끝~발 픽셀(28 이상 권장). facing 1=오른쪽, -1=왼쪽."""
    L = dict(LOOK_DEFAULT, **(look or {})); P = pose; s = height / 48.0
    pad = int(height * 0.8); size = (int(height * 1.6), int(height * 1.6))
    lay = Image.new('RGBA', size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    ox, oy = size[0] / 2, size[1] - pad * 0.15
    sx_, sy_ = A.squash_stretch(P['squash'] * 4, 1.0, 0.25)
    bob = P['bob'] * 20 * s
    def pt(px, py):   # 인형 좌표(오른쪽 보는 기준, 발=0, 위가 -) → 레이어
        return (ox + px * facing * sx_, oy + py * sy_ - bob)
    hip = (0.0, -22 * s); leg1 = 12 * s; leg2 = 11 * s
    lw = max(2, int(round(5 * s))); aw = max(2, int(round(4 * s)))
    lean = P['lean'] * 1.0
    def rot(o, ang, ln):
        return (o[0] + math.sin(ang) * ln, o[1] + math.cos(ang) * ln)
    # 뒤쪽 팔·다리 먼저(조금 어둡게)
    def dark(c, k=0.75): return tuple(int(v * k) for v in c)
    for side, kk in (('r', 0.72), ('l', 1.0)):
        th = P['leg_' + side]; kn = P['knee_' + side]
        k1 = rot(hip, th, leg1); f1 = rot(k1, th - kn, leg2)
        col = dark(L['pants'], kk) if kk < 1 else L['pants']
        _limb(d, pt(*hip), pt(*k1), lw, col, L['line']); _limb(d, pt(*k1), pt(*f1), lw, col, L['line'])
        sh = pt(f1[0] + 2.5 * s, f1[1]); d.rectangle([sh[0] - 3.5 * s * 1, sh[1] - 1.5 * s, sh[0] + 3.5 * s, sh[1] + 1.5 * s], fill=L['shoe'])
        if side == 'r':   # 뒤쪽 팔은 몸 뒤에
            shd = (hip[0] + lean * 10 * s, hip[1] - 12 * s)
            up = P['arms_up'] * math.pi * 0.85
            a1 = rot(shd, P['arm_r'] + up, 8 * s); a2 = rot(a1, P['arm_r'] + up - P['elbow'] - 0.3 * P['speed'], 7 * s)
            _limb(d, pt(*shd), pt(*a1), aw, dark(L['shirt']), L['line']); _limb(d, pt(*a1), pt(*a2), aw, dark(L['skin']), L['line'])
    # 몸통
    neck = (hip[0] + lean * 14 * s, hip[1] - 14 * s)
    body = [pt(hip[0] - 4.5 * s, hip[1] + 1 * s), pt(hip[0] + 4.5 * s, hip[1] + 1 * s), pt(neck[0] + 4 * s, neck[1]), pt(neck[0] - 4 * s, neck[1])]
    d.polygon(body, fill=L['shirt'], outline=L['line'])
    # 머리
    hc = (neck[0] + P['head_pitch'] * 2 * s, neck[1] - 6.5 * s); hr = 6.5 * s
    c = pt(*hc); d.ellipse([c[0] - hr - 1, c[1] - hr - 1, c[0] + hr + 1, c[1] + hr + 1], fill=L['line']); d.ellipse([c[0] - hr, c[1] - hr, c[0] + hr, c[1] + hr], fill=L['skin'])
    hb = pt(hc[0] - 1.2 * s, hc[1] - 3.2 * s)
    d.pieslice([c[0] - hr, c[1] - hr - 0.5, c[0] + hr, c[1] + hr], 180 if facing > 0 else 180, 360, fill=L['hair'])
    back = pt(hc[0] - 5.5 * s, hc[1] - 1 * s); d.ellipse([back[0] - 2.2 * s, back[1] - 3 * s, back[0] + 2.2 * s, back[1] + 3 * s], fill=L['hair'])
    # 눈(시선·깜빡임)
    ex, ey = pt(hc[0] + 2.6 * s + P['eye_x'] * 1.0 * s, hc[1] + 0.6 * s + P['eye_y'] * 1.0 * s)
    eh = max(1.0, 3.0 * s * (1 - P['blink'])); ew = max(1.0, 1.6 * s)
    if P['face'] == 'shock': eh *= 1.35; ew *= 1.25
    if P['face'] == 'laugh' and P['blink'] < 0.5:
        d.arc([ex - ew, ey - eh / 2, ex + ew, ey + eh / 2], 200, 340, fill=L['eye'], width=max(1, int(s)))
    elif P['blink'] > 0.6:
        d.line([ex - ew, ey, ex + ew, ey], fill=L['eye'], width=max(1, int(s)))
    else:
        d.ellipse([ex - ew / 2, ey - eh / 2, ex + ew / 2, ey + eh / 2], fill=L['eye'])
    # 입(표정·말)
    mx, my = pt(hc[0] + 4.0 * s, hc[1] + 3.6 * s)
    mo = P['mouth'] * 2.4 * s
    if P['face'] == 'shock': mo = max(mo, 2.4 * s)
    if mo > 0.6:
        d.ellipse([mx - 1.3 * s, my - mo / 2, mx + 1.3 * s, my + mo / 2], fill=(120, 30, 40), outline=L['line'])
    elif P['face'] == 'laugh':
        d.arc([mx - 2 * s, my - 2 * s, mx + 2 * s, my + 1 * s], 20, 160, fill=L['line'], width=max(1, int(s)))
    elif P['face'] == 'sad':
        d.arc([mx - 2 * s, my, mx + 2 * s, my + 3 * s], 200, 340, fill=L['line'], width=max(1, int(s)))
    else:
        d.line([mx - 1.4 * s, my, mx + 1.2 * s, my], fill=L['line'], width=max(1, int(s)))
    # 앞쪽 팔
    shd = (hip[0] + lean * 10 * s, hip[1] - 12 * s); up = P['arms_up'] * math.pi * 0.8
    a1 = rot(shd, P['arm_l'] + up, 8 * s); a2 = rot(a1, P['arm_l'] + up - P['elbow'] - 0.3 * P['speed'], 7 * s)
    _limb(d, pt(*shd), pt(*a1), aw, L['shirt'], L['line']); _limb(d, pt(*a1), pt(*a2), aw, L['skin'], L['line'])
    # 붙이기(알파 0.5 이상만, 도트 또렷하게)
    a = np.asarray(lay).astype(np.float32); m = a[..., 3] > 127
    H, W = img.shape[:2]; x0 = int(round(x - ox)); y0 = int(round(y_foot - oy))
    ys, xs = np.nonzero(m); ty = ys + y0; tx = xs + x0; ok = (ty >= 0) & (ty < H) & (tx >= 0) & (tx < W)
    img[ty[ok], tx[ok]] = a[ys[ok], xs[ok], :3]
    # 발밑 그림자
    sw = int(9 * s * (1 - 0.3 * min(1, max(0, P['bob'] * 8)))); gy = int(y_foot + 1)
    if 0 <= gy < H:
        xa, xb = max(0, int(x) - sw), min(W, int(x) + sw)
        img[gy, xa:xb] = img[gy, xa:xb] * 0.55
    return img
