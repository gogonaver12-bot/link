"""에니그마 편(2세대, 3D 도트). '에니그마는 어떻게 암호를 만들었을까?' 시리즈 '기계 속'.
단위 1 = 1mm. 실제 비율(Enigma I, 3회전자 육군형):
  나무 상자 28 x 34 x 15 cm, 약 12kg (Wikipedia 'Enigma machine'), 회전자 지름 약 10cm (같은 곳, ciphermachinesandcryptology).
  회전자 두께·키 간격 같은 세부 치수는 사진 비율로 맞춘 근삿값(가정).
작동: 키 = 스위치. 전지 → 키 → 플러그판(쌍 교환) → 입력판(ETW) → 회전자 R → M → L → 반사판(UKW-B) → L → M → R → 플러그판 → 램프.
키를 누르면 오른쪽 회전자가 먼저 한 칸 돌고(cryptomuseum 'working') 회로가 닫힘. 홈(노치)이 맞으면 옆 회전자도 한 칸(이중 스텝 포함).
배선은 실제 회전자 I·II·III + 반사판 B, 링 A. 시험값 AAA에서 AAAAA → BDZGO 확인(코드 아래 assert).
비트 s-enigma (91bpm, 14마디, tick)."""
import numpy as np, math, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pix3d import *
from lab3d import *
from PIL import Image, ImageDraw, ImageFont

ENGINE3 = True
SCENE_Y = 120
LOOP_MODE = 'rewind'       # 첫 구간은 회전자 위치가 계속 바뀌는 타자 장면 → 끝 1박은 되감기로 첫 화면에 이어짐
NEXT_TEXT = '다음 원리: 스피커는 어떻게 소리를 낼까?'
REAL_PERIOD = 0.66         # 통신병이 키 하나 누르는 간격 약 0.66초(가정). 화면 1박 = 60/91 = 0.659초 → 실제 속도
CYCLE_BEATS = 1

TC = {'key': (200, 130, 30), 'plug': (200, 60, 120), 'rotor': (40, 110, 210), 'ukw': (150, 60, 170), 'back': (30, 140, 150),
      'lamp': (210, 160, 20), 'step': (50, 140, 80), 'notch': (210, 90, 40), 'flaw': (200, 50, 60), 'bombe': (90, 90, 160),
      'same': (40, 150, 70), 'count': (150, 60, 170)}
SEGMENTS = [
    dict(id='real', bars=1, slow=1, label='실제 속도', sub='Enigma I · 덮개 열고 본 모습',
         caps=[(0, 'A만 눌렀는데', '매번 다른 글자?', 'Same key, a new letter every time')]),
    dict(id='plug', bars=1, slow=4, label='느린 화면', sub='앞판 · 플러그판(전선 10쌍)',
         caps=[(0, '키는 스위치다', '플러그가 A와 Q를 바꿈', 'Key closes the circuit, plugs swap A and Q')],
         tags=[(0, 2, '키 스위치|KEY SWITCH', TC['key']), (2, 4, '플러그판|PLUGBOARD', TC['plug'])]),
    dict(id='path', bars=3, slow=12, label='전류 길 · 느린 화면', sub='회전자를 벌려 놓은 그림',
         caps=[(0, '전기가 회전자 3개를', '차례로 지나간다', 'Current crosses 3 rotors'),
               (4, '회전자마다 26개 선이', '글자를 뒤섞는다', 'Each rotor scrambles 26 wires'),
               (8, '반사판에서 꺾여', '다른 길로 돌아와 불!', 'The reflector sends it back to a lamp')],
         tags=[(0, 2, '키 → 플러그|KEY → PLUG', TC['key']), (2, 3, '입력판|ENTRY WHEEL', TC['rotor']),
               (3, 6, '회전자 3개|3 ROTORS', TC['rotor']), (6, 7, '반사판|REFLECTOR', TC['ukw']),
               (7, 10, '되돌아감|BACK THROUGH', TC['back']), (10, 12, '램프|LAMP', TC['lamp'])]),
    dict(id='step', bars=2, slow=8, label='키 8번', sub='회전자 뒤쪽 · 래칫과 밀대',
         caps=[(0, '키를 누를 때마다', '오른쪽 바퀴가 한 칸', 'The right rotor steps on every key'),
               (4, '홈에 걸리면', '가운데 바퀴도 한 칸', 'At the notch, the middle one steps too')],
         tags=[(0, 4, '한 칸씩|STEP', TC['step']), (4, 8, '홈(노치)|NOTCH', TC['notch'])]),
    dict(id='mirror', bars=2, slow=8, label='반전', sub='반사판 = 13쌍 고리',
         caps=[(0, '반전! A는 절대', 'A가 되지 않는다', 'Twist: a letter never becomes itself'),
               (4, '이 약점으로 봄베가', '안 맞는 자리를 지움', "Turing's Bombe ruled out positions")],
         tags=[(0, 4, '자기 자신 금지|NEVER ITSELF', TC['flaw']), (4, 8, '튜링의 봄베|TURING BOMBE', TC['bombe'])]),
    dict(id='same', bars=1, slow=4, label='실제 속도', sub='받는 쪽 · 같은 설정 AAA',
         caps=[(0, '같은 설정으로 치면', '원래 글자가 켜진다', 'Same settings decrypt it')],
         tags=[(0, 4, '복호화|DECRYPT', TC['same'])]),
    dict(id='count', bars=2, slow=8, label='경우의 수', sub='회전자 5개 중 3개 · 플러그 10쌍',
         caps=[(0, '설정 경우의 수', '약 1해 5,896경 가지', 'About 1.59 x 10^20 settings'),
               (4, '60 x 17,576 x', '플러그 약 150조', '60 x 17,576 x 150 trillion')]),
    dict(id='end', bars=2, slow=8, label='실제 속도', sub='Enigma I',
         caps=[(0, '완벽해 보인 암호도', '약점 하나로 무너졌다', 'One small flaw brought it down')]),
]
SFX = {
    'real': [(0.0, 'clunk', 0.5), (0.015, 'click', 0.9)],
    'plug': [(0.0, 'clunk', 0.6), (0.25, 'tick', 0.8), (0.5, 'click', 0.9), (0.75, 'tick', 0.8)],
    'path': [(0.0, 'clunk', 0.6)] + [(k / 12, 'tick', 0.8) for k in range(1, 6)] + [(6 / 12, 'hit', 0.7)] +
            [(k / 12, 'tick', 0.8) for k in range(7, 11)] + [(11 / 12, 'buzz', 0.9)],
    'step': [(k / 8, 'click', 1.0) for k in range(8)] + [(5 / 8 + 0.004, 'clunk', 0.9)],
    'mirror': [(k / 8, 'tick', 0.9) for k in range(4)] + [(k / 8, 'click', 0.8) for k in range(4, 8)] + [(0.0, 'hit', 0.6), (0.5, 'whoosh', 0.6)],
    'same': [(0.0, 'clunk', 0.5), (0.25, 'clunk', 0.5), (0.5, 'clunk', 0.5), (0.75, 'clunk', 0.5),
             (0.01, 'buzz', 0.5), (0.26, 'buzz', 0.5), (0.51, 'buzz', 0.5), (0.76, 'buzz', 0.5)],
    'count': [(k / 8, 'tick', 0.9) for k in range(8)] + [(0.0, 'whoosh', 0.7), (7 / 8, 'hit', 0.7)],
    'end': [(k / 8, 'clunk', 0.45) for k in range(8)] + [(k / 8 + 0.015, 'click', 0.7) for k in range(8)],
}

# =====================================================================
# 에니그마 계산(실제 배선)
# =====================================================================
ABC = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
WIRE = {'I': 'EKMFLGDQVZNTOWYHXUSPAIBRCJ', 'II': 'AJDKSIRUXBLHWTMCQGZNPYFVOE', 'III': 'BDFHJLCPRTXVZNYEIWGAKMUSQO'}
NOTCH = {'I': 'Q', 'II': 'E', 'III': 'V'}
UKWB = 'YRUHQSLDPXNGOKMIEBFZCWVJAT'
ORDER = ['I', 'II', 'III']          # 왼쪽, 가운데, 오른쪽
PLUGS = 'AQ BJ CE DT FL GN HU IY KM OR'   # 10쌍(예시 설정)
PB = list(range(26))
for _pr in PLUGS.split():
    _a, _b = ABC.index(_pr[0]), ABC.index(_pr[1]); PB[_a] = _b; PB[_b] = _a
IDX = lambda ch: ABC.index(ch)

def step_pos(pos):
    pos = list(pos)
    sl = pos[1] == IDX(NOTCH[ORDER[1]])
    sm = pos[2] == IDX(NOTCH[ORDER[2]]) or sl
    if sl: pos[0] = (pos[0] + 1) % 26
    if sm: pos[1] = (pos[1] + 1) % 26
    pos[2] = (pos[2] + 1) % 26
    return pos

