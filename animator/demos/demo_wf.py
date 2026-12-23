"""만약에(도트) 애니메이터 시연: 걷기 시작·멈춤, 시선, 깜빡임, 놀람 반응, 0.8초 디더 넘김, 키프레임 카메라."""
import sys, math, subprocess, numpy as np
sys.path.insert(0, '/mnt/project-files/animator'); sys.path.insert(0, '/mnt/project-files/animator/adapters')
import animator as A, pixel_puppet as PP
from PIL import Image, ImageDraw, ImageFont
W, H, FPS, DUR = 180, 320, 30, 4.8
F = ImageFont.truetype('/usr/share/fonts/opentype/unifont/unifont.otf', 16)
def grad(img, top, bot, y0=0, y1=H):
    k = np.linspace(0, 1, y1 - y0)[:, None, None]; img[y0:y1] = np.array(top) * (1 - k) + np.array(bot) * k
def building_row(img, camx, par, base, hmin, hmax, col, seed, win=None):
    rng = np.random.default_rng(seed); x = -400
    while x < 900:
        w = int(rng.integers(18, 34)); h = int(rng.integers(hmin, hmax)); sx = int(x - camx * par)
        if sx + w > 0 and sx < W:
            a, b = max(0, sx), min(W, sx + w); img[base - h:base, a:b] = col
        if win is not None:   # 창문: 화면 밖이어도 난수를 똑같이 써서 카메라가 움직여도 창이 안 바뀜
            for yy in range(base - h + 4, base - 4, 7):
                for xx in range(sx + 3, sx + w - 3, 6):
                    on = rng.random() < 0.55
                    if on and 0 <= xx < W - 2 and sx + w > 0 and sx < W: img[yy:yy + 3, xx:xx + 2] = win
        x += w + int(rng.integers(2, 8))
WALK = dict(t0=-0.3, t1=2.9, cadence=1.7)   # 첫 프레임부터 걷는 중
def walker_x(t):   # 걷기 이동량(dist)을 실제 위치로: 발이 안 미끄러지게 보폭 기준
    w = A.walk(t, WALK['t0'], WALK['t1'], cadence=WALK['cadence']); return -10 + w['dist'] * 26.0
def scene1(t):
    img = np.zeros((H, W, 3)); grad(img, (255, 150, 110), (90, 60, 140), 0, 230)
    sun_y = 150 + 6 * A.ease_smooth(t / DUR)
    yy, xx = np.mgrid[0:H, 0:W]; img[(xx - 130) ** 2 + (yy - sun_y) ** 2 < 22 ** 2] = (255, 225, 150)
    px = walker_x(t); camx = A.follow(lambda q: walker_x(q), t, 0.35) - 70
    for i in range(3):   # 구름(스스로 흐름)
        cx = (i * 80 + t * (6 + i * 2) - camx * 0.1) % 260 - 40; cy = 60 + i * 22
        img[int(cy):int(cy) + 5, int(cx):int(cx) + 26] = (255, 200, 190); img[int(cy) - 3:int(cy), int(cx) + 6:int(cx) + 18] = (255, 210, 200)
    building_row(img, camx, 0.3, 236, 50, 110, (110, 70, 130), 1)
    building_row(img, camx, 0.7, 246, 40, 90, (60, 40, 90), 2, win=(255, 210, 120))
    img[246:] = (40, 36, 60); img[246:248] = (90, 80, 110)
    for x in range(-100, 600, 24):   # 보도 줄(카메라 따라감)
        sx = int(x - camx); 
        if 0 <= sx < W - 10: img[262, sx:sx + 10] = (80, 74, 100)
    look_up = A.ease_inout(A.ramp(t, 3.05, 3.6))
    pose = PP.puppet_pose(t, walk=WALK, react=[('point', 3.75, 1.45)], seed=3)
    pose['head_pitch'] -= 0.35 * look_up; pose['eye_y'] = A.lerp(pose['eye_y'], -1.0, look_up)
    PP.draw_puppet(img, px - camx, 252, 84, pose, facing=1)
    return img
