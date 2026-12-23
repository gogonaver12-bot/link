"""도트 원리 애니메이터 시연: 피스톤·크랭크(박자 강세에 예비 동작·오버슈트), 압력계 바늘(늦게 따라오다 출렁 멈춤),
기어(속도 램프를 적분한 회전 — 갑자기 돌지 않음), 0.8초 디더 넘김, 0.8초 이상 키프레임 카메라."""
import sys, math, subprocess, numpy as np
sys.path.insert(0, '/mnt/project-files/animator'); import animator as A
from PIL import Image, ImageDraw, ImageFont
W, H, FPS, DUR = 180, 320, 30, 4.8
BPM = 100; BEATS = np.arange(0.3, 12, 60 / BPM)
F = ImageFont.truetype('/usr/share/fonts/opentype/unifont/unifont.otf', 16)
OUT = (24, 20, 37); STEEL = [(60, 70, 90), (100, 112, 135), (150, 165, 190), (210, 220, 235)]
def box(d, x0, y0, x1, y1, ramp=STEEL):
    d.rectangle([x0 - 1, y0 - 1, x1 + 1, y1 + 1], fill=OUT); d.rectangle([x0, y0, x1, y1], fill=ramp[1])
    d.rectangle([x0, y0, x1, y0 + max(1, (y1 - y0) // 5)], fill=ramp[2]); d.line([x0, y0, x1, y0], fill=ramp[3]); d.rectangle([x0, y1 - max(1, (y1 - y0) // 6), x1, y1], fill=ramp[0])
def gear(d, cx, cy, r, n, ang, col):
    pts = []
    for i in range(n * 2):
        a = ang + i * math.pi / n; rr = r + (2 if i % 2 == 0 else -1)
        for da in (-0.5, 0.5):
            aa = a + da * math.pi / n * 0.9; pts.append((cx + rr * math.cos(aa), cy + rr * math.sin(aa)))
    d.polygon(pts, fill=col[1], outline=OUT); d.ellipse([cx - r * 0.55, cy - r * 0.55, cx + r * 0.55, cy + r * 0.55], fill=col[2], outline=OUT)
    d.ellipse([cx - 3, cy - 3, cx + 3, cy + 3], fill=OUT)
    for k in range(3):
        a = ang + k * 2.094; d.line([cx, cy, cx + r * 0.5 * math.cos(a), cy + r * 0.5 * math.sin(a)], fill=col[0], width=2)
def scene1(t):
    im = Image.new('RGB', (W, H), (34, 30, 52)); d = ImageDraw.Draw(im)
    for y in range(0, H, 8): d.line([0, y, W, y], fill=(38, 34, 58))
    # 크랭크 각도: 박마다 반 바퀴, 박 직전 살짝 뒤로(예비) → 박에 확 → 살짝 넘쳤다 자리
    i = int(np.searchsorted(BEATS, t, 'right')) - 1; tb = BEATS[max(0, i)]; nb = BEATS[max(0, i) + 1]
    seg = A.ease_out_back(A.ramp(t, tb, tb + 0.35), 1.2) if i >= 0 else 0
    pre = -0.06 * A.ease_in(A.ramp(t, nb - 0.12, nb))
    ang = math.pi * (max(0, i) + seg + pre) - math.pi / 2   # 짝수 박 = 핀이 맨 위(피스톤 맨 위, 폭발)
    cx, cy, R = 110, 230, 22
    box(d, 82, 70, 138, 182)                                    # 실린더 벽
    d.rectangle([88, 76, 132, 180], fill=(18, 14, 28))
    px, py = cx + R * math.cos(ang), cy + R * math.sin(ang)
    pist_y = py - 70                                            # 피스톤 높이 = 크랭크 핀 높이 - 막대 길이(근사)
    hit = A.beat_hit(t, BEATS[0::2], 0.18)   # 피스톤이 맨 위인 박에서만 폭발
    if hit > 0.05:                                              # 폭발 불꽃(박 강세)
        fl = int(18 * hit); d.ellipse([110 - fl, 84 - fl // 2, 110 + fl, 84 + fl // 2], fill=(255, 170, 60)); d.ellipse([110 - fl // 2, 84 - fl // 4, 110 + fl // 2, 84 + fl // 4], fill=(255, 240, 150))
    box(d, 90, pist_y - 14, 130, pist_y + 6, [(140, 70, 50), (200, 110, 70), (235, 160, 110), (255, 210, 170)])
    d.line([110, pist_y, px, py], fill=OUT, width=7); d.line([110, pist_y, px, py], fill=STEEL[2], width=4)
    d.ellipse([cx - R - 6, cy - R - 6, cx + R + 6, cy + R + 6], fill=STEEL[0], outline=OUT)
    d.ellipse([px - 4, py - 4, px + 4, py + 4], fill=STEEL[3], outline=OUT); d.ellipse([cx - 5, cy - 5, cx + 5, cy + 5], fill=OUT)
    # 압력계: 바늘이 폭발을 0.12초 늦게 따라가고 출렁이며 멈춤(2차 동작)
    gx, gy = 46, 110; d.ellipse([gx - 20, gy - 20, gx + 20, gy + 20], fill=(230, 226, 210), outline=OUT, width=2)
    for k in range(7):
        a = math.pi * (0.8 + 1.4 * k / 6); d.line([gx + 15 * math.cos(a), gy + 15 * math.sin(a), gx + 19 * math.cos(a), gy + 19 * math.sin(a)], fill=OUT)
    val = A.follow(lambda q: A.beat_hit(q, BEATS, 0.3), t, 0.12, 8) + 0.15 * sum(A.settle(t, b + 0.1, 0.4, 3.0, 0.3) for b in BEATS if b < t)
    a = math.pi * (0.8 + 1.4 * min(1.1, max(0, 0.15 + 0.8 * val)))
    d.line([gx, gy, gx + 15 * math.cos(a), gy + 15 * math.sin(a)], fill=(220, 40, 40), width=2); d.ellipse([gx - 2, gy - 2, gx + 2, gy + 2], fill=OUT)
    d.line([gx, gy + 20, gx, 150], fill=STEEL[1], width=3); d.line([gx, 150, 82, 150], fill=STEEL[1], width=3)
    arr = np.asarray(im).astype(np.float32)
    cam = A.CamPath([(0, (-0.02, 0.0, 1.05, 0)), (1.6, (-0.02, 0.0, 1.05, 0)), (3.4, (-0.05, -0.05, 1.28, 0)), (DUR, (-0.06, -0.05, 1.32, 0))])
    cx_, cy_, z, r = cam.at(t); return A.warp_view(arr, cx_, cy_, z, r, nearest=True)
def scene2(t):
    im = Image.new('RGB', (W, H), (30, 34, 52)); d = ImageDraw.Draw(im)
    for y in range(0, H, 8): d.line([0, y, W, y], fill=(34, 38, 58))
    # 기어: 속도가 0.6초에 걸쳐 올라감 → 회전 = 속도 적분(갑자기 안 돌고 무게감 있게)
    sp_int = A._trap_integral(t, 0.4, 99, 0.9, 0.5)
    a1 = sp_int * 2.4; r1, r2, r3 = 28, 16, 22
    jig = 0.6 * A.beat_hit(t, BEATS, 0.1)
    gear(d, 58, 150, r1, 16, a1, [(150, 110, 40), (215, 170, 60), (245, 215, 110)])
    gear(d, 58 + r1 + r2 + 1, 150 + jig, r2, 10, -a1 * r1 / r2 + 0.16, STEEL)
    gear(d, 58 + r1 + r2 + 1, 150 + r2 + r3 + 1, r3, 13, a1 * r1 / r3 + 0.1, [(70, 120, 80), (110, 180, 110), (170, 225, 150)])
    # 물린 자리 불꽃(박마다 튀어 떨어짐)
    for b in BEATS:
        u = t - b
        if 0 <= u < 0.5:
            for k in range(5):
                sx = 58 + r1 + 2 + k * 2 - 4 + u * (k - 2) * 30; sy = 150 - 6 + u * -25 + 80 * u * u
                if 0 <= sx < W and 0 <= sy < H: d.point((sx, sy), fill=(255, 230, 120))
    arr = np.asarray(im).astype(np.float32)
    cam = A.CamPath([(0, (-0.1, 0, 1.5, 0)), (0.8, (-0.1, 0, 1.5, 0)), (2.6, (0.0, 0.03, 1.15, 0)), (DUR, (0.0, 0.03, 1.1, 0))])
    cx_, cy_, z, r = cam.at(t); return A.warp_view(arr, cx_, cy_, z, r, nearest=True)
def frame(fi):
    T = fi / FPS; w = A.transition_weight(T, DUR, 0.8)
    art = (scene1(T) if T < DUR else scene2(T - DUR)) if w is None else A.transition(scene1(T), scene2(T - DUR), w, 'dither')
    im = Image.fromarray(np.clip(art, 0, 255).astype(np.uint8)).resize((540, 960), Image.NEAREST); d = ImageDraw.Draw(im)
    for txt, y, col in (('도트 원리 · 애니메이터 시험', 70, (255, 216, 90)), ('박에 맞춰 예비 동작 → 오버슈트', 860, (255, 255, 255))):
        d.text((271, y + 1), txt, font=F, fill=OUT, anchor='mm'); d.text((270, y), txt, font=F, fill=col, anchor='mm')
    return np.asarray(im.resize((1080, 1920), Image.NEAREST))
def beat_wav(path, dur):
    sr = 44100; x = np.zeros(int(sr * dur), np.float32); tt = np.arange(int(sr * 0.25)) / sr
    kick = np.sin(2 * np.pi * (50 + 90 * np.exp(-tt * 30)) * tt) * np.exp(-tt * 12)
    for b in BEATS:
        i = int(b * sr)
        if i < len(x): n = min(len(kick), len(x) - i); x[i:i + n] += 0.6 * kick[:n]
    import wave
    with wave.open(path, 'w') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())
if __name__ == '__main__':
    out = sys.argv[1]
    if out.endswith('.png'):
        ts = [float(x) for x in sys.argv[2].split(',')]
        ims = [Image.fromarray(frame(int(t * FPS))).resize((216, 384)) for t in ts]
        o = Image.new('RGB', (216 * len(ims), 384)); [o.paste(im, (i * 216, 0)) for i, im in enumerate(ims)]; o.save(out); sys.exit()
    from multiprocessing import Pool
    beat_wav('/tmp/an/dp_beat.wav', DUR * 2)
    p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1080x1920', '-r', str(FPS), '-i', '-', '-i', '/tmp/an/dp_beat.wav', '-c:v', 'libx264', '-crf', '18', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-shortest', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    with Pool(2) as pool:
        for f in pool.imap(frame, range(int(DUR * 2 * FPS)), chunksize=4): p.stdin.write(f.tobytes())
    p.stdin.close(); p.wait()