def through(c, pos, plug=True):
    """한 글자: 이미 돌아간 위치 pos에서 길 전체. 반환: [키, 플러그 뒤, R 뒤, M 뒤, L 뒤, 반사 뒤, L 뒤, M 뒤, R 뒤, 램프]"""
    P = PB if plug else list(range(26))
    path = [c]; c = P[c]; path.append(c)
    for i in (2, 1, 0):
        w = WIRE[ORDER[i]]; c = (IDX(w[(c + pos[i]) % 26]) - pos[i]) % 26; path.append(c)
    c = IDX(UKWB[c]); path.append(c)
    for i in (0, 1, 2):
        w = WIRE[ORDER[i]]; c = (w.index(ABC[(c + pos[i]) % 26]) - pos[i]) % 26; path.append(c)
    path.append(P[c])
    return path

def type_seq(start, text, plug=True):
    pos = [IDX(ch) for ch in start]; out = []
    for ch in text:
        before = pos; pos = step_pos(pos); pth = through(IDX(ch), pos, plug)
        out.append(dict(before=before, after=pos, path=pth, out=ABC[pth[-1]]))
    return out

assert ''.join(s['out'] for s in type_seq('AAA', 'AAAAA', plug=False)) == 'BDZGO'

START = 'AAA'
REAL_SEQ = type_seq(START, 'AAAA')                        # 첫 화면: A를 네 번
CIPHER = ''.join(s['out'] for s in REAL_SEQ)              # 그 결과(암호문)
SAME_SEQ = type_seq(START, CIPHER)                        # 받는 쪽: 같은 설정에서 암호문을 치면
assert ''.join(s['out'] for s in SAME_SEQ) == 'AAAA'
STEP_START = 'ABQ'                                        # 키 8번 중 6번째에 오른쪽이 V→W로 가며 가운데가 한 칸
STEP_SEQ = type_seq(STEP_START, 'HELLOENI')
END_SEQ = type_seq(START, 'ENIGMAOK')

# 봄베 장면: 'WETTER'(날씨) 짐작 글(crib)을 암호문 아래에 밀어 보며, 같은 글자가 마주 보면 그 자리는 불가능
CRIB = 'WETTER'
def _make_bombe():
    rng = np.random.RandomState(37)
    for _ in range(2000):
        fill = ''.join(ABC[i] for i in rng.randint(0, 26, 3))
        st = ''.join(ABC[i] for i in rng.randint(0, 26, 3))
        enc = ''.join(s['out'] for s in type_seq(st, CRIB))
        tail = ''.join(ABC[i] for i in rng.randint(0, 26, 1))
        ct = fill[:2] + enc + fill[2] + tail        # 진짜 자리 = 2
        res = []
        for off in range(4):
            hit = [k for k in range(6) if ct[off + k] == CRIB[k]]
            res.append(hit)
        if res[0] and res[1] and res[3] and not res[2] and len(ct) == 10: return ct, res
    raise RuntimeError
BOMBE_CT, BOMBE_HITS = _make_bombe()

# =====================================================================
# 재료
# =====================================================================
M = dict(MATS)
M.update({
    'oak':   ramp('2a160a', '4a2a12', '6e421e', '96602e', 'b8803e', 'e0b070'),
    'deck':  ramp('10111a', '1a1c28', '262a3a', '343a4e', '485068', '6a7490'),
    'kcap':  ramp('08080c', '121218', '1c1c24', '2a2a34', '3c3c48', '6a6a7a'),
    'krim':  ramp('262a3a', '3e4458', '5c6580', '828ca8', 'b8c2d8', 'eef2fa'),
    'lamp':  ramp('3a3a44', '5a5a66', '84848e', 'aeaeb6', 'd2d2d8', 'f4f4f8'),
    'lit':   ramp('5a3000', 'a05a00', 'e09010', 'ffc830', 'ffe880', 'fffbe0'),
    'bake':  ramp('1a1210', '2e2018', '46302a', '5e4438', '7a5a48', 'a07c64'),
    'ring':  ramp('2a2e3a', '4c5262', '7c8496', 'aab2c2', 'd6dce6', 'ffffff'),
    'sock':  ramp('04040a', '08080e', '0e0e16', '16161e', '22222c', '3a3a48'),
    'cable': ramp('2e0810', '5e101c', '981c28', 'cc3030', 'ee5a44', 'ffb49a'),
    'plugm': ramp('262a3a', '3e4458', '5c6580', '828ca8', 'aab4ca', 'e4eaf4'),
    'desk':  ramp('141a2c', '1c2440', '26304e', '303c5e', '3e4c72', '56688e'),
    'wallq': ramp('070912', '0b0e1c', '101428', '161c36', '1e2644', '2a3458'),
    'tile':  ramp('3e2731', '733e39', 'b86f50', 'e4a672', 'ead4aa', 'fff4dc'),
    'tileb': ramp('0a1636', '122a62', '1a4496', '2a66c4', '4e92e6', 'b4dcff'),
    'tileg': ramp('0a2010', '12381a', '1c5a28', '2a823a', '44aa52', 'a8f0a0'),
    'tiler': ramp('2e0810', '5e101c', '981c28', 'cc3030', 'ee5a44', 'ffb49a'),
    'brass': MATS['brass'], 'batt': ramp('06201e', '0c3a36', '146056', '1e8a78', '34b49a', '9cf0d8'),
})
M['_shiny'] = set(MATS['_shiny']) | {'krim', 'ring', 'plugm'}

# =====================================================================
# 치수(mm) - 상자 340(가로) x 280(깊이) x 150(높이), 회전자 지름 100
# =====================================================================
CX0, CX1, CZ0, CZ1 = -170.0, 170.0, -140.0, 140.0
WALL_H = 100.0
DECK_Y = 92.0
KEY_TOP = 110.0
ROWS = ['QWERTZUIO', 'ASDFGHJK', 'PYXCVBNML']       # 독일식 자판(실제 에니그마 배열)
KPITCH = 30.0
KEY_Z = [76.0, 99.0, 122.0]
LAMP_Z = [-10.0, 12.0, 34.0]
def row_x(r, c): return (c - (len(ROWS[r]) - 1) / 2) * KPITCH
KEYPOS = {}; LAMPPOS = {}
for _r, _row in enumerate(ROWS):
    for _c, _ch in enumerate(_row):
        KEYPOS[_ch] = (row_x(_r, _c), KEY_Z[_r]); LAMPPOS[_ch] = (row_x(_r, _c), LAMP_Z[_r])
Y0, ZR = 100.0, -86.0          # 회전자 축 높이·깊이
RR = 50.0                      # 알파벳 링 반지름(지름 100)
RC = 30.0                      # 접점 원 반지름
ROTX = {'ukw': -78.0, 'L': -46.0, 'M': -14.0, 'R': 18.0, 'etw': 48.0}   # 조립 상태 x
EXPX = {'ukw': -126.0, 'L': -66.0, 'M': -6.0, 'R': 54.0, 'etw': 108.0}  # 벌린 상태 x
HW = 12.0                      # 회전자 반두께(링 포함 약 24mm, 근삿값)

# =====================================================================
# 도형
# =====================================================================
def xaxis(m): return m.xf(Rz(-math.pi / 2))          # y축으로 만든 회전체 → x축
def cylx(r, x0, x1, n, mat, yc=Y0, zc=ZR, **kw): return xaxis(lathe([(r, x0), (r, x1)], n, mat, **kw)).xf(T(0, yc, zc))
def tubex(ro, ri, x0, x1, n, mat, yc=Y0, zc=ZR, **kw): return xaxis(tube(ro, ri, x1 - x0, n, mat, y0=x0, **kw)).xf(T(0, yc, zc))

def ang_of(idx): return 2 * math.pi * idx / 26.0
def contact(x, idx, rot=0.0, r=RC, yc=Y0, zc=ZR):
    a = ang_of(idx) + rot
    return np.array([x, yc + r * math.cos(a), zc + r * math.sin(a)])

def ring_pat(rot, yc=Y0, zc=ZR, n=26, dark=-2):
    """링 위 26칸 눈금(회전자와 함께 돈다)."""
    def pat(Pw):
        a = np.arctan2(Pw[:, 2] - zc, Pw[:, 1] - yc) - rot
        f = (a / (2 * math.pi) * n + 0.5) % 1.0
        return np.where(np.abs(f - 0.5) > 0.42, dark, 0)
    return pat

def serr_pat(rot, yc=Y0, zc=ZR):
    def pat(Pw):
        a = np.arctan2(Pw[:, 2] - zc, Pw[:, 1] - yc) - rot
        f = (a / (2 * math.pi) * 52) % 1.0
        return np.where(f < 0.5, -1, 1)
    return pat

def ratchet(xc, rot, yc=Y0, zc=ZR, oid=None):
    """래칫 톱니 26개(오른쪽 면 둘레 고리). 고리라서 안쪽 접점이 보임."""
    def pat(Pw):
        a = np.arctan2(Pw[:, 2] - zc, Pw[:, 1] - yc) - rot
        f = (a / (2 * math.pi) * 26) % 1.0
        return np.where(f < 0.35, 1, np.where(f > 0.85, -2, 0))
    return tubex(45.0, 37.0, xc + HW - 3, xc + HW, 52, 'steel', yc, zc, oid=oid, pattern=pat)