def scene2(t):
    img = np.zeros((H, W, 3)); grad(img, (10, 8, 40), (50, 30, 90), 0, 246)
    rng = np.random.default_rng(7)
    for i in range(70):   # 별 반짝임
        x, y = int(rng.integers(0, W)), int(rng.integers(0, 220)); tw = 0.5 + 0.5 * math.sin(t * rng.uniform(2, 5) + i)
        img[y, x] = np.array((255, 250, 220)) * (0.35 + 0.65 * tw)
    mt = 0.55   # 유성: 0.55초에 등장, 0.9초 동안 가로지름
    u = A.ease_inout(A.ramp(t, mt, mt + 0.9))
    if 0 < u < 1:
        hx, hy = 200 - 230 * u, 40 + 90 * u
        for k in range(40):
            q = k / 40; x, y = int(hx + 46 * q), int(hy - 18 * q)
            if 0 <= x < W and 0 <= y < H: img[max(0, y - 1):y + 2, x] = np.array((255, 240, 180)) * (1 - q) + img[y, x] * q
        hx0, hx1 = max(0, int(hx) - 2), min(W, int(hx) + 3)
        if hx1 > hx0: img[int(hy) - 2:int(hy) + 3, hx0:hx1] = (255, 255, 230)
    if t > mt + 0.9:   # 땅에 닿은 뒤 번쩍임이 출렁이며 사라짐
        g = abs(A.settle(t, mt + 0.9, 1.0, 1.5, 0.3)) * math.exp(-(t - mt - 0.9) * 0.8)
        img[:246] = img[:246] * (1 - g * 0.4) + np.array((255, 200, 140)) * g * 0.4
    img[246:] = (30, 26, 50); img[246:248] = (70, 60, 100)
    pose = PP.puppet_pose(t, react=[('look', -0.2), ('surprise', mt + 0.25, 1.0), ('point', mt + 1.9)], seed=5)
    if t > mt + 0.2: pose['eye_x'] = A.lerp(0.0, -1.0, A.ease_out(A.ramp(t, mt + 0.2, mt + 0.6)))
    PP.draw_puppet(img, 100, 252, 84, pose, facing=-1)
    cam = A.CamPath([(0.0, (0, 0, 1.0, 0)), (mt + 0.25, (0, 0, 1.0, 0)), (mt + 1.25, (0, 0.06, 1.18, 0)), (DUR, (0, 0.07, 1.22, 0))])
    cx, cy, z, r = cam.at(t)
    return A.warp_view(img, cx, cy, z, r, nearest=True)
def frame(fi):
    T = fi / FPS
    w = A.transition_weight(T, DUR, 0.8)
    if w is None: art = scene1(T) if T < DUR else scene2(T - DUR)
    else: art = A.transition(scene1(T), scene2(T - DUR), w, 'dither')
    im = Image.fromarray(np.clip(art, 0, 255).astype(np.uint8)).resize((540, 960), Image.NEAREST)
    d = ImageDraw.Draw(im); txt = '만약에 · 애니메이터 시험'
    d.text((270 + 1, 60 + 1), txt, font=F, fill=(10, 6, 24), anchor='mm'); d.text((270, 60), txt, font=F, fill=(255, 216, 90), anchor='mm')
    return np.asarray(im.resize((1080, 1920), Image.NEAREST))
if __name__ == '__main__':
    from multiprocessing import Pool
    out = sys.argv[1]
    if out.endswith('.png'):
        ts = [float(x) for x in sys.argv[2].split(',')]
        ims = [Image.fromarray(frame(int(t * FPS))).resize((216, 384)) for t in ts]
        o = Image.new('RGB', (216 * len(ims), 384)); [o.paste(im, (i * 216, 0)) for i, im in enumerate(ims)]; o.save(out); sys.exit()
    p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1080x1920', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-crf', '18', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    with Pool(2) as pool:
        for f in pool.imap(frame, range(int(DUR * 2 * FPS)), chunksize=4): p.stdin.write(f.tobytes())
    p.stdin.close(); p.wait()
