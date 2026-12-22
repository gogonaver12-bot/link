"""도트 원리 글자·제목·설명을 다른 언어로 번역해 i18n/<lang>.json 으로 저장.
역할 분리(겹치지 않게): 번역=제미나이, 검수(뜻 틀림·어색함 지적)=Groq. 한도·오류면 번역은 Groq→NVIDIA, 검수는 NVIDIA가 이어받음.
키는 Actions 환경변수에서만 읽고 출력·저장 안 함. 사용: python3 i18n_translate.py ja es pt"""
import os, sys, json, re, time, importlib, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path[:0] = [ROOT, os.path.join(ROOT, 'episodes_code'), HERE]
import i18n

LANGS = {'ja': ('Japanese', '自然な日本語。漢字かな混じり。'), 'es': ('Spanish (Latin American)', 'neutral Latin American Spanish'),
         'pt': ('Portuguese (Brazilian)', 'Brazilian Portuguese')}
LIMIT = {'ja': {'cap': 14, 'sub': 26, 'tag': 9, 'speed': 12}, 'es': {'cap': 26, 'sub': 46, 'tag': 15, 'speed': 22},
         'pt': {'cap': 26, 'sub': 46, 'tag': 15, 'speed': 22}}
def scene_limit(lang, t): return max(2, len(t)) if lang == 'ja' else max(4, int(len(t) * 1.7))
P = {
  'gemini': ('https://generativelanguage.googleapis.com/v1beta/openai', ['GEMINI_API_KEY', 'GOOGLE_AI_API_KEY'], ['gemini-3.7-flash', 'gemini-3.8-flash', 'gemini-flash-latest', 'gemini-pro-latest']),
  'groq': ('https://api.groq.com/openai/v1', ['GROQ_API_KEY'], ['openai/gpt-oss-120b']),
  'nvidia': ('https://integrate.api.nvidia.com/v1', ['NVIDIA_API_KEY'], ['nvidia/nemotron-3.5-super-vl-120b-a12b']),
}

DEAD = {}   # 한 번 한도(429)·없는 모델이면 이번 실행 동안 건너뜀
def chat(order, prompt):
    for name in order:
        base, envs, models = P[name]
        for env in envs:
            key = os.environ.get(env, '').strip()
            if not key: continue
            for model in models:
                if DEAD.get((name, model, env), 0) >= 2: continue
                for attempt in range(2):
                    try:
                        req = urllib.request.Request(base + '/chat/completions', json.dumps({'model': model, 'messages': [{'role': 'user', 'content': prompt}], 'temperature': 0.2}).encode(),
                                                     {'Content-Type': 'application/json', 'Authorization': 'Bearer ' + key, 'User-Agent': 'dp-i18n/1.0'})
                        j = json.load(urllib.request.urlopen(req, timeout=300))
                        txt = j['choices'][0]['message']['content']
                        m = re.search(r'\{.*\}', txt, re.S)
                        if m: return json.loads(m.group(0)), f'{name}/{model}'
                    except urllib.error.HTTPError as e:
                        print(f'{name}/{model}: HTTP {e.code}', flush=True)
                        DEAD[(name, model, env)] = DEAD.get((name, model, env), 0) + (2 if e.code in (400, 401, 403, 404, 410) else 1)
                        if e.code == 429 and attempt == 0 and name == 'groq': time.sleep(45); continue   # Groq는 분당 한도라 잠깐 쉬면 풀림
                    except Exception as e:
                        print(f'{name}/{model}: {type(e).__name__}')
                    break
    print('모든 AI 실패 — 이 묶음은 건너뜀(다음 실행에서 채움)', flush=True)
    return {}, 'none'

def translate_batch(lang, items, hints):
    ln, style = LANGS[lang]; lim = LIMIT[lang]
    lines = [{'ko': t, 'kind': k, 'max_chars': (scene_limit(lang, t) if k == 'scene' else lim[k]), 'english_hint': hints.get(t, '')} for t, k in items]
    prompt = (f"Translate these on-screen captions of an 8-bit pixel-art science short (how machines work) from Korean into {ln} ({style}).\n"
              "Rules: keep each translation within max_chars characters; short punchy caption style; keep numbers and units exact; "
              "kind=cap is one line of a two-line caption, kind=tag is a part-name label, kind=sub is a small subtitle, kind=speed is a speed label, kind=scene is a tiny label drawn inside the picture (part names, units; abbreviate if needed). {n} is a number placeholder: keep exactly the same number of {n} in the same order. "
              "No quotes, no emojis.\nReturn JSON only: {\"t\": {\"<korean>\": \"<translation>\", ...}}\n" + json.dumps(lines, ensure_ascii=False))
    out, who = chat(['gemini', 'groq', 'nvidia'], prompt)
    return out.get('t', out), who

def review_batch(lang, pairs):
    ln = LANGS[lang][0]
    prompt = (f"You are a strict reviewer of {ln} translations of Korean science captions. Flag only real problems: wrong meaning, wrong number, unnatural or confusing wording. "
              "For each problem give a corrected translation of similar length. Do not rewrite fine lines.\n"
              "Return JSON only: {\"fix\": {\"<korean>\": \"<corrected translation>\"}}  (empty object if all fine)\n" + json.dumps(pairs, ensure_ascii=False))
    out, who = chat(['groq', 'nvidia'], prompt)
    return out.get('fix', {}), who