def _ratchet_old(xc, rot, yc=Y0, zc=ZR, oid=None):
    pts = []
    for i in range(26):
        a0 = ang_of(i); a1 = ang_of(i + 1)
        pts.append((45.0 * math.cos(a0), 45.0 * math.sin(a0)))
        pts.append((40.0 * math.cos(a1 - 0.02), 40.0 * math.sin(a1 - 0.02)))
    # xy 다각형(y=cos→y, x=sin→z) 을 z로 밀고 x축으로 돌림
    poly = [(p[1], p[0]) for p in pts][::-1]
    m = extrude(poly, 3.0, 'steel', oid=oid)
    # 다각형 (u, v) = (z, y) 가 되도록: extrude 결과 (x=u, y=v, z=두께) → Ry(-90): x'= -z, z'= x
    return m.xf(chain(T(xc + HW - 1.5, yc, zc), Rx(rot), Ry(-math.pi / 2)))

def rotor_meshes(xc, rot, oid, yc=Y0, zc=ZR, clip=None):
    """회전자 한 개: 배선 몸통(베이클라이트), 알파벳 링, 손가락 바퀴, 래칫, 축 구멍. rot = 회전 각(라디안)."""
    kw = dict(clip=clip, cap='cutw' if clip else None)
    ms = [cylx(40.0, xc - HW + 1, xc + HW - 3, 40, 'bake', oid=oid, **kw).xf(T(0, 0, 0)),
          tubex(RR, 39.0, xc - HW + 6, xc + HW - 4, 52, 'ring', oid=oid + 1, pattern=ring_pat(rot, yc, zc), **kw),
          tubex(RR + 2, 39.0, xc - HW, xc - HW + 6, 52, 'bake', oid=oid + 2, pattern=serr_pat(rot, yc, zc), **kw),
          cylx(9.0, xc - HW - 1, xc + HW + 2, 16, 'steel', oid=oid + 3)]
    ms = [m.xf(T(0, yc - Y0, zc - ZR)) if (yc != Y0 or zc != ZR) else m for m in ms]
    ms.append(ratchet(xc, rot, yc, zc, oid=oid + 4))
    return ms

def disc_part(xc, r, w, mat, oid, yc=Y0, zc=ZR, pattern=None):
    m = cylx(r, xc - w / 2, xc + w / 2, 40, mat, oid=oid, pattern=pattern)
    return m.xf(T(0, yc - Y0, zc - ZR)) if (yc != Y0 or zc != ZR) else m

def rotor_rot(pos_cont):
    return -ang_of(pos_cont)          # 위치가 늘면 링 글자가 위로 넘어감

def wall_grid(Pw):
    g = (np.abs(((Pw[:, 0] / 60) + 0.5) % 1 - 0.5) < 0.02) | (np.abs(((Pw[:, 1] / 60) + 0.5) % 1 - 0.5) < 0.02)
    return np.where(g, 1, 0)
def desk_pat(Pw):
    g = (np.abs(((Pw[:, 0] / 80) + 0.5) % 1 - 0.5) < 0.012) | (np.abs(((Pw[:, 2] / 80) + 0.5) % 1 - 0.5) < 0.012)
    return np.where(g, -1, 0)
def oak_pat(Pw):
    grain = np.sin(Pw[:, 0] * 0.08 + np.sin(Pw[:, 1] * 0.15 + Pw[:, 2] * 0.05) * 2.2) > 0.75
    return np.where(grain, -1, 0)

def backdrop(ox=0.0, oz=0.0, wall_z=-420.0):
    return [box(2400, 1.0, 2400, 'desk', pattern=desk_pat, outline=False, oid=990).xf(T(ox, -0.5, oz)),
            box(2400, 1600, 2.0, 'wallq', pattern=wall_grid, outline=False, oid=991).xf(T(ox, 600, wall_z))]

def case_meshes():
    ms = []
    t = 10.0
    ms.append(box(CX1 - CX0, 8, CZ1 - CZ0, 'oak', oid=1, pattern=oak_pat).xf(T(0, 4, 0)))
    ms.append(box(t, WALL_H, CZ1 - CZ0, 'oak', oid=2, pattern=oak_pat).xf(T(CX0 + t / 2, WALL_H / 2, 0)))
    ms.append(box(t, WALL_H, CZ1 - CZ0, 'oak', oid=3, pattern=oak_pat).xf(T(CX1 - t / 2, WALL_H / 2, 0)))
    ms.append(box(CX1 - CX0, WALL_H + 20, 6, 'oak', oid=4, pattern=oak_pat).xf(T(0, (WALL_H + 20) / 2, CZ0 + 3)))
    # 앞판(플러그판): 검은 판 + 아래 나무 띠
    ms.append(box(CX1 - CX0 - 2 * t, 70, 4, 'deck', oid=5).xf(T(0, 47, CZ1 - 2)))
    ms.append(box(CX1 - CX0, 12, 8, 'oak', oid=6, pattern=oak_pat).xf(T(0, 6, CZ1 - 4)))
    ms.append(box(CX1 - CX0, 8, 8, 'oak', oid=7, pattern=oak_pat).xf(T(0, 86, CZ1 - 4)))
    # 윗판(자판·램프판)
    ms.append(box(CX1 - CX0 - 2 * t, 4, CZ1 - (-30), 'deck', oid=8).xf(T(0, DECK_Y - 2, (CZ1 - 30) / 2)))
    ms.append(box(CX1 - CX0 - 2 * t, 6, 66, 'deck', oid=9).xf(T(0, DECK_Y + 3, 12)))   # 램프판 단
    # 회전자 받침(우물) 바닥 + 양옆 지지대
    ms.append(box(CX1 - CX0 - 2 * t, 4, 108, 'deck', oid=10).xf(T(0, 38, ZR)))
    for x in (ROTX['ukw'] - 14, ROTX['etw'] + 12):
        ms.append(box(6, 64, 40, 'steel', oid=11).xf(T(x, 70, ZR)))
    ms.append(cylx(3.5, ROTX['ukw'] - 18, ROTX['etw'] + 16, 12, 'steel', oid=12))
    # 전지 상자(왼쪽 뒤)
    ms.append(box(56, 40, 70, 'batt', oid=13).xf(T(-128, 60, ZR)))
    ms.append(box(30, 6, 20, 'steel', oid=14).xf(T(-128, 83, ZR - 10)))
    return ms

def plugboard_meshes(cable=True, lift=0.0):
    """앞판 소켓 26쌍(자판과 같은 배열) + A-Q 전선."""
    ms = []
    for ch, (x, z) in KEYPOS.items():
        r = ROWS.index([rw for rw in ROWS if ch in rw][0]); y = 72 - r * 22
        for dx in (-4.5, 4.5):
            ms.append(box(5.5, 5.5, 1.2, 'sock', oid=20, outline=False).xf(T(x + dx, y, CZ1 + 0.4)))
    if cable:
        pa, pb = plug_xy('A'), plug_xy('Q')
        for (x, y) in (pa, pb):
            ms.append(box(18, 9, 10, 'plugm', oid=21).xf(T(x, y, CZ1 + 5 + lift)))
    return ms

def plug_xy(ch):
    x, z = KEYPOS[ch]; r = [i for i, rw in enumerate(ROWS) if ch in rw][0]
    return (x, 72 - r * 22)

def cable_pts(ch1, ch2, sag=26.0, n=14):
    (x1, y1), (x2, y2) = plug_xy(ch1), plug_xy(ch2)
    P = []
    for k in np.linspace(0, 1, n):
        P.append((x1 + (x2 - x1) * k, y1 + (y2 - y1) * k - sag * math.sin(math.pi * k) - 6, CZ1 + 10 + 10 * math.sin(math.pi * k)))
    return np.array(P)

def key_top_pat(kx, kz, ytop):
    def pat(Pw):
        top = Pw[:, 1] > ytop - 0.3
        r = np.hypot(Pw[:, 0] - kx, Pw[:, 2] - kz)
        return np.where(top & (r < 7.0), -3, 0)
    return pat

def keys_meshes(depth):
    """depth: {글자: 눌림 mm}"""
    ms = []
    for ch, (x, z) in KEYPOS.items():
        d = depth.get(ch, 0.0)
        ms.append(cyl(2.4, 14.0, 8, 'steel', y0=DECK_Y, oid=30).xf(T(x, -d, z)))
        ms.append(cyl(9.0, 6.0, 16, 'krim', y0=KEY_TOP - 6 - d, oid=31, pattern=key_top_pat(x, z, KEY_TOP - d)).xf(T(x, 0, z)))
    return ms

def lamps_meshes(lit):
    ms = []
    for ch, (x, z) in LAMPPOS.items():
        on = lit.get(ch, 0.0) > 0.3
        ms.append(cyl(8.0, 2.0, 16, 'lit' if on else 'lamp', y0=DECK_Y + 6, oid=40 if not on else 41, emit=on).xf(T(x, 0, z)))
    return ms

def rotors_assembled(pos3, ox=0.0):
    """pos3: (왼, 가운데, 오른) 연속 위치."""
    ms = [disc_part(ROTX['ukw'] + ox, 48.0, 12.0, 'steel', 50), disc_part(ROTX['etw'] + ox, 44.0, 10.0, 'bake', 51)]
    for k, key in enumerate(('L', 'M', 'R')):
        ms += rotor_meshes(ROTX[key] + ox, rotor_rot(pos3[k]), 60 + 10 * k)
    return ms

