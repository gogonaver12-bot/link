import numpy as np, sys, json
from PIL import Image
def runs(v, mingap, minlen):
    on = v > 0; out = []; i = 0; n = len(v)
    while i < n:
        if on[i]:
            j = i
            while j < n and (on[j] or (j + mingap < n and on[j:j + mingap].any())): j += 1
            if j - i >= minlen: out.append((i, j))
            i = j
        else: i += 1
    return out
def boxes(path, thr=30, mingap=25, minlen=120):
    a = np.array(Image.open(path).convert('RGB')).astype(int)
    bg = np.median(a[5:80, 5:80].reshape(-1, 3), 0)
    d = np.sqrt(((a - bg) ** 2).sum(-1)); m = d > thr
    m[a.shape[0] - 260:, a.shape[1] - 260:] = False  # 제미나이 별 로고
    res = []
    for (y0, y1) in runs(m.sum(1) > 3, mingap, minlen):
        band = m[y0:y1]
        for (x0, x1) in runs(band.sum(0) > 2, mingap, 60):
            sub = band[:, x0:x1]; ys = np.nonzero(sub.sum(1))[0]
            res.append([int(y0 + ys[0]), int(y0 + ys[-1] + 1), int(x0), int(x1)])
    return bg.tolist(), res
if __name__ == '__main__':
    bg, r = boxes(sys.argv[1]); print('bg', bg)
    for b in r: print(b, b[1] - b[0], b[3] - b[2])
