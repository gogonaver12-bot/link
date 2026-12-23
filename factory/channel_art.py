"""새 채널 그림: 프로필 800x800(글자 없음, 반짝이는 세포 아이콘) + 배너 2560x1440(가운데 안전 영역 1546x423에 문구 + 편 캐릭터 5개).
그림은 모두 코드로 그림. python3 channel_art.py → channel/profile_800.png, channel/banner_2560.png"""
import os, sys, types, math, importlib, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'episodes'))
from bsx import *
FONT = os.path.join(HERE, 'fonts', 'BlackHanSans.ttf')
OUT = os.path.join(HERE, 'channel'); os.makedirs(OUT, exist_ok=True)

def to_img(cv): return Image.fromarray((np.clip(cv, 0, 1) * 255).astype(np.uint8))

def profile(S=800):
    """2배 크기로 그리고 줄여서 매끈하게."""
    N = S * 2; cv = np.zeros((N, N, 3), np.float32)
    bg(cv, '#14060a', '#050103', glow='#7a1d2a', glow_xy=(0.5, 0.5), glow_r=0.75)
    c = N / 2
    # 노란 고리(채널 강조색) — 은은한 빛
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32); d = np.hypot(xx - c, yy - c)
    ring = np.exp(-((d - N * 0.40) / (N * 0.012)) ** 2)
    cv += C('#ffe01a') * ring[..., None] * 0.9; cv += C('#ffb000') * np.exp(-((d - N * 0.40) / (N * 0.05)) ** 2)[..., None] * 0.25
    # 큰 세포(반투명 막 + 핵 + 작은 소기관)
    sphere(cv, c, c, N * 0.33, C('#ff8a7a'), 0.95, 0.38, 0.6, C('#ffd0c0'), 0.45)
    sphere(cv, c + N * 0.05, c + N * 0.04, N * 0.14, C('#c2304a'), 0.92, 0.55, 0.35)
    sphere(cv, c + N * 0.035, c + N * 0.02, N * 0.05, C('#ff6f8a'), 0.8, 0.7, 0.2)
    R = np.random.default_rng(5)
    for i in range(14):
        a = R.uniform(0, 6.28); r = R.uniform(0.17, 0.27) * N
        sphere(cv, c + math.cos(a) * r, c + math.sin(a) * r * 0.95, R.uniform(0.012, 0.026) * N, C('#ffe9a0') if i % 3 == 0 else C('#ffc2b2'), 0.85, 0.8, 0.3)
    # 빨간 신호 점 하나(채널 포인트)
    glow_dot(cv, c - N * 0.17, c - N * 0.17, N * 0.018, C('#ff4038'), 1.2)
    bloom(cv, 0.75, 18, 0.5); finish(cv, None, 0.5, 0)
    im = to_img(cv).resize((S, S), Image.LANCZOS)
    im.save(os.path.join(OUT, 'profile_800.png')); return im

def end_frame(mod, u=0.45, t=1.2):
    m = importlib.import_module(mod)
    c = types.SimpleNamespace(u=u, t=t, dur=3.0, T=t, k=99, rng=np.random.default_rng(3), W=720, H=550, name='end', end=True)
    c.cv = np.zeros((550, 720, 3), np.float32); m.SHOTS['end'](c)
    return to_img(c.cv)

def banner():
    W, H = 2560, 1440; img = Image.new('RGB', (W, H), (0, 0, 0))
    cv = np.zeros((H, W, 3), np.float32); bg(cv, '#0c0c10', '#020203', glow='#3a0f18', glow_xy=(0.5, 0.5), glow_r=0.55)
    # 데스크톱에서 보이는 양옆 띠(안전 영역 밖)에 흐린 세포들 — 깊이감
    R = np.random.default_rng(9)
    for i in range(46):
        x = R.uniform(0, W); y = R.uniform(470, 970)
        if 480 < x < 2080 and y < 940: continue
        r = R.uniform(14, 60); col = [C('#ff8a7a'), C('#ffd0c0'), C('#c2304a'), C('#ffe9a0')][i % 4]
        sphere(cv, x, y, r, col, R.uniform(0.25, 0.6), 0.5, 0.5, None, 0.4)
    cv[:] = blur(cv, 5)
    for i in range(18):
        x = R.choice([R.uniform(60, 460), R.uniform(2100, 2500)]); y = R.uniform(520, 920); r = R.uniform(10, 26)
        cell(cv, x, y, r, C('#ff9c8c'), C('#c2304a'), a=0.9)
    bloom(cv, 0.8, 14, 0.4)
    img = to_img(cv)
    # 안전 영역 1546x423 (x 507~2053, y 508~931)
    sx0, sy0, sx1, sy1 = 507, 508, 2053, 931
    mods = ['bs01_goosebumps', 'bs02_pruney_fingers', 'bs03_stomach_growl', 'bs05_hiccups', 'bs04_stomach_acid']
    tiles = [end_frame(m) for m in mods]
    # 캐릭터 타일: 위쪽 2/3만 잘라(공유 상자 자리 제외) 둥근 창으로, 안전 영역 아래쪽 줄에 5개
    tw, th = 280, 220; gap = 26; total = 5 * tw + 4 * gap; x = (W - total) // 2; y = sy1 - th - 8
    for i, t in enumerate(tiles):
        crop = t.crop((90, 0, 630, 425)).resize((tw, th), Image.LANCZOS)
        mask = Image.new('L', (tw, th), 0); ImageDraw.Draw(mask).rounded_rectangle([0, 0, tw - 1, th - 1], 26, fill=255)
        sh = Image.new('L', (tw + 60, th + 60), 0); ImageDraw.Draw(sh).rounded_rectangle([30, 34, tw + 30, th + 34], 26, fill=170)
        img.paste((0, 0, 0), (x + i * (tw + gap) - 30, y - 30), sh.filter(ImageFilter.GaussianBlur(14)))
        img.paste(crop, (x + i * (tw + gap), y), mask)
        d = ImageDraw.Draw(img); d.rounded_rectangle([x + i * (tw + gap), y, x + i * (tw + gap) + tw - 1, y + th - 1], 26, outline=(255, 224, 26) if i == 2 else (60, 60, 70), width=3)
    d = ImageDraw.Draw(img)
    f1 = ImageFont.truetype(FONT, 104); f2 = ImageFont.truetype(FONT, 50)
    t1a, t1b = '내 몸의 ', '진짜 이유'
    w1 = f1.getlength(t1a + t1b); xx = (W - w1) / 2; yy = sy0 + 70
    d.text((xx, yy), t1a, font=f1, fill=(255, 255, 255), anchor='lm', stroke_width=6, stroke_fill=(0, 0, 0))
    d.text((xx + f1.getlength(t1a), yy), t1b, font=f1, fill=(255, 224, 26), anchor='lm', stroke_width=6, stroke_fill=(0, 0, 0))
    sub = '30초 몸 상식 과학 · 출처 확인한 사실만'
    d.text((W / 2, yy + 96), sub, font=f2, fill=(210, 210, 220), anchor='mm')
    # 빨간 점 포인트
    d.ellipse([xx - 46, yy - 14, xx - 18, yy + 14], fill=(255, 64, 56))
    img.save(os.path.join(OUT, 'banner_2560.png'))
    # 확인용: 안전 영역 표시본
    chk = img.copy(); ImageDraw.Draw(chk).rectangle([sx0, sy0, sx1, sy1], outline=(0, 255, 0), width=3); chk.resize((1280, 720)).save('/tmp/banner_check.jpg')
    return img

if __name__ == '__main__':
    profile(); banner(); print('ok')