def machine(pos3, kdepth, lit, cable=True):
    return backdrop() + case_meshes() + plugboard_meshes(cable) + keys_meshes(kdepth) + lamps_meshes(lit) + rotors_assembled(pos3)

# =====================================================================
# 렌더(1/4 축척) · 카메라
# =====================================================================
WS = 0.25
class ScaledCam:
    def __init__(self, cam, f): self.c = cam; self.f = f; self.W = cam.W; self.H = cam.H
    def proj(self, P): return self.c.proj(np.asarray(P, float) * self.f)
def _scale(m, f):
    m2 = m.xf(Sc(f))
    if m.pattern is not None:
        p = m.pattern; m2.pattern = lambda Pw, p=p: p(Pw / f)
    return m2
LIGHT_R = np.array([0.6, 0.7, 0.4]); LIGHT_R = LIGHT_R / np.linalg.norm(LIGHT_R)   # 오른쪽 위에서(회전자 오른면이 보이는 장면)
def R(ms, shot, light=None):
    f = WS
    if len(shot) == 4:   # 각도가 바뀌는 이동 중: 칸 맞춤(snap) 없는 정사영(shot[3] = ortho, 월드 단위)
        cam = Cam(np.asarray(shot[0], float) * f, np.asarray(shot[1], float) * f, ortho=shot[3] * f, snap=False)
    else:
        cam = Cam(np.asarray(shot[0], float) * f, np.asarray(shot[1], float) * f, fov=shot[2])
    fr = render([_scale(m, f) for m in ms if m is not None], cam, M, bg=BG, light=LIGHT if light is None else light)
    fr.cam = ScaledCam(cam, f)
    return fr

def oshot(target, yaw, elev, half):
    y, e = math.radians(yaw), math.radians(elev)
    d = np.array([math.sin(y) * math.cos(e), math.sin(e), math.cos(y) * math.cos(e)])
    fov = 2 * math.degrees(math.atan(half / 1600.0))
    return (tuple(np.asarray(target, float) + d * 1600.0), tuple(target), fov)
def drift(sh, t, ax=1.0, ay=0.7):
    e, tg, fv = sh
    o = np.array([ax * math.sin(t * 0.9), ay * math.sin(t * 0.67 + 1.0), 0.0])
    return (tuple(np.asarray(e) + o), tuple(np.asarray(tg) + o), fv)
def blend(a, b, k):
    k = ease(min(1, max(0, k)))
    return (tuple(lerp(a[0], b[0], k)), tuple(lerp(a[1], b[1], k)), float(lerp(a[2], b[2], k)))
def blend_free(a, b, k):
    """각도가 바뀌는 이동용 4-튜플 샷: 방향·크기를 연속으로 섞음(R이 snap 없이 그림)."""
    e = ease(min(1, max(0, k))); ea, ta = np.asarray(a[0], float), np.asarray(a[1], float); eb, tb = np.asarray(b[0], float), np.asarray(b[1], float)
    da, db_ = ea - ta, eb - tb; la, lb = np.linalg.norm(da), np.linalg.norm(db_)
    d = da / la * (1 - e) + db_ / lb * e; d /= np.linalg.norm(d)
    oa = la * math.tan(math.radians(a[2]) / 2); ob = lb * math.tan(math.radians(b[2]) / 2)
    tg = ta * (1 - e) + tb * e; L = la * (1 - e) + lb * e
    return (tuple(tg + d * L), tuple(tg), float(lerp(a[2], b[2], e)), oa * (1 - e) + ob * e)
def P2(fr, p):
    s, _ = fr.cam.proj(np.asarray(p, float)); return float(s[0]), float(s[1])

SHOT = {
    'real':  oshot((0.0, 126.0, -6.0), 0, 30, 232.0),
    'same':  oshot((0.0, 120.0, -60.0), -45, 30, 390.0),
    'plug':  oshot((-84.0, 76.0, 130.0), 0, 14.4775, 112.0),
    'path':  oshot((14.0, Y0 - 4, ZR), 45, 30, 236.0),
    'step':  oshot((-14.0, Y0 + 4, ZR), 135, 30, 112.0),
    'ukw':   oshot((0.0, Y0, ZR), 90, 0, 82.0),
    'bombe': oshot((0.0, 0.0, -150.0), 0, 30, 206.0),
    'count': oshot((-14.0, Y0 + 2, ZR), 0, 14.4775, 104.0),
}

# =====================================================================
# 2D 도구(도트 글꼴 Galmuri)
# =====================================================================
FONTDIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'fonts')
_PF = {}; _GL = {}
def _pf(size):
    if size not in _PF:
        fn = 'Galmuri11-Bold.ttf' if size % 11 == 0 else 'Galmuri9.ttf'
        _PF[size] = ImageFont.truetype(os.path.join(FONTDIR, fn), size)
    return _PF[size]
def _glyph(s, size):
    key = (s, size)
    if key not in _GL:
        f = _pf(size); im = Image.new('L', (len(s) * size + 10, size + 10), 0); d = ImageDraw.Draw(im); d.fontmode = '1'
        d.text((2, 2), s, font=f, fill=255)
        a = np.asarray(im) > 0; ys, xs = np.nonzero(a)
        if len(xs): ys = ys - ys.min(); xs = xs - xs.min()
        _GL[key] = (ys, xs)
    return _GL[key]
def ntext(img, s, x, y, col, size=11, center=False, box=None, ink=INK):
    ys, xs = _glyph(s, size)
    if len(xs) == 0: return 0
    w = xs.max() + 1; h = ys.max() + 1
    x = int(round(x - (w / 2 if center else 0))); y = int(round(y))
    H, W = img.shape[:2]
    if box is not None:
        img[max(0, y - 3):y + h + 3, max(0, x - 4):min(W, x + w + 4)] = INK
        img[max(0, y - 2):y + h + 2, max(0, x - 3):min(W, x + w + 3)] = box
    else:
        for (oy, ox) in ((1, 0), (0, 1), (1, 1), (-1, 0), (0, -1)):
            Y = ys + y + oy; X = xs + x + ox; ok = (Y >= 0) & (Y < H) & (X >= 0) & (X < W); img[Y[ok], X[ok]] = ink
    Y = ys + y; X = xs + x; ok = (Y >= 0) & (Y < H) & (X >= 0) & (X < W); img[Y[ok], X[ok]] = col
    return w

