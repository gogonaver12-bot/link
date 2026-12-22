import sys, json, base64, io; sys.path.insert(0, '/home/claude/tools')
import numpy as np, cut
from PIL import Image
G = '/mnt/project-files/block-battle-art/gemini/'; O = '/mnt/project-files/block-battle-art/out/'
def sheet_sprites(fn, scale, skip=(), bgshadow=True):
    a = np.array(Image.open(G + fn).convert('RGB')); bg = np.median(a[5:80, 5:80].reshape(-1, 3), 0)
    al = cut.alpha_of(a, bg, shadow=tuple((bg * 0.71).astype(int))); al[-230:, -300:] = False
    lab, f, ids = cut.comps(al)
    found = []
    for i in ids:
        mm = np.kron(lab == i, np.ones((f, f), bool)); M = np.zeros_like(al); M[:mm.shape[0], :mm.shape[1]] = mm; M &= al
        ys, xs = np.nonzero(M)
        if ys.max() - ys.min() > 250: found.append((ys.min() // 500, xs.min(), M, ys.max() - ys.min()))
    found.sort(key=lambda t: (t[0], t[1]))
    return a, found
def enc(arr):
    b = io.BytesIO(); Image.fromarray(arr).save(b, 'PNG', optimize=True); return 'data:image/png;base64,' + base64.b64encode(b.getvalue()).decode()
out = {'hero': {}, 'aura': {}, 'cut': {}}
# 시트 2: 위줄 약초·별마녀·무녀·음유시인·서리궁수 / 아래줄 번개검사·용기사·공허술사·소환사·흑요석기사
ORDER2 = ['mora', 'adel', None, 'elis', 'seryl', 'zero', 'bron', 'kai', 'luka', 'morgan']
a, fs = sheet_sprites('2_idle_all.png', 0)
assert len(fs) == 10, len(fs)
S = 0.21
for (row, x, M, h), id_ in zip(fs, ORDER2):
    if not id_: continue
    spr = cut.make(a, M, max(8, round(h * S)), colors=40); out['hero'][id_] = enc(spr); Image.fromarray(spr).save(O + f'hero_{id_}.png')
# 각성(오라) 모습: 4번 = 위줄 5명, 1번 = 아래줄 5명
for fn, ids in (('4_aura_a.png', ['mora', 'adel', None, 'elis', 'seryl']), ('1_aura_b.png', ['zero', 'bron', 'kai', 'luka', 'morgan'])):
    a, fs = sheet_sprites(fn, 0)
    print(fn, len(fs), [t[3] for t in fs])
    if len(fs) != 5:  # 붙어 있으면 다섯 칸으로 나눔
        bg = np.median(a[5:80, 5:80].reshape(-1, 3), 0); al = cut.alpha_of(a, bg, shadow=tuple((bg * 0.71).astype(int))); al[-230:, -300:] = False
        W = a.shape[1]; fs = []
        colsum = al.sum(0).astype(float); cuts = [0]
        for k in range(1, 5):
            c0 = int(W * k / 5); lo, hi = c0 - 160, c0 + 160; sm = np.convolve(colsum, np.ones(9) / 9, 'same')
            cuts.append(lo + int(np.argmin(sm[lo:hi])))
        cuts.append(W)
        for k in range(5):
            x0, x1 = cuts[k], cuts[k + 1]; sub = al[:, x0:x1]
            lab, f, cids = cut.comps(sub, minpix=300); info = []
            for i in cids:
                ys, xs = np.nonzero(lab == i); edge = xs.min() <= 1 or xs.max() >= lab.shape[1] - 2; info.append((i, len(xs), edge))
            big = max(t[1] for t in info); keep = [t[0] for t in info if t[1] > big * 0.35 or (not t[2] and t[1] > big * 0.04)]
            mm = np.kron(np.isin(lab, keep), np.ones((f, f), bool)); M = np.zeros_like(al); M[:mm.shape[0], x0:x0 + mm.shape[1]] = mm[:, :x1 - x0]; M &= al
            ys, xs = np.nonzero(M); fs.append((0, x0, M, ys.max() - ys.min()))
    for (row, x, M, h), id_ in zip(fs, ids):
        if not id_: continue
        spr = cut.make(a, M, round(h * 0.235), colors=56)
        if spr.shape[1] > 94: spr = cut.make(a, M, int(round(h * 0.235) * 92 / spr.shape[1]), colors=56)
        out['aura'][id_] = enc(spr); Image.fromarray(spr).save(O + f'aura_{id_}.png')
# 컷인: 궁극기 그림 칸 (배경 포함 사각형)
def panel(fn, box, id_, H=200):
    im = Image.open(G + fn).convert('RGB'); k = im.width / 2576; x0, y0, x1, y1 = [round(v * k) for v in box]
    c = im.crop((x0, y0, x1, y1)); w = round(c.width * H / c.height)
    c = c.resize((w, H), Image.Resampling.BOX).quantize(colors=64, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).convert('RGB')
    arr = np.array(c); out['cut'][id_] = enc(arr); Image.fromarray(arr).save(O + f'cut_{id_}.png')
P3 = [(25, 815, 495, 1390), (535, 815, 1010, 1390), None, (1565, 815, 2040, 1390), (2080, 815, 2560, 1390)]
for b, id_ in zip(P3, ['mora', 'adel', None, 'elis', 'seryl']):
    if b: panel('3_skill_a.png', b, id_)
P5 = [(25, 640, 500, 1370), (535, 560, 1015, 1370), (1050, 560, 1530, 1370), (1565, 640, 2045, 1370), (2080, 600, 2560, 1370)]
for b, id_ in zip(P5, ['zero', 'bron', 'kai', 'luka', 'morgan']): panel('5_skill_b.png', b, id_)
json.dump(out, open(O + 'assets.json', 'w'))
print({k: len(v) for k, v in out.items()}, sum(len(s) for v in out.values() for s in v.values()) // 1024, 'KB')
