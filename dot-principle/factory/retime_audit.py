"""느린 곡으로 바꿀 때 속도 표시·자막 숫자가 맞는지 점검. 사용: python3 retime_audit.py [ep...]"""
import sys, os, json, re, importlib
ROOT = '/mnt/project-files/new-formats'; sys.path[:0] = [ROOT, ROOT + '/episodes_code']
import dp3_core
P = json.load(open(ROOT + '/dot-principle/factory/retime_plan.json'))
NUM = re.compile(r'(1/\s?[\d,]+|[\d,.]+\s?배|[\d,.]+\s?ms|1박|박\s?=|BPM|bpm|[\d.]+초)')
def labels(mod, song):
    e = dp3_core.Episode3(mod, song); return e, [e.speed_label(s) for s in e.segs]
for ep, v in P.items():
    if sys.argv[1:] and ep not in sys.argv[1:]: continue
    d = ROOT + '/dot-principle/episodes/' + ep; spec = json.load(open(d + '/spec.json')); mod = spec['episode_module']
    old = ROOT + '/dot-principle/' + v['src'] + '/beat'
    new = ROOT + '/dot-principle/beats/s-' + ep.split('-', 1)[1] + '/beat' if v['new'] != int(v['old']) else old
    importlib.invalidate_caches()
    eo, lo = labels(mod, old); en, ln = labels(mod, new)
    m = en.m; print(f'=== {ep} {mod} bpm {v["old"]}->{v["new"]}  hardcoded BEAT={getattr(m, "BEAT", None)}')
    for s, a, b in zip(en.segs, lo, ln):
        texts = [s.get('label') or '', s.get('sub') or ''] + [' / '.join(c[1:3]) for c in s.get('caps', [])] + [t[2] for t in s.get('tags', [])]
        hits = [t for t in texts if NUM.search(t)]
        flag = '' if a == b else '  <-- 속도 표시 바뀜'
        if s.get('label') and a != b: flag += ' (명시 label 고정이라 틀림!)'
        print(f'  [{s["id"]}] {a} -> {b}{flag}')
        for h in hits: print('      글:', h)
    for f in spec.get('facts', []):
        c = str(f.get('calc', '')) + ' ' + f.get('claim', '')
        if re.search(r'BEAT|bpm|BPM|박|' + str(int(v['old'])), c): print('   사실:', f.get('claim'), '|', f.get('calc'))