def star(img, x, y, r, col=None):
    col = hx('fee761') if col is None else col
    H, W = img.shape[:2]; x = int(round(x)); y = int(round(y)); r = int(round(r))
    def P(xx, yy, c_):
        if 0 <= xx < W and 0 <= yy < H: img[yy, xx] = c_
    for c_, g in ((INK, 1), (col, 0)):
        for k in range(-r - g, r + g + 1):
            for t in range(-g, g + 1): P(x + k, y + t, c_); P(x + t, y + k, c_)
        rd = max(1, r // 2)
        for k in range(-rd - g, rd + g + 1): P(x + k, y + k, c_); P(x + k, y - k, c_)
    P(x, y, WHT)

def ring2(img, x, y, r, col):
    circle2(img, x, y, r + 1, INK, 1); circle2(img, x, y, r, col, 2)

def thick_line(img, x0, y0, x1, y1, col, w=1):
    for o in range(-w, w + 1):
        if abs(x1 - x0) > abs(y1 - y0): line2(img, x0, y0 + o, x1, y1 + o, col)
        else: line2(img, x0 + o, y0, x1 + o, y1, col)

def callout(img, s, tx, ty, px, py, col, size=11):
    line2(img, tx + 1, ty + 1, px + 1, py + 1, INK); line2(img, tx, ty, px, py, col)
    img[int(py) - 2:int(py) + 3, int(px) - 2:int(px) + 3] = INK; img[int(py) - 1:int(py) + 2, int(px) - 1:int(px) + 2] = col
    ntext(img, s, tx, ty - 6, col, size, center=True, box=hx('0e1222'))

def redx(img, x, y, s=4):
    for o in (-1, 0, 1):
        line2(img, x - s, y - s + o, x + s, y + s + o, INK); line2(img, x - s, y + s + o, x + s, y - s + o, INK)
    line2(img, x - s, y - s, x + s, y + s, hx('ff0044')); line2(img, x - s, y + s, x + s, y - s, hx('ff0044'))
    line2(img, x - s + 1, y - s, x + s + 1, y + s, hx('ff0044')); line2(img, x - s + 1, y + s, x + s + 1, y - s, hx('ff0044'))

def checkm(img, x, y, col=None):
    col = hx('63c74d') if col is None else col
    pts = [(x - 5, y), (x - 1, y + 4), (x + 6, y - 5)]
    for o in ((1, 1), (0, 1), (1, 0), (-1, 0)):
        for i in range(2): line2(img, pts[i][0] + o[0], pts[i][1] + o[1], pts[i + 1][0] + o[0], pts[i + 1][1] + o[1], INK)
    for o in ((0, 0), (0, -1)):
        for i in range(2): line2(img, pts[i][0] + o[0], pts[i][1] + o[1], pts[i + 1][0] + o[0], pts[i + 1][1] + o[1], col)

def bg_dots(fr, t):
    H, W = fr.col.shape[:2]; yy, xx = np.mgrid[0:H, 0:W]; o = int(t * 15)
    m = (fr.oid == 0) & (((xx + o) % 14) == 0) & (((yy + o // 2) % 14) == 0)
    fr.col[m] = hx('1c2442')

def glow_path(img, pts, col, head=None, w=1):
    """2D 점 목록을 따라 빛나는 선(먹 테두리)."""
    for i in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        thick_line(img, x0 + 1, y0 + 1, x1 + 1, y1 + 1, INK, w)
    for i in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        thick_line(img, x0, y0, x1, y1, col, w)
        if w >= 1: line2(img, x0, y0, x1, y1, WHT if col is not None and head else col)
    if head is not None:
        x, y = head; img[int(y) - 2:int(y) + 3, int(x) - 2:int(x) + 3] = INK; img[int(y) - 1:int(y) + 2, int(x) - 1:int(x) + 2] = WHT

# =====================================================================
# 박자 도우미
# =====================================================================
def beats(cx):
    return (cx.cyc + cx.ph) * cx.seg.get('slow', 1) * CYCLE_BEATS
def accent(cx): return math.exp(-cx.beat_since / 0.09)
def press_depth(f, D=9.0):
    if f < 0.12: return D * f / 0.12
    if f < 0.55: return D
    if f < 0.8: return D * (1 - (f - 0.55) / 0.25)
    return 0.0
def step_k(f): return min(1.0, f / 0.14)     # 회전자가 박 직후 한 칸 '탁'

def pos_cont(seq, bi, f):
    """키 bi번째가 눌리는 중(f)일 때 세 회전자의 연속 위치."""
    bi = max(0, min(bi, len(seq) - 1))
    a = np.array(seq[bi]['before'], float); b = np.array(seq[bi]['after'], float)
    d = (b - a + 26) % 26
    return a + d * step_k(f)

def window_letters(img, fr, pos3, ox=0.0, y_off=-RR - 3, big=False, xs=None):
    """회전자 맨 위 창 글자."""
    out = []
    for k, key in enumerate(('L', 'M', 'R')):
        x = (xs[k] if xs else ROTX[key] + ox)
        p = int(round(pos3[k])) % 26
        sx, sy = P2(fr, (x - 1.0, Y0 + RR + 2, ZR))
        out.append((sx, sy, ABC[p]))
    return out

# =====================================================================
# 장면: 실제 기계(첫 화면 · 받는 쪽 · 끝)
# =====================================================================
def machine_frame(cx, seq, shot, bi, f, show_lamp_label=True, typed_label='누름', out_label='불빛'):
    s = seq[max(0, min(bi, len(seq) - 1))]
    key = ABC[s['path'][0]]; lamp = s['out']
    d = press_depth(f); lit = {lamp: 1.0} if 0.08 < f < 0.78 else {}
    pos3 = pos_cont(seq, bi, f)
    fr = R(machine(pos3, {key: d}, lit), shot); img = fr.col
    a = accent(cx)
    kx, kz = KEYPOS[key]; lx, lz = LAMPPOS[lamp]
    ks = P2(fr, (kx, KEY_TOP - d, kz)); ls = P2(fr, (lx, DECK_Y + 8, lz))
    if f < 0.35: star(img, ks[0], ks[1], 2 + 5 * a, hx('feae34'))
    if lit:
        star(img, ls[0], ls[1], 3 + 6 * a)
        ring2(img, ls[0], ls[1], 6, hx('fee761'))
    # 오른쪽 회전자 창: 한 칸 '탁'
    rs = P2(fr, (ROTX['R'], Y0 + RR + 2, ZR))
    if f < 0.3: star(img, rs[0], rs[1], 2 + 4 * a, hx('2ce8f5'))
    key_lamp_letters(img, fr, key, d, lit)
    if show_lamp_label:
        callout(img, f'{typed_label} {key}', ks[0] + (-40 if ks[0] > 135 else 40), min(392, ks[1] + 28), ks[0], ks[1], hx('feae34'))
        if lit: callout(img, f'{out_label} {lamp}', min(232, max(38, ls[0] + 36)), max(166, ls[1] - 30), ls[0], ls[1], hx('fee761'))
    return fr, img, pos3

def key_lamp_letters(img, fr, key, d, lit):
    """자판·램프판 글자(실제 배열). 작은 화면에선 생략."""
    q0 = P2(fr, (0, KEY_TOP, KEY_Z[0])); q1 = P2(fr, (KPITCH, KEY_TOP, KEY_Z[0]))
    if abs(q1[0] - q0[0]) < 14: return
    for ch, (x, z) in KEYPOS.items():
        dd = d if ch == key else 0.0
        q = P2(fr, (x, KEY_TOP - dd + 0.5, z))
        ntext(img, ch, q[0], q[1] - 4, hx('fee761') if ch == key and dd > 1 else hx('c0cbdc'), 9, center=True, ink=hx('181425'))
    for ch, (x, z) in LAMPPOS.items():
        on = lit.get(ch, 0) > 0.3
        q = P2(fr, (x, DECK_Y + 8.2, z))
        ntext(img, ch, q[0], q[1] - 4, hx('181425') if on else hx('3a4466'), 9, center=True, ink=hx('ffe880') if on else hx('d2d2d8'))

def window_strip(img, pos3, y=386, label='창'):
    """아래 작은 창 3칸(회전자 위치)."""
    x0 = 135 - 3 * 15
    for k in range(3):
        x = x0 + k * 30
        img[y - 2:y + 18, x - 2:x + 24] = INK; img[y:y + 16, x:x + 22] = hx('c0cbdc')
        p = pos3[k]; base = int(math.floor(p + 1e-6)); fr_ = p - base
        dy = int(round(-fr_ * 14))
        for j, (ch, yy) in enumerate(((ABC[base % 26], y + 2 + dy), (ABC[(base + 1) % 26], y + 16 + dy))):
            if y - 6 <= yy <= y + 6: ntext(img, ch, x + 11, yy, hx('181425'), 11, center=True, ink=hx('c0cbdc'))
        img[y - 4:y, x - 2:x + 24] = hx('181425') if False else img[y - 4:y, x - 2:x + 24]
    ntext(img, label, x0 - 16, y + 3, hx('8b9bb4'), 9, center=True)

def draw_real(cx):
    db = cx.u / cx.beat; bi = int(db + 1e-6); f = db - bi
    sh = drift(SHOT['real'], cx.t, 2.0, 1.4)
    fr, img, pos3 = machine_frame(cx, REAL_SEQ, sh, bi, f)
    bg_dots(fr, cx.t)
    window_strip(img, pos3, 398 - 12)
    typed = ''.join(s['out'] for s in REAL_SEQ[:bi + (1 if f > 0.08 else 0)])
    ntext(img, 'AAAA → ' + typed.ljust(4, '_'), 135, 362, hx('fee761'), 11, center=True, box=hx('181425'))
    cx.tag_xy = None
    return img

def draw_same(cx):
    db = beats(cx); bi = int(db + 1e-6); f = db - bi
    sh = drift(SHOT['same'], cx.t, 2.0, 1.4)
    fr, img, pos3 = machine_frame(cx, SAME_SEQ, sh, bi, f, typed_label='암호', out_label='원문')
    bg_dots(fr, cx.t)
    typed = ''.join(s['out'] for s in SAME_SEQ[:bi + (1 if f > 0.08 else 0)])
    ntext(img, CIPHER + ' → ' + typed.ljust(4, '_'), 135, 362, hx('63c74d'), 11, center=True, box=hx('181425'))
    window_strip(img, pos3, 386)
    if f < 0.3 and bi == 3: star(img, 135, 360, 3 + 5 * accent(cx), hx('63c74d'))
    cx.tag_xy = (8, 172)
    return img

def draw_end(cx):
    db = beats(cx); bi = int(db + 1e-6); f = db - bi
    # 1마디: 회전자 가까이 → 첫 화면 구도로 물러남 / 2마디: 첫 화면 그대로(끝 판 뒤 차분히)
    k = min(1.0, cx.u / cx.beat / 4.0)   # 0→4박 smoothstep, 휘지 않은 시간. 각도(14.5°→30°)가 바뀌어 이동 중엔 snap 없이
    if k <= 0: sh = drift(SHOT['count'], cx.t, 2.0, 1.4)
    elif k < 1: sh = blend_free(drift(SHOT['count'], cx.t, 2.0, 1.4), drift(SHOT['real'], cx.t, 2.0, 1.4), k)
    else: sh = drift(SHOT['real'], cx.t, 2.0, 1.4)
    fr, img, pos3 = machine_frame(cx, END_SEQ, sh, bi, f, show_lamp_label=db < 4)
    bg_dots(fr, cx.t)
    cx.tag_xy = None
    return img

# =====================================================================
# 장면: 플러그판
# =====================================================================
def draw_plug(cx):
    db = beats(cx); bi = int(db + 1e-6); f = db - bi
    sh = drift(SHOT['plug'], cx.t, 0.8, 0.5)   # 장 시작 당김 제거(코어 글라이드가 이음)
    s = REAL_SEQ[0]; lamp = s['out']
    d = press_depth(min(0.5, db / 4 * 2)) if db < 3.2 else press_depth(0.6 + (db - 3.2) * 0.25)
    pos3 = pos_cont(REAL_SEQ, 0, min(1.0, db))
    lit = {lamp: 1.0} if db >= 3 else {}
    fr = R(machine(pos3, {'A': d}, lit), sh); img = fr.col
    a = accent(cx)
    # 전류: 키 A 아래 → 소켓 A → 전선 → 소켓 Q → 안으로
    kx, kz = KEYPOS['A']
    pa = plug_xy('A'); pq = plug_xy('Q')
    p_key = P2(fr, (kx, KEY_TOP - d, kz)); p_sa = P2(fr, (pa[0], pa[1], CZ1 + 6)); p_sq = P2(fr, (pq[0], pq[1], CZ1 + 6))
    cab = [P2(fr, p) for p in cable_pts('A', 'Q')]
    # 전선(3D 곡선 투영) 굵게
    for i in range(len(cab) - 1):
        thick_line(img, cab[i][0] + 1, cab[i][1] + 1, cab[i + 1][0] + 1, cab[i + 1][1] + 1, INK, 1)
    for i in range(len(cab) - 1):
        thick_line(img, cab[i][0], cab[i][1], cab[i + 1][0], cab[i + 1][1], hx('a22633'), 1)
        line2(img, cab[i][0], cab[i][1] - 1, cab[i + 1][0], cab[i + 1][1] - 1, hx('e43b44'))
    route = [p_key, (p_key[0], p_sa[1] - 14), p_sa] + cab + [p_sq, (p_sq[0], p_sq[1] - 18), (p_sq[0] + 20, p_sq[1] - 40)]
    prog = min(1.0, max(0.0, (db - 0.6) / 2.6))
    n = min(len(route), max(2, int(len(route) * prog) + 1))
    if db > 0.6: glow_path(img, route[:n], hx('fee761'), head=route[n - 1])
    # 소켓 글자
    ntext(img, 'A', p_sa[0], p_sa[1] + 12, hx('fee761'), 11, center=True)
    ntext(img, 'Q', p_sq[0], p_sq[1] + 12, hx('fee761'), 11, center=True)
    # 박 강세
    if bi == 0: star(img, p_key[0], p_key[1], 2 + 6 * a, hx('feae34'))
    if bi == 1: star(img, p_sa[0], p_sa[1], 2 + 6 * a)
    if bi == 2:
        mid = cab[len(cab) // 2]; star(img, mid[0], mid[1], 3 + 7 * a, hx('ff5a3c'))
    if bi == 3: star(img, p_sq[0], p_sq[1], 2 + 6 * a);
    ntext(img, 'A ↔ Q', 135, 382, WHT, 11, center=True, box=hx('68386c')) if db >= 2 else None
    cx.tag_xy = (8, 172)
    return img

# =====================================================================
# 장면: 전류 길(벌린 회전자)
# =====================================================================
PATH_SEQ = REAL_SEQ[0]
KEY3 = np.array([162.0, Y0 - 40, ZR + 14]); LAMP3 = np.array([162.0, Y0 + 44, ZR + 14])
SOCK3 = np.array([140.0, Y0 - 6, ZR + 14])

def exploded_meshes(pos3, spread):
    xs = {k: ROTX[k] + (EXPX[k] - ROTX[k]) * spread for k in ROTX}
    ms = backdrop(0, ZR) + [disc_part(xs['ukw'], 48.0, 12.0, 'steel', 50), disc_part(xs['etw'], 44.0, 10.0, 'bake', 51)]
    for k, key in enumerate(('L', 'M', 'R')):
        ms += rotor_meshes(xs[key], rotor_rot(pos3[k]), 60 + 10 * k)
    ms.append(cylx(3.5, xs['ukw'] - 12, xs['etw'] + 10, 12, 'steel', oid=12))
    # 키·소켓·램프(오른쪽 끝, 설명용)
    ms.append(cyl(9.0, 5.0, 16, 'krim', y0=KEY3[1], oid=31).xf(T(KEY3[0], 0, KEY3[2])))
    ms.append(cyl(7.6, 1.2, 16, 'kcap', y0=KEY3[1] + 5, oid=32).xf(T(KEY3[0], 0, KEY3[2])))
    ms.append(box(14, 10, 4, 'sock', oid=33).xf(T(SOCK3[0], SOCK3[1], SOCK3[2])))
    return ms, xs

def path_points(xs, pth):
    """3D 꼭짓점: 키 → 소켓 → ETW → R → M → L → UKW → L → M → R → ETW → 소켓 → 램프. 단계별 끝점 목록."""
    w = HW
    E = xs['etw']; Rx_, Mx, Lx, U = xs['R'], xs['M'], xs['L'], xs['ukw']
    a_in = pth[1]
    st = []
    st.append([KEY3, KEY3 + (0, 14, 0)])                                                 # 0 키
    st.append([KEY3 + (0, 14, 0), SOCK3, contact(E + 6, a_in)])                          # 1 플러그 → 입력판 접점
    st.append([contact(E + 6, a_in), contact(E - 6, a_in), contact(Rx_ + w, a_in)])      # 2 입력판
    st.append([contact(Rx_ + w, a_in), contact(Rx_ - w, pth[2]), contact(Mx + w, pth[2])])  # 3 R
    st.append([contact(Mx + w, pth[2]), contact(Mx - w, pth[3]), contact(Lx + w, pth[3])])  # 4 M
    st.append([contact(Lx + w, pth[3]), contact(Lx - w, pth[4]), contact(U + 7, pth[4])])  # 5 L
    ua, ub = contact(U + 7, pth[4]), contact(U + 7, pth[5])
    mid = (ua + ub) / 2; c0 = np.array([U + 7, Y0, ZR]); mid = c0 + (mid - c0) * 0.35
    st.append([ua, mid + (3, 0, 0), ub])                                                 # 6 반사판
    st.append([ub, contact(Lx - w, pth[5]), contact(Lx + w, pth[6])])                    # 7 L
    st.append([contact(Lx + w, pth[6]), contact(Mx - w, pth[6]), contact(Mx + w, pth[7])])  # 8 M
    st.append([contact(Mx + w, pth[7]), contact(Rx_ - w, pth[7]), contact(Rx_ + w, pth[8])])  # 9 R
    st.append([contact(Rx_ + w, pth[8]), contact(E - 6, pth[8]), contact(E + 6, pth[8]), SOCK3 + (0, 12, 0)])  # 10 입력판 → 플러그
    st.append([SOCK3 + (0, 12, 0), LAMP3 - (0, 10, 0), LAMP3])                           # 11 램프
    return st

def draw_path(cx):
    db = beats(cx); bi = min(11, int(db + 1e-6)); f = db - bi
    pth = PATH_SEQ['path']; pos3 = np.array(PATH_SEQ['after'], float)
    spread = ease(min(1.0, cx.u / (cx.beat * 0.8)))
    ms, xs = exploded_meshes(pos3, spread)
    lit = bi >= 11 and f > 0.05
    ms.append(sphere(9.0, 12, 'lit' if lit else 'lamp', oid=34, emit=lit).xf(T(*LAMP3)))
    ms.append(cyl(5.0, 8.0, 10, 'steel', y0=LAMP3[1] - 15, oid=35).xf(T(LAMP3[0], 0, LAMP3[2])))
    # 카메라: 전류를 따라 왼쪽으로 갔다가 돌아옴
    stx = [150, 130, 108, 54, -6, -66, -110, -66, -6, 54, 110, 150]
    # 휘지 않은 시간으로 박 지점들을 잇고 ±0.5박 평균으로 다듬어 끊김 없이 흐르게(박마다 툭 서지 않음)
    ub = cx.u / cx.beat
    x_now = float(np.mean([np.interp(ub + o, np.arange(12), stx) for o in np.linspace(-0.5, 0.5, 9)]))
    tx = 14 + 0.25 * (x_now - 14)
    e, tg, fv = SHOT['path']
    sh = (tuple(np.asarray(e) + (tx - tg[0], 0, 0)), (tx, tg[1], tg[2]), fv)
    sh = drift(sh, cx.t, 0.8, 0.6)
    fr = R(ms, sh, LIGHT_R); img = fr.col
    bg_dots(fr, cx.t)
    a = accent(cx)
    # 접점 26개(모든 판 오른·왼면)
    for key in ('etw', 'R', 'M', 'L'):
        for side in (1, -1):
            x = xs[key] + side * (6 if key == 'etw' else HW)
            rot = 0.0 if key == 'etw' else rotor_rot(pos3[('L', 'M', 'R').index(key)])
            P = np.array([contact(x, i) for i in range(26)])
            points(fr, P, hx('feae34') if side == 1 else hx('d77643'), 1)
    P = np.array([contact(xs['ukw'] + 7, i) for i in range(26)]); points(fr, P, hx('c0cbdc'), 1)
    st = path_points(xs, pth)
    if spread > 0.95:
        for k in range(bi + 1):
            pts3 = st[k]
            pts = [P2(fr, p) for p in pts3]
            if k == bi:
                # 이번 박 단계: 머리가 박 직후 쭉 뻗음
                kk = min(1.0, f / 0.35)
                L = [np.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1)]
                tot = sum(L) + 1e-6; need = tot * kk; cut = [pts[0]]
                for i in range(len(L)):
                    if need >= L[i]: cut.append(pts[i + 1]); need -= L[i]
                    else:
                        t_ = need / max(L[i], 1e-6); cut.append((pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t_, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t_)); break
                pts = cut
            col = hx('fee761') if k <= 6 else hx('2ce8f5')
            glow_path(img, pts, col, head=pts[-1] if k == bi else None)
        # 박 강세: 단계 도착점 별
        end = P2(fr, st[bi][-1]) if bi != 6 else P2(fr, st[6][1])
        star(img, end[0], end[1], 2 + 6 * a, hx('ff5a3c') if bi == 6 else (hx('fee761') if bi <= 6 else hx('2ce8f5')))
        if lit:
            lp = P2(fr, LAMP3); ring2(img, lp[0], lp[1], 11, hx('fee761'))
    # 이름표
    names = [('ukw', '반사판'), ('L', '왼'), ('M', '가운데'), ('R', '오른'), ('etw', '입력판')]
    for key, nm in names:
        q = P2(fr, (xs[key], Y0 - RR - 8, ZR + 30))
        if 0 < q[0] < 270: ntext(img, nm, q[0], min(q[1], 352), hx('8b9bb4') if key not in ('L', 'M', 'R') else hx('86c8f0'), 9, center=True)
    kq = P2(fr, KEY3); ntext(img, '키 A', kq[0], kq[1] + 10, hx('feae34'), 9, center=True)
    lq = P2(fr, LAMP3); ntext(img, '램프', lq[0], lq[1] - 22, hx('fee761'), 9, center=True)
    # 글자 사슬: A → Q → ... → 램프
    chain_ = [pth[0], pth[1], pth[2], pth[3], pth[4], pth[5], pth[6], pth[7], pth[8], pth[9]]
    stage_of = [0, 1, 3, 4, 5, 6, 7, 8, 9, 11]
    shown = [ABC[c] for c, sgi in zip(chain_, stage_of) if sgi <= bi]
    x0 = 135 - 10 * 10 + 5
    for j in range(10):
        x = x0 + j * 20; y = 384
        on = j < len(shown); last = on and j == len(shown) - 1
        img[y - 2:y + 16, x - 8:x + 9] = INK
        img[y - 1:y + 15, x - 7:x + 8] = (hx('fee761') if (j < 6) else hx('2ce8f5')) if on else hx('262b44')
        if on: ntext(img, shown[j], x, y + 1, hx('181425'), 11, center=True, ink=img[y + 3, x - 6].copy())
        if last and a > 0.3: star(img, x, y - 5, 2 + 3 * a)
    cx.tag_xy = (8, 172)
    return img

# =====================================================================
# 장면: 한 칸씩(래칫·밀대·홈), 뒤에서 본 모습
# =====================================================================
def pawl_meshes(xs, lift):
    ms = []
    for k, x in enumerate(xs):
        x2 = x + HW - 1.5
        ms.append(box(3.0, 34.0, 4.0, 'steel', oid=80 + k).xf(chain(T(x2, Y0 - 34 + lift, ZR - 47), Rx(-0.25))))
        ms.append(box(3.0, 5.0, 8.0, 'steel', oid=80 + k).xf(T(x2, Y0 - 16 + lift, ZR - 44)))
    ms.append(box(110.0, 6.0, 6.0, 'alu', oid=85).xf(T(-14, Y0 - 52 + lift, ZR - 48)))   # 밀대를 들어 올리는 막대(키에 연결)
    return ms

def draw_step(cx):
    db = beats(cx); bi = min(7, int(db + 1e-6)); f = db - bi
    pos3 = pos_cont(STEP_SEQ, bi, f)
    lift = 6.0 * (1 - abs(1 - 2 * min(1.0, f / 0.5))) if f < 0.5 else 0.0
    sh = drift(SHOT['step'], cx.t, 0.8, 0.6)
    if bi >= 5: sh = blend(sh, drift(oshot((-14.0, Y0 + 8, ZR), 135, 30, 92.0), cx.t, 0.6, 0.4), (db - 5) / 0.6)
    ms = backdrop(0, ZR, wall_z=ZR + 360) + [disc_part(ROTX['ukw'], 48.0, 12.0, 'steel', 50), disc_part(ROTX['etw'], 44.0, 10.0, 'bake', 51)]
    for k, key in enumerate(('L', 'M', 'R')):
        ms += rotor_meshes(ROTX[key], rotor_rot(pos3[k]), 60 + 10 * k)
    ms.append(cylx(3.5, ROTX['ukw'] - 14, ROTX['etw'] + 12, 12, 'steel', oid=12))
    ms += pawl_meshes([ROTX['L'], ROTX['M'], ROTX['R']], lift)
    fr = R(ms, sh, LIGHT_R); img = fr.col
    bg_dots(fr, cx.t)
    a = accent(cx)
    # 링 위 글자(보이는 쪽) - 회전과 함께 넘어감
    for k, key in enumerate(('L', 'M', 'R')):
        x = ROTX[key] - 2
        for j in range(-3, 4):
            base = math.floor(pos3[k]); fr_ = pos3[k] - base
            idx = (base + j) % 26
            ang = ang_of(j - fr_)          # 0 = 꼭대기, 회전 방향은 위치 증가 시 위로
            p = np.array([x, Y0 + (RR + 1) * math.cos(ang), ZR - (RR + 1) * math.sin(ang)])
            if math.cos(ang) < 0.2: continue
            q = P2(fr, p)
            if -math.sin(ang) > -0.75:
                hi = (j == 0)
                ntext(img, ABC[idx], q[0], q[1] - 4, hx('fee761') if hi else hx('c0cbdc'), 11 if hi else 9, center=True)
    # 오른쪽 래칫 밀대 별(매 박) + 홈 걸림(6번째 키)
    sR = P2(fr, (ROTX['R'] + HW - 1.5, Y0 - 40, ZR - 44))
    if f < 0.3: star(img, sR[0], sR[1], 2 + 5 * a, hx('2ce8f5'))
    if bi == 5:
        sM = P2(fr, (ROTX['M'] + HW - 1.5, Y0 - 40, ZR - 44))
        star(img, sM[0], sM[1], 3 + 8 * a, hx('ff5a3c'))
        qn = P2(fr, (ROTX['R'] + 4, Y0 + RR, ZR))
        callout(img, '홈! V→W', 70, 180, qn[0], qn[1], hx('ff5a3c'))
    # 창 3칸(오른쪽이 매번, 가운데는 홈에서만)
    big_window(img, pos3, 372, hl=1 if (bi == 5 and f < 0.6) else None, a=a)
    # 누른 횟수
    ntext(img, f'키 {bi + 1}번째', 135, 352, hx('8b9bb4'), 9, center=True)
    cx.tag_xy = (8, 318)
    return img

def big_window(img, pos3, y, hl=None, a=0.0, labels=('왼', '가운데', '오른')):
    x0 = 135 - 52
    for k in range(3):
        x = x0 + k * 52
        p = pos3[k]; base = int(math.floor(p + 1e-6)); fr_ = p - base
        img[y - 3:y + 24, x - 3:x + 34] = INK
        img[y - 1:y + 22, x - 1:x + 32] = hx('c0cbdc') if hl != k else hx('feae34')
        dy = int(round(-fr_ * 20))
        for ch, yy in ((ABC[base % 26], y + 3 + dy), (ABC[(base + 1) % 26], y + 23 + dy)):
            if y - 6 <= yy <= y + 14:
                ntext(img, ch, x + 15, yy, hx('181425'), 11, center=True, ink=img[y, x].copy())
        img[y - 3:y - 1, x - 3:x + 34] = INK; img[y + 22:y + 24, x - 3:x + 34] = INK
        ntext(img, labels[k], x + 15, y + 28, hx('8b9bb4'), 9, center=True)
        if hl == k and a > 0.2: star(img, x + 30, y, 2 + 5 * a, hx('ff5a3c'))

# =====================================================================
# 장면: 반사판(정면) · 봄베(짐작 글 밀어 보기)
# =====================================================================
def draw_mirror(cx):
    db = beats(cx)
    ub = cx.u / cx.beat
    if ub < 4: return draw_ukw(cx, db)
    G = max(0.8, cx.beat)   # 반사판 → 봄베: 한 번에 바뀌지 않게 코어처럼 확대·디더로 넘어감(약 0.8초)
    p = (cx.u - 4 * cx.beat) / G
    if p < 1:
        from dp3_core import glide_mix
        prev = np.asarray(draw_ukw(cx, 4 - 1e-3), float)
        new = np.asarray(draw_bombe(cx, max(0.0, db - 4)), float)
        return glide_mix(prev, new, p)
    return draw_bombe(cx, db - 4)

def draw_ukw(cx, db):
    bi = int(db + 1e-6); f = db - bi
    sh = drift(SHOT['ukw'], cx.t, 0.0, 0.0)
    e, tg, fv = sh
    sh = (tuple(np.asarray(e) + (0, 1.2 * math.sin(cx.t * 0.9), 1.2 * math.sin(cx.t * 0.7))), tuple(np.asarray(tg) + (0, 1.2 * math.sin(cx.t * 0.9), 1.2 * math.sin(cx.t * 0.7))), fv)
    ms = backdrop(0, ZR)
    ms.append(disc_part(0.0, 48.0, 12.0, 'alu', 50))
    ms.append(disc_part(-12.0, 54.0, 8.0, 'deck', 52))
    ms.append(cylx(9.0, -16, 14, 16, 'alu', oid=53))
    fr = R(ms, sh, LIGHT_R); img = fr.col
    bg_dots(fr, cx.t)
    a = accent(cx)
    cpos = [P2(fr, contact(7.0, i, r=36.0)) for i in range(26)]
    lpos = [P2(fr, contact(7.0, i, r=44.0)) for i in range(26)]
    ctr = P2(fr, (7.0, Y0, ZR))
    # 13쌍 고리(흐리게)
    for i in range(26):
        j = IDX(UKWB[i])
        if i < j:
            p0, p1 = cpos[i], cpos[j]
            m = ((p0[0] + p1[0]) / 2 * 0.45 + ctr[0] * 0.55, (p0[1] + p1[1]) / 2 * 0.45 + ctr[1] * 0.55)
            for (u, v) in ((p0, m), (m, p1)): line2(img, u[0], u[1], v[0], v[1], hx('3a4466'))
    for i in range(26):
        img[int(cpos[i][1]) - 1:int(cpos[i][1]) + 2, int(cpos[i][0]) - 1:int(cpos[i][0]) + 2] = hx('feae34')
        ntext(img, ABC[i], lpos[i][0], lpos[i][1] - 4, hx('c0cbdc'), 9, center=True)
    ins = ['A', 'B', 'C', 'D']
    ch = ins[min(3, bi)]; i = IDX(ch); j = IDX(UKWB[i])
    p0, p1 = cpos[i], cpos[j]
    m = ((p0[0] + p1[0]) / 2 * 0.45 + ctr[0] * 0.55, (p0[1] + p1[1]) / 2 * 0.45 + ctr[1] * 0.55)
    k = min(1.0, f / 0.4)
    pts = [p0, m, p1]
    if k < 0.5: pts = [p0, (p0[0] + (m[0] - p0[0]) * k * 2, p0[1] + (m[1] - p0[1]) * k * 2)]
    elif k < 1: pts = [p0, m, (m[0] + (p1[0] - m[0]) * (k - 0.5) * 2, m[1] + (p1[1] - m[1]) * (k - 0.5) * 2)]
    glow_path(img, pts, hx('fee761'), head=pts[-1])
    star(img, p0[0], p0[1], 2 + 5 * a, hx('fee761'))
    if k >= 1:
        ring2(img, p1[0], p1[1], 5, hx('2ce8f5'))
        ring2(img, lpos[i][0], lpos[i][1], 6, hx('fee761'))
    # 아래: 들어감/나옴 칸 + 'A→A' 금지 표시
    y = 384
    ntext(img, f'{ch} → {UKWB[i] if k >= 1 else "?"}', 100, y, WHT, 11, center=True, box=hx('68386c'))
    ntext(img, f'{ch} → {ch}', 182, y, hx('c0cbdc'), 11, center=True, box=hx('262b44'))
    redx(img, 182, y + 6, 9)
    cx.tag_xy = (8, 172)
    return img

def draw_bombe(cx, db):
    bi = min(3, int(db + 1e-6)); f = db - bi
    pitch = 24.0
    off = bi - 1 + min(1.0, f / 0.2) if bi > 0 else min(1.0, f / 0.2) * 0.0
    off = bi + 0.0 if f >= 0.2 else (bi - 1 + f / 0.2 if bi > 0 else 0.0)
    sh = drift(SHOT['bombe'], cx.t, 1.0, 0.6)
    ms = backdrop(0, 0)
    n = 9
    for k in range(n):
        ms.append(box(22, 6, 22, 'tileb', oid=100 + k).xf(T((k - (n - 1) / 2) * pitch, 3, -16)))
    hits = BOMBE_HITS[bi] if f >= 0.2 else []
    for k in range(6):
        mat = 'tile'
        if f >= 0.2: mat = 'tiler' if k in hits else ('tileg' if not hits else 'tile')
        ms.append(box(22, 6, 22, mat, oid=120 + k).xf(T((k + off - (n - 1) / 2) * pitch, 3, 16)))
    fr = R(ms, sh); img = fr.col
    bg_dots(fr, cx.t)
    a = accent(cx)
    for k in range(n):
        q = P2(fr, ((k - (n - 1) / 2) * pitch, 6.5, -16)); ntext(img, BOMBE_CT[k], q[0], q[1] - 4, WHT, 11, center=True)
    for k in range(6):
        q = P2(fr, ((k + off - (n - 1) / 2) * pitch, 6.5, 16)); ntext(img, CRIB[k], q[0], q[1] - 5, hx('181425'), 11, center=True, ink=hx('ead4aa'))
    if f >= 0.2:
        for k in hits:
            q = P2(fr, ((k + off - (n - 1) / 2) * pitch, 6.5, 0)); redx(img, q[0], q[1], 6)
        if not hits:
            q = P2(fr, ((2 + 2.5 - (n - 1) / 2) * pitch, 6.5, 40)); checkm(img, q[0], q[1] + 8)
    q0 = P2(fr, (0, 6, -30)); ntext(img, '가로챈 암호문', 135, q0[1] - 18, hx('86c8f0'), 9, center=True)
    q1 = P2(fr, (0, 6, 30)); ntext(img, '짐작한 글(크립)', 135, q1[1] + 10, hx('e4a672'), 9, center=True)
    msg = ('같은 글자! 불가능' if hits else '충돌 없음 → 후보!') if f >= 0.2 else '한 칸 밀기'
    ntext(img, msg, 135, 360, hx('ff5a3c') if (hits and f >= 0.2) else hx('63c74d'), 11, center=True, box=hx('181425'))
    ntext(img, "'WETTER' = 날씨", 135, 384, hx('8b9bb4'), 9, center=True)
    if f < 0.3: star(img, 135, 344, 2 + 5 * a)
    cx.tag_xy = (8, 172)
    return img

# =====================================================================
# 장면: 경우의 수(회전자가 계수기처럼)
# =====================================================================
TOTAL = 60 * 26 ** 3 * (math.factorial(26) // (math.factorial(6) * math.factorial(10) * 2 ** 10))
assert TOTAL == 158962555217826360000

def draw_count(cx):
    db = beats(cx); bi = min(7, int(db + 1e-6)); f = db - bi
    a = accent(cx)
    # 오른쪽은 빠르게, 가운데는 1/26, 왼쪽은 1/676 (계수기처럼)
    rpos = db * 9.0 + 2.6 * (1 - math.exp(-f * 8)) * 0
    pos3 = (rpos / 676.0 * 26 / 26 + 4, rpos / 26.0 + 2, rpos)
    sh = drift(SHOT['count'], cx.t, 1.0, 0.6)
    ms = backdrop(0, ZR) + [disc_part(ROTX['ukw'], 48.0, 12.0, 'steel', 50), disc_part(ROTX['etw'], 44.0, 10.0, 'bake', 51)]
    for k, key in enumerate(('L', 'M', 'R')):
        ms += rotor_meshes(ROTX[key], rotor_rot(pos3[k]), 60 + 10 * k)
    ms.append(cylx(3.5, ROTX['ukw'] - 14, ROTX['etw'] + 12, 12, 'steel', oid=12))
    fr = R(ms, sh); img = fr.col
    bg_dots(fr, cx.t)
    if db < 4:
        k = min(1.0, (db + f * 0) / 3.6)
        val = int(TOTAL * (k ** 3))
        s = f'{val:,}'
        ntext(img, s, 135, 352, hx('fee761'), 9, center=True, box=hx('181425'))
        if f < 0.3: star(img, 135 + 60 * math.sin(bi * 1.7), 344, 2 + 5 * a)
        big_window(img, pos3, 372, hl=2 if f < 0.3 else None, a=a)
    else:
        items = [('60', '회전자 순서'), ('17,576', '시작 위치'), ('약 150조', '플러그')]
        x = [52, 135, 218]
        for j in range(3):
            if bi - 4 >= j:
                pop = 2 if (bi - 4 == j and f < 0.15) else 0
                ntext(img, items[j][0], x[j], 352 - pop, hx('fee761'), 11, center=True, box=hx('181425'))
                ntext(img, items[j][1], x[j], 372, hx('8b9bb4'), 9, center=True)
                if j < 2: ntext(img, 'x', (x[j] + x[j + 1]) / 2, 354, WHT, 9, center=True)
                if bi - 4 == j and f < 0.3: star(img, x[j], 344, 2 + 5 * a)
        if bi == 7:
            ntext(img, '= 158,962,555,217,826,360,000', 135, 390, WHT, 9, center=True, box=hx('68386c'))
            if f < 0.3: star(img, 220, 386, 3 + 6 * a, hx('ff5a3c'))
    cx.tag_xy = None
    return img

# =====================================================================
def draw3(cx):
    sid = cx.seg['id']
    if sid == 'real': return draw_real(cx)
    if sid == 'plug': return draw_plug(cx)
    if sid == 'path': return draw_path(cx)
    if sid == 'step': return draw_step(cx)
    if sid == 'mirror': return draw_mirror(cx)
    if sid == 'same': return draw_same(cx)
    if sid == 'count': return draw_count(cx)
    return draw_end(cx)
