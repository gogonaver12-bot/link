"""영어판에 한국어 글자가 그려지는지 검사. 화면에 그리는 모든 글자(ttext)를 가로채 기록.
사용: python3 scan_lang.py epNN_이름 [en]  (모든 프레임의 1/6을 그려 봄) — 한글이 나오면 그 시각과 문장을 출력."""
import sys, os, re, importlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'episodes'))
import whatif_core as wc, render_whatif as rw
HAN = re.compile('[\u3131-\u318e\uac00-\ud7a3]')
found = []
orig = rw.ttext
def spy(lay, s, *a, **k):
    if HAN.search(str(s)): found.append(str(s))
    return orig(lay, s, *a, **k)
wc.ttext = spy; rw.ttext = spy
mod = sys.argv[1]; lang = sys.argv[2] if len(sys.argv) > 2 else 'en'
wc.LANG = lang; wc.EP = importlib.import_module(mod); wc.build_audio(None)
bad = {}
for fi in range(0, int(wc.DUR * wc.FPS), 6):
    found.clear(); wc.frame(fi)
    for s in found: bad.setdefault(s, round(fi / wc.FPS, 1))
txt = ''
for f in ('upload_en.txt',):
    p = os.path.join(HERE, 'out', 'whatif' + mod[2:4], f)
    if os.path.exists(p):
        body = open(p, encoding='utf-8').read().split('\n태그:')[0]
        tags = [l for l in open(p, encoding='utf-8').read().split('\n') if l.startswith(('태그:', '고정 댓글:'))]
        for line in body.split('\n') + [t.split(':', 1)[1] for t in tags]:
            if HAN.search(line): bad.setdefault('[upload] ' + line.strip()[:80], -1)
print(mod, 'OK' if not bad else 'HANGUL', bad)
