import sys, os, json, base64, io
sys.path.insert(0, os.path.dirname(__file__))
import gale
OUT = '/mnt/project-files/block-battle-art/out'
src = open('hiart.js').read(); head, body = src.split('const HI = ', 1); HI = json.loads(body.strip().rstrip(';'))
for g, fn in (('hero', gale.hero), ('aura', gale.aura), ('cut', gale.cut)):
    im = fn(); im.save(f'{OUT}/{g}_fin.png'); b = io.BytesIO(); im.save(b, 'PNG', optimize=True)
    HI[g]['fin'] = 'data:image/png;base64,' + base64.b64encode(b.getvalue()).decode(); print(g, im.size)
open('hiart.js', 'w').write(head + 'const HI = ' + json.dumps(HI) + ';\n')
