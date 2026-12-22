# 몬스터 9종을 그려 hiart.js 의 HI.foe 에 넣는다
import sys, os, json, base64, io
sys.path.insert(0, os.path.dirname(__file__))
from monsters import SPRITES
OUT = '/mnt/project-files/block-battle-art/out'
src = open('hiart.js').read(); head, body = src.split('const HI = ', 1)
HI = json.loads(body.strip().rstrip(';'))
HI['foe'] = {}
for k, fn in SPRITES.items():
    im = fn(); im.save(f'{OUT}/foe_{k}.png'); b = io.BytesIO(); im.save(b, 'PNG', optimize=True)
    HI['foe'][k] = 'data:image/png;base64,' + base64.b64encode(b.getvalue()).decode(); print(k, im.size, len(b.getvalue()))
open('hiart.js', 'w').write(head + 'const HI = ' + json.dumps(HI) + ';\n')
