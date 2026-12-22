# 배경 3곳을 그려 hiart.js 의 HI.bg 에 넣는다
import sys, os, json, base64, io
sys.path.insert(0, os.path.dirname(__file__))
from bgs import BGS
from PIL import Image
import numpy as np
OUT = '/mnt/project-files/block-battle-art/out'
src = open('hiart.js').read(); head, body = src.split('const HI = ', 1); HI = json.loads(body.strip().rstrip(';'))
HI['bg'] = {}
for k, fn in BGS.items():
    a = fn(); lum = (a[..., 0] * 0.3 + a[..., 1] * 0.59 + a[..., 2] * 0.11)[..., None]
    calm = a.max(-1, keepdims=True) < 200   # 불빛·달은 그대로, 나머지만 채도·밝기 살짝 내려 캐릭터가 잘 보이게
    a = np.where(calm, (a * 0.86 + lum * 0.14) * 0.93, a)
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGB'); im.save(f'{OUT}/bg_{k}.png')
    b = io.BytesIO(); im.save(b, 'PNG', optimize=True); HI['bg'][k] = 'data:image/png;base64,' + base64.b64encode(b.getvalue()).decode(); print(k, len(b.getvalue()))
open('hiart.js', 'w').write(head + 'const HI = ' + json.dumps(HI) + ';\n')