def episode_texts():
    res = {}
    for d in sorted(os.listdir(os.path.join(HERE, 'episodes'))):
        sp = json.load(open(os.path.join(HERE, 'episodes', d, 'spec.json'), encoding='utf-8'))
        if sp.get('episode_module'): res[d] = sp
    return res

def main(langs):
    eps = episode_texts(); items = {}; hints = {}
    for d, sp in eps.items():
        mod = importlib.import_module(sp['episode_module'])
        for t, k in i18n.collect(mod): items.setdefault(t, k)
        for s in mod.SEGMENTS:
            for cp in s.get('caps', []):
                hints.setdefault(cp[1], cp[3]); hints.setdefault(cp[2], cp[3])
            for tg in s.get('tags', []):
                if '|' in tg[2]: hints.setdefault(tg[2].split('|')[0], tg[2].split('|')[1])
    log = {}
    for lang in langs:
        path = os.path.join(HERE, 'i18n', lang + '.json'); os.makedirs(os.path.dirname(path), exist_ok=True)
        tb = json.load(open(path, encoding='utf-8')) if os.path.exists(path) else {}
        S = tb.get('strings', {})
        todo = [(t, k) for t, k in items.items() if t not in S]
        used = set()
        for i in range(0, len(todo), 25):
            got, who = translate_batch(lang, todo[i:i + 25], hints); used.add(who)
            S.update({k: v for k, v in got.items() if k in items and isinstance(v, str) and v.strip()})
            print(lang, 'batch', i // 25 + 1, who, len(S), flush=True)
            json.dump(dict(tb, strings=S), open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)   # 중간 저장
        # 화면 폭 넘는 줄은 더 짧게 다시
        for rnd in range(2):
            wide = [(t, items[t]) for t in items if t in S and i18n.too_wide(S[t], items[t])]
            if not wide: break
            got, who = translate_batch(lang, [(t, k) for t, k in wide], {t: 'SHORTER than: ' + S[t] for t, _ in wide}); used.add(who)
            S.update({k: v for k, v in got.items() if k in S and isinstance(v, str) and v.strip()})
        # 검수(다른 AI)
        pairs = [{'ko': t, 'tr': S[t]} for t in items if t in S]; fixes = 0
        for i in range(0, len(pairs), 60):
            fx, who = review_batch(lang, pairs[i:i + 60]); used.add('review:' + who)
            for k, v in fx.items():
                if k in S and isinstance(v, str) and v.strip() and not i18n.too_wide(v, items[k]): S[k] = v; fixes += 1
        # 장면 안 글자(부품 이름 등): 틀({n}=숫자) 단위로
        SC = tb.get('scene', {})
        normS = {i18n.norm(k) for k in S}
        stodo = [(t, 'scene') for t in i18n.scene_templates() if t not in SC and t not in normS]
        for i in range(0, len(stodo), 30):
            got, who = translate_batch(lang, stodo[i:i + 30], {}); used.add('scene:' + who)
            for k, v in got.items():
                if isinstance(v, str) and v.strip() and k.count('{n}') == v.count('{n}'): SC[k] = v
            json.dump(dict(tb, strings=S, scene=SC), open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        smiss = [t for t, _ in stodo if t not in SC]
        missing = [t for t in items if t not in S]
        wide = [t for t in items if t in S and i18n.too_wide(S[t], items[t])]
        # 제목·설명·썸네일
        E = tb.get('episodes', {})
        for d, sp in eps.items():
            if d in E: continue
            src = {'title': sp['title'], 'thumb1': sp['thumb']['line1'], 'thumb2': sp['thumb']['line2'],
                   'description': [l for l in sp['description'] if l and re.search('[가-힣]', l) and '코드로' not in l and '단순화' not in l],
                   'facts': [f['claim'] for f in sp.get('facts', [])]}
            prompt = (f"Translate this YouTube Shorts metadata from Korean into {LANGS[lang][0]}. Title under 70 characters, catchy but accurate; "
                      "thumb1/thumb2 are two thumbnail lines, each under " + str(LIMIT[lang]['cap']) + " characters. Keep numbers exact. description and facts are lists: return lists of the same length, line by line. "
                      "Also add 'hashtags': 5 relevant hashtags in that language including #shorts.\nReturn JSON only with the same keys plus hashtags.\n" + json.dumps(src, ensure_ascii=False))
            got, who = chat(['gemini', 'groq', 'nvidia'], prompt); used.add(who)
            if got.get('title'): E[d] = got
        tb = {'lang': lang, 'keep_english_line': lang == 'ja', 'speed': tb.get('speed') or SPEED[lang], 'strings': S, 'scene': SC, 'episodes': E}
        json.dump(tb, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        log[lang] = {'strings': len(S), 'missing': len(missing), 'too_wide': wide[:10], 'review_fixes': fixes, 'scene': len(SC), 'scene_missing': smiss[:20], 'ai': sorted(used)}
        print(lang, json.dumps(log[lang], ensure_ascii=False))
    json.dump(log, open(os.path.join(HERE, 'i18n', 'last_run.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    if any(v['missing'] for v in log.values()): sys.exit(1)

SPEED = {'ja': {'real': '実際の速さ', 'slow': '1/{n} の速さ', 'fast': '{n}倍速'},
         'es': {'real': 'Velocidad real', 'slow': 'A 1/{n} de velocidad', 'fast': '{n}x más rápido'},
         'pt': {'real': 'Velocidade real', 'slow': 'A 1/{n} da velocidade', 'fast': '{n}x mais rápido'}}

if __name__ == '__main__':
    main(sys.argv[1:] or ['ja', 'es', 'pt'])
