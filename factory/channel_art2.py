"""새 채널 그림 2판(12-24, 민님 '징그러워서 딴 걸로'): 밝고 깔끔한 평면 그림.
프로필 = 하늘색 원 + 흰 사람 실루엣 + 머리 위 노란 전구(생각) + 돋보기 속 빨간 하트.
배너 = 밝은 하늘·민트 배경 + 안전 영역 1546x423에 문구 + 둥근 아이콘 5개(세포·내장 그림 없음).
python3 channel_art2.py → channel/profile_800.png, channel/banner_2560.png (옛 그림은 channel/old/)"""
import os, math, shutil
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, 'channel')
FONT = os.path.join(HERE, 'fonts', 'BlackHanSans.ttf')
SS = 4
NAVY = (27, 42, 74); YEL = (255, 206, 46); YEL2 = (255, 170, 20); RED = (255, 86, 96); WHITE = (255, 255, 255)

def grad(w, h, top, bot):
    im = Image.new('RGB', (w, h)); px = ImageDraw.Draw(im)
    for y in range(h):
        t = y / max(1, h - 1); px.line([(0, y), (w, y)], fill=tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3)))
    return im

def shadow(base, shape_fn, off=(0, 18), blur=22, alpha=60):
    sh = Image.new('L', base.size, 0); shape_fn(ImageDraw.Draw(sh), 255)
    sh = sh.filter(ImageFilter.GaussianBlur(blur)); layer = Image.new('RGBA', base.size, (20, 40, 80, 0))
    layer.putalpha(sh.point(lambda v: v * alpha // 255)); base.alpha_composite(layer, off)

def bulb(d, cx, cy, r, glow=True, img=None):
    """전구: 유리(노랑) + 받침(회색 줄 2개) + 반짝 빛줄기."""
    if glow and img is not None:
        g = Image.new('L', img.size, 0); ImageDraw.Draw(g).ellipse([cx - r * 1.5, cy - r * 1.5, cx + r * 1.5, cy + r * 1.3], fill=110)
        g = g.filter(ImageFilter.GaussianBlur(r * 0.55)); lay = Image.new('RGBA', img.size, YEL + (0,)); lay.putalpha(g); img.alpha_composite(lay)
        d = ImageDraw.Draw(img)
    for k in range(8):   # 빛줄기
        a = -math.pi / 2 + (k - 3.5) * 0.42
        if abs(k - 3.5) > 3.2: continue
        x1, y1 = cx + math.cos(a) * r * 1.45, cy + math.sin(a) * r * 1.45; x2, y2 = cx + math.cos(a) * r * 1.95, cy + math.sin(a) * r * 1.95
        d.line([(x1, y1), (x2, y2)], fill=YEL, width=int(r * 0.2)); 
        for (x, y) in ((x1, y1), (x2, y2)): d.ellipse([x - r * 0.1, y - r * 0.1, x + r * 0.1, y + r * 0.1], fill=YEL)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=YEL)
    d.polygon([(cx - r * 0.62, cy + r * 0.62), (cx + r * 0.62, cy + r * 0.62), (cx + r * 0.42, cy + r * 1.15), (cx - r * 0.42, cy + r * 1.15)], fill=YEL)
    d.ellipse([cx - r * 0.55, cy - r * 0.62, cx - r * 0.12, cy - r * 0.2], fill=(255, 240, 170))   # 반사광
    for i, yy in enumerate((1.18, 1.42)):
        w = r * (0.5 - i * 0.05); d.rounded_rectangle([cx - w, cy + r * yy, cx + w, cy + r * (yy + 0.2)], radius=r * 0.1, fill=(150, 166, 190))
    d.ellipse([cx - r * 0.22, cy + r * 1.58, cx + r * 0.22, cy + r * 1.8], fill=(110, 126, 150))

def heart(d, cx, cy, s, col=RED):
    d.ellipse([cx - s, cy - s * 0.75, cx, cy + s * 0.25], fill=col); d.ellipse([cx, cy - s * 0.75, cx + s, cy + s * 0.25], fill=col)
    d.polygon([(cx - s * 0.97, cy - s * 0.1), (cx + s * 0.97, cy - s * 0.1), (cx, cy + s * 1.05)], fill=col)

def magnifier(d, cx, cy, r, lw):
    a = math.radians(45); hx, hy = cx + math.cos(a) * r * 1.05, cy + math.sin(a) * r * 1.05
    d.line([(hx, hy), (cx + math.cos(a) * r * 1.9, cy + math.sin(a) * r * 1.9)], fill=NAVY, width=int(lw * 1.7))
    d.ellipse([cx - r - lw / 2, cy - r - lw / 2, cx + r + lw / 2, cy + r + lw / 2], fill=NAVY)
    d.ellipse([cx - r + lw / 2, cy - r + lw / 2, cx + r - lw / 2, cy + r - lw / 2], fill=(235, 248, 255))
    heart(d, cx, cy - r * 0.05, r * 0.5)

def profile(S=800):
    N = S * SS; img = Image.new('RGBA', (N, N), (0, 0, 0, 0))
    disc = grad(N, N, (110, 205, 255), (52, 150, 235)).convert('RGBA')
    m = Image.new('L', (N, N), 0); ImageDraw.Draw(m).ellipse([0, 0, N, N], fill=255); img.paste(disc, (0, 0), m)
    d = ImageDraw.Draw(img); c = N / 2
    # 사람 실루엣(머리 + 어깨) — 원 안에 잘리게
    body = Image.new('L', (N, N), 0); bd = ImageDraw.Draw(body)
    bd.ellipse([c - N * 0.33, N * 0.66, c + N * 0.33, N * 1.25], fill=255)
    bd.ellipse([c - N * 0.155, N * 0.36, c + N * 0.155, N * 0.67], fill=255)
    body = Image.composite(body, Image.new('L', (N, N), 0), m)
    shadow(img, lambda dd, f: dd.bitmap((0, 0), body, fill=f), off=(0, int(N * 0.012)), blur=N * 0.02, alpha=70)
    wl = Image.new('RGBA', (N, N), WHITE + (255,)); img.paste(wl, (0, 0), body)
    # 머리 위 전구
    bulb(d, c + N * 0.0, N * 0.205, N * 0.085, True, img); d = ImageDraw.Draw(img)
    # 가슴 위 돋보기 + 하트
    magnifier(d, c + N * 0.1, N * 0.82, N * 0.085, N * 0.022)
    out = img.resize((S, S), Image.LANCZOS)
    bgc = Image.new('RGBA', (S, S), (52, 150, 235, 255)); bgc.alpha_composite(out)   # 모서리도 채움(유튜브가 원으로 자름)
    bgc.convert('RGB').save(os.path.join(OUT, 'profile_800.png')); return out

def icon_tile(sz, kind):
    N = sz * SS; t = Image.new('RGBA', (N, N), (0, 0, 0, 0)); d = ImageDraw.Draw(t); c = N / 2
    shadow(t, lambda dd, f: dd.ellipse([N * 0.06, N * 0.06, N * 0.94, N * 0.94], fill=f), off=(0, int(N * 0.03)), blur=N * 0.03, alpha=55)
    d = ImageDraw.Draw(t); cols = {'bulb': (255, 247, 214), 'heart': (255, 228, 230), 'drop': (220, 242, 255), 'moon': (232, 230, 255), 'mag': (226, 250, 240)}
    d.ellipse([N * 0.06, N * 0.06, N * 0.94, N * 0.94], fill=cols[kind])
    if kind == 'bulb': bulb(d, c, c - N * 0.08, N * 0.17, False)
    elif kind == 'heart': heart(d, c, c - N * 0.05, N * 0.24)
    elif kind == 'drop':
        d.ellipse([c - N * 0.2, c - N * 0.08, c + N * 0.2, c + N * 0.32], fill=(70, 170, 245))
        d.polygon([(c - N * 0.185, c + N * 0.04), (c + N * 0.185, c + N * 0.04), (c, c - N * 0.32)], fill=(70, 170, 245))
        d.ellipse([c - N * 0.11, c + N * 0.02, c - N * 0.03, c + N * 0.14], fill=(200, 235, 255))
    elif kind == 'moon':
        d.ellipse([c - N * 0.24, c - N * 0.24, c + N * 0.24, c + N * 0.24], fill=(255, 200, 60))
        d.ellipse([c - N * 0.1, c - N * 0.34, c + N * 0.34, c + N * 0.1], fill=cols['moon'])
        for (x, y, r) in ((0.62, 0.36, 0.035), (0.7, 0.55, 0.025)): d.ellipse([N * x - N * r, N * y - N * r, N * x + N * r, N * y + N * r], fill=(255, 200, 60))
    elif kind == 'mag': magnifier(d, c - N * 0.05, c - N * 0.05, N * 0.17, N * 0.045)
    return t.resize((sz, sz), Image.LANCZOS)

def banner(W=2560, H=1440):
    img = grad(W, H, (196, 236, 255), (222, 250, 238)).convert('RGBA'); d = ImageDraw.Draw(img)
    import random; R = random.Random(7)
    for i in range(46):   # 옆 띠: 파스텔 동그라미·반짝이(세포 그림 없음)
        x = R.choice([R.uniform(0, 480), R.uniform(W - 480, W), R.uniform(0, W)]); y = R.uniform(0, H)
        if 505 < x < 2055 and 495 < y < 945: continue
        r = R.uniform(10, 46); col = R.choice([(255, 255, 255, 150), (255, 226, 120, 130), (150, 210, 255, 130), (255, 190, 200, 120)])
        lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); ImageDraw.Draw(lay).ellipse([x - r, y - r, x + r, y + r], fill=col); img.alpha_composite(lay)
    # 안전 영역(1546x423, 가운데) 안: 왼쪽 프로필 마크, 가운데 문구, 아래 아이콘 줄
    sx0, sy0 = (W - 1546) // 2, (H - 423) // 2
    mark = profile(800).resize((300, 300), Image.LANCZOS)
    mm = Image.new('L', (300, 300), 0); ImageDraw.Draw(mm).ellipse([0, 0, 299, 299], fill=255)
    shadow(img, lambda dd, f: dd.ellipse([sx0 + 40, sy0 + 60, sx0 + 340, sy0 + 360], fill=f), off=(0, 12), blur=18, alpha=60)
    img.paste(mark, (sx0 + 40, sy0 + 60), mm); d = ImageDraw.Draw(img)
    f1 = ImageFont.truetype(FONT, 132); f2 = ImageFont.truetype(FONT, 52)
    tx = sx0 + 400; ty = sy0 + 40
    a = '내 몸의 '; b = '진짜 이유'
    wa = d.textlength(a, font=f1); wb = d.textlength(b, font=f1)
    bb = d.textbbox((tx + wa, ty), b, font=f1); hy = bb[1] + (bb[3] - bb[1]) * 0.52
    d.rounded_rectangle([tx + wa - 14, hy, tx + wa + wb + 14, bb[3] + 10], radius=18, fill=YEL)   # 형광펜
    d.text((tx, ty), a, font=f1, fill=NAVY); d.text((tx + wa, ty), b, font=f1, fill=NAVY)
    s1 = '30초 몸 상식 과학'; w1 = d.textlength(s1, font=f2); d.text((tx + 4, ty + 175), s1, font=f2, fill=(52, 96, 150))
    dx = tx + 4 + w1 + 34; d.ellipse([dx - 7, ty + 175 + 17, dx + 7, ty + 175 + 31], fill=(52, 96, 150))
    d.text((dx + 34, ty + 175), '출처 확인한 사실만', font=f2, fill=(52, 96, 150))
    for i, k in enumerate(['bulb', 'heart', 'drop', 'moon', 'mag']):
        tile = icon_tile(118, k); img.alpha_composite(tile, (int(tx + i * 138), sy0 + 290))
    img.convert('RGB').save(os.path.join(OUT, 'banner_2560.png'), optimize=True); return img

if __name__ == '__main__':
    old = os.path.join(OUT, 'old'); os.makedirs(old, exist_ok=True)
    for f in ('profile_800.png', 'banner_2560.png'):
        p = os.path.join(OUT, f)
        if os.path.exists(p) and not os.path.exists(os.path.join(old, f)): shutil.copy(p, os.path.join(old, f))
    profile(); banner()
