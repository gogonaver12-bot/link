"""몸 상식 과학 애니메이터 시연(참고 쇼츠 속도: 컷 1.3~1.7초, 컷마다 그림 속이 계속 움직임).
적혈구 캐릭터: 통통 튀며 늘었다 줄었다(스쿼시), 눈 깜빡임·시선, 놀람(움츠렸다 펄쩍), 백혈구가 말랑하게 쫓아옴, 웃음."""
import sys, math, subprocess, numpy as np
sys.path.insert(0, '/mnt/project-files/animator'); sys.path.insert(0, '/mnt/project-files/new-formats/body-science')
import animator as A, bsx as X
from PIL import Image, ImageDraw, ImageFont
CW, CH, W, H, FPS = 720, 550, 1080, 1920, 30
WIN_Y0, WIN_Y1 = 442, 1267
FONT = '/mnt/project-files/new-formats/body-science/fonts/BlackHanSans.ttf'
F1, F2, FC = ImageFont.truetype(FONT, 100), ImageFont.truetype(FONT, 106), ImageFont.truetype(FONT, 74)
SHOTS = [(0.0, 1.6, 'walk'), (1.6, 3.0, 'flow'), (3.0, 4.5, 'surprise'), (4.5, 6.1, 'chase'), (6.1, 7.7, 'laugh')]
CAPS = {'walk': ('통통 튀며', '등장'), 'flow': ('흐르면서', '말랑 출렁'), 'surprise': ('움찔했다가', '펄쩍!'), 'chase': ('말랑하게', '쫓아오기'), 'laugh': ('같이', '웃기')}
def face(cv, x, y, r, P, look_x=0.0):
    """세포 얼굴: 눈(깜빡임·시선·놀람), 입(웃음·놀람). 2배 크게 그려 줄여 부드럽게."""
    S = 2; box = int(r * 2.4); L = Image.new('RGBA', (box * S, box * S), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    o = box * S / 2; es = r * 0.22 * S; ey = o - r * 0.15 * S
    wide = 1.3 if P.get('face') == 'shock' else 1.0
    for side in (-1, 1):
        ex = o + side * r * 0.36 * S + look_x * r * 0.1 * S
        h = es * 1.25 * wide * (1 - P['blink'])
        if P.get('face') == 'laugh' and P['blink'] < 0.5:
            d.arc([ex - es, ey - es * 0.6, ex + es, ey + es * 0.9], 200, 340, fill=(40, 10, 20, 255), width=int(4 * S))
        elif h < 3:
            d.line([ex - es, ey, ex + es, ey], fill=(40, 10, 20, 255), width=int(4 * S))
        else:
            d.ellipse([ex - es * wide, ey - h, ex + es * wide, ey + h], fill=(255, 255, 255, 255), outline=(40, 10, 20, 255), width=int(3 * S))
            px = ex + (look_x + P.get('eye_x', 0)) * es * 0.4; py = ey + P.get('eye_y', 0) * h * 0.3
            d.ellipse([px - es * 0.55, py - min(h, es) * 0.6, px + es * 0.55, py + min(h, es) * 0.6], fill=(30, 10, 20, 255))
            d.ellipse([px - es * 0.25, py - es * 0.35, px, py - es * 0.1], fill=(255, 255, 255, 255))
    my = o + r * 0.32 * S; mw = r * 0.3 * S
    if P.get('face') == 'shock': d.ellipse([o - mw * 0.45, my - mw * 0.5, o + mw * 0.45, my + mw * 0.6], fill=(90, 10, 30, 255))
    elif P.get('face') == 'laugh': d.chord([o - mw, my - mw * 0.6, o + mw, my + mw * 0.9], 0, 180, fill=(90, 10, 30, 255))
    else: d.arc([o - mw * 0.7, my - mw * 0.5, o + mw * 0.7, my + mw * 0.4], 20, 160, fill=(70, 10, 25, 255), width=int(4 * S))
    for side in (-1, 1):   # 볼터치
        d.ellipse([o + side * r * 0.62 * S - es * 0.7, my - es * 0.6, o + side * r * 0.62 * S + es * 0.7, my + es * 0.2], fill=(255, 140, 150, 110))
    L = L.resize((box, box), Image.LANCZOS); a = np.asarray(L).astype(np.float32) / 255
    x0, y0 = int(x - box / 2), int(y - box / 2); x1, y1 = x0 + box, y0 + box
    ax0, ay0 = max(0, x0), max(0, y0); ax1, ay1 = min(CW, x1), min(CH, y1)
    if ax1 <= ax0 or ay1 <= ay0: return
    sub = a[ay0 - y0:ay1 - y0, ax0 - x0:ax1 - x0]; m = sub[..., 3:4]
    cv[ay0:ay1, ax0:ax1] = cv[ay0:ay1, ax0:ax1] * (1 - m) + sub[..., :3] * m
def rbc(cv, x, y, r, P, t, squash=0.0, look_x=0.0):
    sx, sy = A.squash_stretch(squash, 1.0, 0.3)
    X.sphere(cv, x, y, r * sx, (0.86, 0.12, 0.16), 1.0, 0.6, 0.5, (1.0, 0.5, 0.5), 0.3, squash=sy / sx)
    X.sphere(cv, x + r * 0.05, y + r * 0.05 * sy, r * 0.55 * sx, (0.7, 0.06, 0.1), 0.35, 0.2, 0.0, squash=sy / sx)   # 가운데 오목
    face(cv, x, y - r * (sy - 1) * 0.3, r * sx, P, look_x)
def vessel(cv, t, flow=1.0):
    X.bg(cv, '3a0a14', '1a0408', glow='ff5a5a', glow_xy=(0.5, 0.5), glow_r=0.8)
    for i in range(14):   # 뒤 혈장 알갱이(흐름)
        xx = (i * 61 + t * 160 * flow) % (CW + 80) - 40; yy = 80 + (i * 97) % 400 + 10 * math.sin(t * 2 + i)
        X.sphere(cv, xx, yy, 10 + (i % 3) * 4, (0.55, 0.08, 0.12), 0.45, 0.3, 0.2)
def bounce(t, hz):
    """중력 있는 통통 튀기: 공중은 포물선(꼭대기에서 오래 머묾), 닿기 직전 늘어나고 닿으면 납작했다 튕김."""
    ph = (t * hz) % 1.0; air = 0.82                   # 한 주기의 82%는 공중, 18%는 바닥에 눌림
    if ph < air:
        u = ph / air; hop = 4 * u * (1 - u); v = 1 - 2 * u      # 속도(+위, -아래)
        sq = 0.35 * abs(v) ** 1.5                                 # 빠를수록 세로로 늘어남
    else:
        u = (ph - air) / (1 - air); hop = 0.0; sq = -0.55 * math.sin(math.pi * u)   # 납작 → 튕김
    return hop, sq
def pose(t, seed, react=None):
    p = dict(blink=A.blink(t, seed, () if react is None else (react[1] + 0.05,)), face='neutral', eye_x=0.0, eye_y=0.0)
    g = A.gaze(t, seed); p['eye_x'] = g['eye_x'] * 2
    if react:
        z = A.react(react[0], t, react[1]); p.update(face=z['face'] or 'neutral'); p['lift'] = z['lift']; p['sq'] = z['squash']
    return p
def shot(name, u, t):
    cv = np.zeros((CH, CW, 3), np.float32); T = t
    if name == 'walk':   # 통통 튀며 들어옴: 튈 때 늘고 닿을 때 납작
        vessel(cv, T, 0.6); x = A.lerp(120, 340, A.ease_out(A.ramp(T, 0, 1.4)))
        hop, sq = bounce(T, 2.4)
        rbc(cv, x, 360 - 100 * hop, 95, pose(T, 1), T, squash=sq, look_x=0.6)
    elif name == 'flow':
        vessel(cv, T, 1.6)
        for i in range(5):   # 여러 적혈구가 흐름, 앞의 것은 출렁(늦게 따라오는 변형)
            xx = (i * 170 + T * 260) % (CW + 200) - 100; yy = 275 + 70 * math.sin(i * 1.7 + T * 1.5)
            wob = A.settle(T, 0.2 + i * 0.25, 0.25, 2.5, 0.35)
            rbc(cv, xx, yy, 60 + (i % 2) * 18, pose(T, 10 + i), T, squash=wob, look_x=-0.4)
    elif name == 'surprise':
        vessel(cv, T, 0.3); P = pose(T, 1, ('surprise', 0.45))
        gr = 24 * A.ease_out(A.ramp(T, 0.35, 0.6))
        if gr > 0.5: X.glow_dot(cv, 600, 120, gr, (1.0, 0.9, 0.5), 0.9)
        rbc(cv, 340, 345 - 120 * P['lift'], 105, P, T, squash=P['sq'] * 4, look_x=A.lerp(0.0, 1.0, A.ease_out(A.ramp(T, 0.45, 0.6))))
    elif name == 'chase':
        vessel(cv, T, 2.0); rx = A.lerp(340, 560, A.ease_inout(A.ramp(T, 0.0, 1.5)))
        hop, sq = bounce(T, 3.6)
        P = pose(T, 1); P['face'] = 'shock'
        wx = A.follow(lambda q: A.lerp(40, 330, A.ease_inout(A.ramp(q, 0.0, 1.5))), T, 0.25)   # 늦게 출발해 따라붙음(관성)
        pts = [(wx + 70 * math.cos(k * 1.26 + T * 3) * (1 + 0.15 * math.sin(T * 5 + k)), 330 + 60 * math.sin(k * 1.26 + T * 3), 48) for k in range(5)] + [(wx, 330, 70)]
        X.blobs(cv, pts, (0.92, 0.92, 0.88), 1.0, 0.5, 0.5, 1.0, 0.4)
        face(cv, wx + 20, 300, 70, dict(blink=A.blink(T, 9), face='laugh', eye_x=0.6, eye_y=0))
        rbc(cv, rx, 340 - 70 * hop, 80, P, T, squash=sq, look_x=-1.0)
    elif name == 'laugh':
        vessel(cv, T, 0.5); P = pose(T, 1, ('laugh', 0.1)); Q = pose(T, 9, ('laugh', 0.25))
        X.blobs(cv, [(200 + 55 * math.cos(k * 1.26 + T * 2), 330 + 50 * math.sin(k * 1.26 + T * 2) - 160 * Q['lift'], 46) for k in range(5)] + [(200, 330 - 160 * Q['lift'], 66)], (0.92, 0.92, 0.88), 1.0, 0.5, 0.5, 1.0, 0.4)
        face(cv, 220, 300 - 160 * Q['lift'], 66, Q, 0.8)
        sway = 14 * math.sin(T * 7.5) * math.exp(-T * 0.6)
        rbc(cv, 470 + sway, 340 - 180 * P['lift'], 95, P, T, squash=P['sq'] * 5, look_x=-0.8 + 0.3 * math.sin(T * 3))
    cam = A.Track([(0, 1.0), (1.6, 1.12)])
    z = cam.at(t); dx, dy = A.drift(t, 4, 0.5, 3)
    cv = A.warp_view(cv, dx / CW, dy / CH, z)
    X.bloom(cv, 0.8, 10, 0.4); X.finish(cv, np.random.default_rng(int(t * 30)), 0.45, 0.012)
    return cv
def frame(fi):
    T = fi / FPS
    for a, b, name in SHOTS:
        if a <= T < b or name == SHOTS[-1][2]: break
    cv = shot(name, (T - a) / (b - a), T - a)
    win = Image.fromarray((np.clip(cv, 0, 1) * 255).astype(np.uint8)).resize((W, WIN_Y1 - WIN_Y0), Image.LANCZOS)
    if T - a < 0.12:   # 컷 직후 아주 짧은 펀치(참고 쇼츠 컷 느낌)
        z = 1 + 0.05 * (1 - (T - a) / 0.12) ** 2; w2, h2 = int(W * z), int((WIN_Y1 - WIN_Y0) * z)
        win = win.resize((w2, h2)).crop(((w2 - W) // 2, (h2 - (WIN_Y1 - WIN_Y0)) // 2, (w2 - W) // 2 + W, (h2 - (WIN_Y1 - WIN_Y0)) // 2 + (WIN_Y1 - WIN_Y0)))
    img = Image.new('RGB', (W, H), (0, 0, 0)); img.paste(win, (0, WIN_Y0)); d = ImageDraw.Draw(img)
    for txt, y, f, col in (('애니메이터 시험', 219, F1, (255, 255, 255)), ('몸 상식 과학', 365, F2, (255, 224, 26))):
        d.text((W // 2, y), txt, font=f, fill=col, anchor='mm', stroke_width=6, stroke_fill=(0, 0, 0))
    c1, c2 = CAPS[name]
    d.text((W // 2, 1382), f'{c1} {c2}', font=FC, fill=(255, 255, 255), anchor='mm', stroke_width=5, stroke_fill=(0, 0, 0))
    return np.asarray(img)
if __name__ == '__main__':
    out = sys.argv[1]
    if out.endswith('.png'):
        ts = [float(x) for x in sys.argv[2].split(',')]
        ims = [Image.fromarray(frame(int(t * FPS))).resize((216, 384)) for t in ts]
        o = Image.new('RGB', (216 * len(ims), 384)); [o.paste(im, (i * 216, 0)) for i, im in enumerate(ims)]; o.save(out); sys.exit()
    from multiprocessing import Pool
    p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-crf', '18', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    with Pool(2) as pool:
        for f in pool.imap(frame, range(int(SHOTS[-1][1] * FPS)), chunksize=4): p.stdin.write(f.tobytes())
    p.stdin.close(); p.wait()
