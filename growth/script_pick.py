"""대본 A·B·C 뽑고 고르기 (2026-12-23 흡수: 프리 쇼츠 연구소 'A·B·C안 중 고르기', Mark Ai Guy '아이디어 10개 → 호기심 점수로 1개',
Isaac '훅에 걸린 것(stakes) + 끝에 분명한 답(payoff)', '잘 된 쇼츠의 박자 구조를 그대로, 내용은 새로').
AI 역할 나눔(ai-relay/roles.json): 대본 쓰기 = role:script(제미나이 주), 심사 = role:judge(딥시크 주) → 쓰는 AI와 고르는 AI가 달라 의견이 안 겹침.

사용:
  python3 script_pick.py prompt <channel> "<주제>" [beats.json] > ai-relay/prompts/fw-<tag>.md      # role:script 로 돌림
  python3 script_pick.py judge  <script_out.md> > ai-relay/prompts/fw-<tag>-judge.md                 # role:judge 로 돌림
  python3 script_pick.py pick   <script_out.md> [judge_out.md] [--out best.json]                      # 점수 합쳐 1개
channel: bodyscience(한국어) | beatscience(영어 만약에) | whatif_ko | blocksull(로블록스 썰) | beatmachine
"""
import json, re, sys

CH = {
    'bodyscience': dict(lang='ko', secs='25~35', voice='너(2인칭)로 말하기', form='몸 상식 과학: 이상한데 설명 들으면 똑똑해지는 몸 현상'),
    'beatscience': dict(lang='en', secs='28~38', voice='second person "you"', form='WHAT IF science simulation with real numbers'),
    'whatif_ko': dict(lang='ko', secs='28~38', voice='너(2인칭)로 말하기', form='만약에 과학 시뮬레이션, 실제 숫자'),
    'blocksull': dict(lang='ko', secs='30~45', voice='1인칭 썰 또는 2인칭 롤플레이', form='로블록스 서버에서 벌어진 웃기고 황당한 썰, 대사 포함'),
    'beatmachine': dict(lang='ko', secs='25~40', voice='너(2인칭)로 말하기', form='기계·몸 원리를 느리게 뜯어보기'),
}

HOOKS = [
    "숫자 충격 + 걸린 것: 결과 숫자를 먼저, 그게 너한테 무슨 뜻인지(잃는 것/얻는 것) 한 줄",
    "롤플레이: '너는 ○○이고, 문제가 생겼다' → 해결이 한 단계씩 → 마지막에 진짜 이름·정체 공개",
    "만약에 + 보상 + 대가 반전: '○○하면 ○○를 준다면?' → 금방 좋은 일 → 숨은 대가 → 한 방 마무리",
    "이상한데 알고 보면 똑똑: 바보 같아 보이는 현상 → 이유 → '그래서 너도 이렇다'",
]

def prompt(channel, topic, beats=None):
    c = CH[channel]
    lang = 'Korean' if c['lang'] == 'ko' else 'English'
    b = ''
    if beats:
        b = ("\nBEAT STRUCTURE to copy (timing/role of each beat only — do NOT copy any words, characters or facts):\n"
             + json.dumps(beats, ensure_ascii=False) + "\n")
    return f"""You write YouTube Shorts scripts in {lang}. Channel format: {c['form']}. Length {c['secs']} seconds spoken. Narration style: {c['voice']}.
Topic area: {topic}
{b}
Step 1. Write 10 different concrete episode ideas inside this topic area. For each give a curiosity score 1-10 (would a stranger stop scrolling?) and a one-line reason. Avoid gloomy "you're doomed" angles; prefer "sounds dumb until it's explained" or surprising real numbers.
Step 2. Take the best idea and write THREE scripts A, B, C, each with a DIFFERENT hook formula from this list:
{chr(10).join('- ' + h for h in HOOKS)}
Rules for every script:
- Line 1 (hook, max {'22 Korean characters' if c['lang']=='ko' else '12 words'}) must contain stakes for the viewer and a number or a question.
- 8-14 lines, each line 1.2-2.6 seconds when spoken; each line has "say" (narration) and "cap" (on-screen caption, 2-4 words / 짧은 덩어리).
- The last 1-2 content lines give a clear answer/payoff (not a joke, not a question).
- Real, checkable facts only; put every number with its source in "facts".
- No medical advice, no cure claims, no other creator's words.
Reply with JSON only:
{{"ideas":[{{"idea":"...","score":7,"why":"..."}}],"pick":0,
 "variants":{{"A":{{"hook_formula":"...","title":"...","lines":[{{"say":"...","cap":"..."}}],"facts":[{{"claim":"...","source":"..."}}]}},"B":{{...}},"C":{{...}}}}}}"""

