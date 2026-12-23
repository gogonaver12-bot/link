"""장면 미리보기: python3 shotview.py <편모듈> <장면이름> [u값들] -> /tmp/bsv/<장면>_u.png 한 장(가로로 이어 붙임)"""
import sys, os, types, importlib, numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'episodes'))
mod = importlib.import_module(sys.argv[1]); name = sys.argv[2]
us = [float(x) for x in (sys.argv[3].split(',') if len(sys.argv) > 3 else ['0', '0.5', '1'])]
dur = float(os.environ.get('DUR', 1.4)); ims = []
for u in us:
    c = types.SimpleNamespace(u=u, t=u * dur, dur=dur, T=u * dur, k=0, rng=np.random.default_rng(3), W=720, H=550, name=name, end=False)
    c.cv = np.zeros((550, 720, 3), np.float32); mod.SHOTS[name](c)
    ims.append(Image.fromarray((np.clip(c.cv, 0, 1) * 255).astype(np.uint8)))
os.makedirs('/tmp/bsv', exist_ok=True); W = sum(i.width for i in ims); out = Image.new('RGB', (W, 550)); x = 0
for i in ims: out.paste(i, (x, 0)); x += i.width
p = f'/tmp/bsv/{sys.argv[1]}_{name}.png'; out.resize((W // 2, 275)).save(p); print(p)
