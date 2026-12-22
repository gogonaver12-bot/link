"""도트 원리 다국어판: 장면 모듈 글자(속도표·부제·자막·이름표)를 번역표로 바꿔 끼운다.
번역표: dot-principle/i18n/<lang>.json  {"strings": {"한글": "번역"}, "speed": {"real": "...", "slow": "1/{n} ...", "fast": "{n}x ..."}, "episodes": {...}}
사용: DP_LANG=ja 로 dp_render.py 를 돌리면 자동 적용(dp_render.py가 apply 호출)."""
import os, re, json
from PIL import ImageDraw, Image, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
TTF = '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'
MAX_W = {'cap': 510, 'sub': 510, 'tag': 230, 'speed': 510}   # 출력 540px 기준, 양옆 여백
SIZES = {'cap': 32, 'sub': 19, 'tag': 24, 'speed': 42}
HANGUL = re.compile('[가-힣]')
NUM = re.compile(r'\d[\d,.]*|[→←↑↓]')
ROOT = os.path.dirname(HERE)

def norm(t):
    """숫자를 {n}으로: 장면 코드가 숫자를 끼워 만드는 글('1,000번')도 같은 번역 틀로 찾게."""
    return re.sub(r'\s+', ' ', NUM.sub('{n}', t)).strip()

def scene_templates():
    """장면 코드(episodes_code/ep3_*.py, lab3d.py) 안 한글 글자를 틀로 모음. f-string의 {식}과 숫자는 {n}."""
    import tokenize, io, glob
    files = sorted(glob.glob(os.path.join(ROOT, 'episodes_code', 'ep3_*.py'))) + [os.path.join(ROOT, 'lab3d.py')]
    out = []
    for f in files:
        toks = list(tokenize.generate_tokens(io.StringIO(open(f, encoding='utf-8').read()).readline))
        i = 0
        while i < len(toks):
            t = toks[i]
            if t.type == tokenize.STRING:
                try: v = eval(t.string)
                except Exception: v = ''
                if isinstance(v, str): out.append(v)
            elif t.type == getattr(tokenize, 'FSTRING_START', -1):
                depth, parts, j = 0, [], i + 1
                while j < len(toks):
                    u = toks[j]
                    if u.type == tokenize.FSTRING_END and depth == 0: break
                    if u.type == tokenize.FSTRING_MIDDLE and depth == 0: parts.append(u.string.replace('{{', '{').replace('}}', '}'))
                    elif u.type == tokenize.OP and u.string == '{':
                        if depth == 0: parts.append('{n}')
                        depth += 1
                    elif u.type == tokenize.OP and u.string == '}': depth -= 1
                    j += 1
                out.append(''.join(parts)); i = j
            i += 1
    res, seen = [], set()
    for v in out:
        for piece in v.split('|'):
            if not HANGUL.search(piece) or '\n' in piece or len(piece) > 40 or (piece.rstrip().endswith('.') and len(piece) > 12): continue   # 설명문(docstring) 제외
            k = norm(piece).strip()
            if k and k not in seen: seen.add(k); res.append(k)
    return res

def install_scene_hook(tb, lang):
    """장면 안 글자(부품 이름 등)는 그리는 순간(PIL 글꼴)에서 번역. 표에 없는 한글은 missing 파일에 적고 원문대로."""
    S = tb['strings']; T = {norm(k): norm(v) for k, v in tb.get('scene', {}).items()}
    T.update({norm(k): norm(v) for k, v in S.items()})
    miss_path = os.path.join(HERE, 'i18n', f'missing_{lang}.txt'); cache = {}
    def tr(text):
        if not isinstance(text, str) or not HANGUL.search(text): return text
        if text in cache: return cache[text]
        r = S.get(text)
        if r is None:
            tpl = T.get(norm(text))
            if tpl is not None:
                nums = NUM.findall(text)
                if tpl.count('{n}') != len(nums):   # 번역에서 화살표를 뺀 경우: 숫자만 채움
                    nums = [x for x in nums if x not in '→←↑↓']
                it = iter(nums)
                r = re.sub(r'\{n\}', lambda m: next(it, ''), tpl)
        if r is None:
            r = text
            try: open(miss_path, 'a', encoding='utf-8').write(text + '\n')
            except Exception: pass
        cache[text] = r; return r
    FT = ImageFont.FreeTypeFont
    for name in ('getmask2', 'getbbox', 'getlength', 'getmask'):
        orig = getattr(FT, name, None)
        if orig is None or getattr(orig, '_i18n', False): continue
        def wrap(o):
            def f(self, text, *a, **k): return o(self, tr(text), *a, **k)
            f._i18n = True; return f
        setattr(FT, name, wrap(orig))
    return tr

