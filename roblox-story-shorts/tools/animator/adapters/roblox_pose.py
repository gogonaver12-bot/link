"""로블록스 블록 캐릭터(storyscene.py / blockrender.character) 연결.
장면 JSON에 "animator": true 를 넣은 편만 바뀜(예전 편은 그대로).
  - 걷기/달리기: 속도가 0.35초 올라가고 0.45초 내려가며, 발 구르는 박자를 실제 이동 거리에 맞춰 발이 미끄러지지 않음
  - 몸 위아래(발 닿을 때 낮게), 팔은 다리보다 살짝 늦게, 멈추는 순간 몸이 앞으로 쏠렸다 돌아옴
  - 서 있을 때 숨쉬기·체중 이동, 시선(눈 먼저, 고개는 늦게 절반)
  - 눈 깜빡임 2~6초 불규칙(가끔 두 번), 반응 직후 깜빡
  - 반응: cast 항목에 "react": ["surprise", 0.45] (종류, 장면 진행 k) 또는 여러 개 [["look", 0.7], ["surprise", 0.85]] — surprise laugh sad nod no flinch cheer think look point
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import animator as A

LEG = 2.0                         # 엉덩이~발 길이(블록 단위)

def _seed(c):
    return sum(map(ord, c.get('id', c['who']))) % 97

def walk_span_s(c, dur):
    ws, we = c.get('walk_span', [0.0, 0.8]); return ws * dur, we * dur

def walk_fraction(c, t, dur):
    """걷기 진행 0..1 (속도 램프를 적분한 실제 이동 비율) — resolve_xy의 ease(k) 대신 씀."""
    s0, s1 = walk_span_s(c, dur); up, down = A_updown(c, s1 - s0)
    tot = A._trap_integral(s1 + 10, s0, s1, up, down)
    return A._trap_integral(t, s0, s1, up, down) / max(1e-6, tot)

def A_updown(c, span):
    run = c.get('pose') == 'run'
    return min(0.25 if run else 0.35, span / 2), min(0.3 if run else 0.45, span / 2)

def enhance(pose, c, t, k, dur, positions=None):
    p = dict(pose); sd = _seed(c); kind = c.get('pose', 'stand')
    moving = kind in ('walk', 'run') and c.get('walk_to') is not None
    if moving:
        s0, s1 = walk_span_s(c, dur); up, down = A_updown(c, s1 - s0)
        d = math.hypot(c['walk_to'][0] - c['at'][0], c['walk_to'][1] - c['at'][1])
        run = kind == 'run'; amp = 0.72 * (1.55 if run else 1.0)
        stride = 4 * LEG * math.sin(min(1.2, amp * 0.85))                 # 한 주기(두 걸음) 이동량
        peak = d / max(1e-6, A._trap_integral(s1 + 10, s0, s1, up, down))  # 최고 속도(단위/초)
        cad = peak / stride / (1.45 if run else 1.0)
        w = A.walk(t, s0, s1, cadence=cad, amp=0.72, up=up, down=down, run=run, seed=sd)
        p['swing'] = w['leg_l']
        p['bob'] = p.get('bob', 0.0) + w['bob'] * 3.2
        p['head_pitch'] = p.get('head_pitch', 0.0) + A.follow(lambda q_: A.walk(q_, s0, s1, cadence=cad, up=up, down=down, run=run, seed=sd)['bob'], t, 0.08, 6) * 1.2   # 머리가 몸 반동을 늦게 따라감
        p['body_pitch'] = p.get('body_pitch', 0.0) * 0 + w['lean'] + (0.18 if run else 0) * w['speed']
        p['head_pitch'] = p.get('head_pitch', 0.0) + w['head_pitch'] * 0.6
        # 멈추는 순간 앞으로 쏠렸다 출렁 멈춤
        p['body_pitch'] += A.settle(t, s1, 0.13 if not run else 0.2, 2.0, 0.35)   # 멈출 때 상체가 앞으로 쏠렸다 출렁
        p['head_pitch'] = p.get('head_pitch', 0.0) + A.settle(t, s1 + 0.06, 0.1, 2.0, 0.35)
    if not moving or A.speed_trap(t, *walk_span_s(c, dur)) < 0.05:
        idl = A.idle(t, sd)
        p['bob'] = p.get('bob', 0.0) + idl['bob'] * 1.4
        if 'arm_r' not in pose: p['arm_r'] = idl['arm_r'] * 1.5
        if 'arm_l' not in pose: p['arm_l'] = -idl['arm_l'] * 1.5
        g = A.gaze(t, sd, spread=(0.5, 0.2))
        p['head_yaw'] = p.get('head_yaw', 0.0) + g['head_yaw'] + idl['head_yaw']
        p['head_pitch'] = p.get('head_pitch', 0.0) + g['head_pitch'] * 0.5 + idl['head_pitch']
    force = ()
    r = c.get('react')
    if r:
        beats = r if isinstance(r[0], (list, tuple)) else [r]          # 여러 반응: [["surprise", 0.28], ["laugh", 0.62]]
        beats = [(b[0], b[1] * dur) + tuple(b[2:]) for b in beats]; t0 = max([b[1] for b in beats if b[1] <= t] or [beats[0][1]])
        z = A.react_many(beats, t)
        p['bob'] = p.get('bob', 0.0) + z['lift'] * 1.2
        p['body_pitch'] = p.get('body_pitch', 0.0) - z['lean'] * 0.25   # 몸 전체가 발에서 꺾여 넘어지는 것처럼 보이지 않게 작게, 대신 고개로
        p['head_pitch'] = p.get('head_pitch', 0.0) + z['head_pitch'] * 1.4
        p['head_yaw'] = p.get('head_yaw', 0.0) + z['head_yaw'] * 1.7 + z['shake'] * math.sin(t * 60)   # 블록 머리는 멀리서 작게 보여 고개 돌림을 키움
        if z['arms'] < -0.01:   # 팔 예비 동작: 살짝 뒤로 내렸다가
            p['arm_r'] = p.get('arm_r', 0.0) - z['arms'] * 1.2; p['arm_l'] = p.get('arm_l', 0.0) - z['arms'] * 1.2
        if z['arms'] > 0.01:
            p['arm_r'] = A.lerp(p.get('arm_r', 0.0), -2.5, min(1, z['arms'])); p['arm_l'] = A.lerp(p.get('arm_l', 0.0), -2.5, min(1, z['arms']))
            p['arm_r_out'] = 0.35 * z['arms']; p['arm_l_out'] = 0.35 * z['arms']
        if z['face'] and not c.get('face_locked'): p['face'] = z['face']
        force = (t0 + 0.06,)
    p['blink'] = A.blink(t, sd, force) > 0.5
    p.pop('t', None) if c.get('no_builtin_idle') else None
    return p