def _json_blocks(text):
    out = []
    for m in re.finditer(r'\{', text):
        depth = 0
        for j in range(m.start(), len(text)):
            ch = text[j]
            if ch == '{': depth += 1
            elif ch == '}':
                depth -= 1
                if depth == 0:
                    try:
                        out.append(json.loads(text[m.start():j + 1]))
                    except Exception:
                        pass
                    break
    return out

def load_variants(path):
    t = open(path, encoding='utf8').read()
    for b in _json_blocks(t):
        if isinstance(b, dict) and 'variants' in b:
            return b
    raise SystemExit('variants JSON not found in ' + path)

def judge(path):
    v = load_variants(path)['variants']
    return ("You are a strict YouTube Shorts editor. Score each script 1-10 on: hook_stakes (first line makes viewer feel something is at stake), "
            "curiosity (would you keep watching after 2 s), pace (no slow line), payoff (clear answer at the end), accuracy_risk (10 = no doubtful claim). "
            "Reply JSON only: {\"scores\":{\"A\":{\"hook_stakes\":0,\"curiosity\":0,\"pace\":0,\"payoff\":0,\"accuracy_risk\":0,\"note\":\"...\"},...},\"best\":\"A\"}\n\n"
            + json.dumps(v, ensure_ascii=False, indent=1))

def heuristic(var, lang):
    L = var.get('lines', [])
    if not L:
        return 0.0, ['no lines']
    notes, s = [], 0.0
    h = L[0].get('say', '')
    lim = 22 if lang == 'ko' else 12
    size = len(h.replace(' ', '')) if lang == 'ko' else len(h.split())
    if size <= lim: s += 2
    else: notes.append(f'hook too long ({size}>{lim})')
    if re.search(r'\d', h) or '?' in h: s += 2
    else: notes.append('hook has no number/question')
    you = r'(너|네|니가|당신)' if lang == 'ko' else r'\byou(r)?\b'
    if sum(1 for x in L if re.search(you, x.get('say', ''), re.I)) >= 2: s += 1
    else: notes.append('not second person')
    last = ' '.join(x.get('say', '') for x in L[-2:])
    if last.strip() and not last.strip().endswith('?'): s += 2
    else: notes.append('ending is a question, no payoff')
    if 8 <= len(L) <= 14: s += 1
    else: notes.append(f'{len(L)} lines (want 8-14)')
    caps = [x.get('cap', '') for x in L]
    if all(0 < len(c.split()) <= 5 for c in caps): s += 1
    else: notes.append('caption chunk too long/empty')
    if var.get('facts'): s += 1
    else: notes.append('no facts listed')
    return s, notes   # 최대 10

def pick(script_out, judge_out=None, channel_lang=None):
    data = load_variants(script_out)
    V = data['variants']
    says = ' '.join(x.get('say', '') for v in V.values() for x in v.get('lines', []))
    lang = channel_lang or ('ko' if len(re.findall(r'[가-힣]', says)) > 0.2 * max(1, len(re.findall(r'[A-Za-z가-힣]', says))) else 'en')
    J = {}
    if judge_out:
        for b in _json_blocks(open(judge_out, encoding='utf8').read()):
            if isinstance(b, dict) and 'scores' in b:
                J = b['scores']; break
    table = {}
    for k, var in V.items():
        hs, notes = heuristic(var, lang)
        js = J.get(k, {})
        ai = sum(float(js.get(x, 0)) for x in ('hook_stakes', 'curiosity', 'pace', 'payoff', 'accuracy_risk')) / 5 if js else None
        total = hs if ai is None else 0.4 * hs + 0.6 * ai
        table[k] = {'heuristic': hs, 'ai': ai, 'total': round(total, 2), 'notes': notes + ([js['note']] if js.get('note') else [])}
    best = max(table, key=lambda k: table[k]['total'])
    return {'best': best, 'table': table, 'script': V[best], 'idea': data.get('ideas', [{}])[data.get('pick', 0)] if data.get('ideas') else None}

if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == 'prompt':
        beats = json.load(open(a[3])) if len(a) > 3 else None
        print(prompt(a[1], a[2], beats))
    elif a[0] == 'judge':
        print(judge(a[1]))
    elif a[0] == 'pick':
        out = a[a.index('--out') + 1] if '--out' in a else None
        args = [x for x in a[1:] if x != '--out' and x != out]
        r = pick(args[0], args[1] if len(args) > 1 else None)
        if out:
            json.dump(r, open(out, 'w'), ensure_ascii=False, indent=1)
        print(json.dumps({'best': r['best'], 'table': r['table']}, ensure_ascii=False, indent=1))