def table(lang):
    p = os.path.join(HERE, 'i18n', lang + '.json')
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else None

def collect(mod):
    """번역할 한글 글을 (글, 종류) 목록으로."""
    out = []
    for s in getattr(mod, 'SEGMENTS', []):
        if s.get('label'): out.append((s['label'], 'speed'))
        if s.get('sub'): out.append((s['sub'], 'sub'))
        for cp in s.get('caps', []):
            out += [(cp[1], 'cap'), (cp[2], 'cap')]
        for tg in s.get('tags', []):
            out.append((tg[2].split('|')[0], 'tag'))
    seen, res = set(), []
    for t, k in out:
        if t and HANGUL.search(t) and t not in seen: seen.add(t); res.append((t, k))
    return res

def width(text, kind):
    f = ImageFont.truetype(TTF, SIZES[kind])
    return ImageDraw.Draw(Image.new('L', (1, 1))).textlength(text, font=f)

def too_wide(text, kind):
    return width(text, kind) > MAX_W[kind]

def apply(mod, core, lang):
    tb = table(lang)
    if not tb: raise SystemExit(f'번역표 없음: i18n/{lang}.json')
    S = tb['strings']
    def tr(t):
        if not t or not HANGUL.search(t): return t
        if t not in S: raise SystemExit(f'번역 빠짐({lang}): {t}')
        return S[t]
    keep_en = tb.get('keep_english_line', False)
    for s in mod.SEGMENTS:
        if s.get('label'): s['label_tr'] = tr(s['label'])
        if s.get('sub'): s['sub'] = tr(s['sub'])
        s['caps'] = [(b, tr(a1), tr(a2), (en if keep_en else '')) for (b, a1, a2, en) in s.get('caps', [])]
        tags = []
        for (b0, b1, tg, col) in s.get('tags', []):
            ko, en = (tg.split('|') + [None])[:2]
            t2 = tr(ko)
            tags.append((b0, b1, t2 + ('|' + en if (en and keep_en) else ''), col))
        s['tags'] = tags
    sp = tb['speed']
    orig = core.Episode.speed_label
    def speed_label(self, s):
        if s.get('label_tr'): return s['label_tr']
        k = orig(self, s)
        if k == '실제 속도': return sp['real']
        m = re.match(r'1/([\d,]+) 속도', k)
        if m: return sp['slow'].format(n=m.group(1))
        m = re.match(r'(\d+)배 빠르게', k)
        if m: return sp['fast'].format(n=m.group(1))
        return tr(k)
    core.Episode.speed_label = speed_label
    tr = install_scene_hook(tb, lang)
    # 글자 판 크기를 원문 글자 수(len(s))로 잡는 장면 함수는, 번역을 먼저 넘겨 긴 번역이 잘리지 않게
    import inspect
    for name, fn in list(vars(mod).items()):
        if not inspect.isfunction(fn) or fn.__module__ != mod.__name__: continue
        try: src = inspect.getsource(fn)
        except Exception: continue
        if fn.__code__.co_varnames[:1] == ('s',) and 'len(s)' in src:
            def wrap(f):
                def g(s, *a, **k): return f(tr(s), *a, **k)
                return g
            setattr(mod, name, wrap(fn))
