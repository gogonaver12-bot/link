# 제미나이 시트 -> 게임 스프라이트: 배경·그림자 지우기, 축소, 색 줄이기, 외곽선
import numpy as np
from PIL import Image
from collections import deque
def comps(mask, minpix=2000):
    h, w = mask.shape; f = 4; sm = mask[:h//f*f, :w//f*f].reshape(h//f, f, w//f, f).any(axis=(1, 3))
    H, W = sm.shape; lab = np.zeros((H, W), int); n = 0; out = []
    for y in range(H):
        for x in range(W):
            if sm[y, x] and not lab[y, x]:
                n += 1; q = deque([(y, x)]); lab[y, x] = n; pts = []
                while q:
                    cy, cx = q.popleft(); pts.append((cy, cx))
                    for dy in (-2, -1, 0, 1, 2):
                        for dx in (-2, -1, 0, 1, 2):
                            yy, xx = cy + dy, cx + dx
                            if 0 <= yy < H and 0 <= xx < W and sm[yy, xx] and not lab[yy, xx]: lab[yy, xx] = n; q.append((yy, xx))
                if len(pts) * f * f >= minpix: out.append(n)
    return lab, f, out
def alpha_of(a, bg, shadow=(27, 24, 39)):
    ai = a.astype(int); d = np.sqrt(((ai - bg) ** 2).sum(-1)); ds = np.sqrt(((ai - np.array(shadow)) ** 2).sum(-1))
    return ~((d < 15) | (ds < 9))
def make(a, m, target_h, colors=40, outline=(16, 9, 24)):
    ys, xs = np.nonzero(m); a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]; m = m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    s = target_h / a.shape[0]; W = max(1, round(a.shape[1] * s)); H = target_h
    pre = np.dstack([a * m[..., None], m * 255]).astype(np.uint8)
    im = Image.fromarray(pre, 'RGBA'); small = np.array(im.resize((W, H), Image.Resampling.BOX)).astype(float)
    al = small[..., 3] / 255; rgb = np.where(al[..., None] > 0, small[..., :3] / np.maximum(al[..., None], 1e-3), 0)
    keep = al > 0.45
    rgb8 = np.clip(rgb, 0, 255).astype(np.uint8)
    q = np.array(Image.fromarray(rgb8).quantize(colors=colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).convert('RGB'))
    out = np.zeros((H + 2, W + 2, 4), np.uint8); out[1:-1, 1:-1, :3] = q; out[1:-1, 1:-1, 3] = keep * 255
    A = out[..., 3] > 0; n = np.zeros_like(A)
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)): n |= np.roll(np.roll(A, dy, 0), dx, 1)
    out[n & ~A] = (*outline, 255)
    return out
