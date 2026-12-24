"""몸 상식 과학 자동 공장(PC 없이 GitHub Actions에서): 편마다 사실 관문 → 목소리 → 렌더 → 검수 → 설명문 → 통과한 편만 media/ 에 모음.
python3 auto_build.py [id,id,...|new]   (new = media 가지에 아직 없는 편)
- 사실 관문: scripts.json 편에 "fact_ok": true(출처 대조 + 다른 AI 교차 점검을 Claude가 확인)면 통과.
  없으면 GROQ_API_KEY → GEMINI_API_KEY 순서로 AI 사실 점검, 지적이 하나라도 있으면 불합격(대기열에 안 넣음).
- 검수: growth/check_growth.py 의 qa_all 과 pass_all 이 둘 다 true 여야 통과.
- 업로드는 안 함. 통과한 편은 media/<id>/(video.mp4, upload.txt, upload_settings.json) → 작업이 bodyscience-media 가지에 올림 → 링크 앱 대기열."""
import json, os, sys, subprocess, asyncio, urllib.request, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE)
S = json.load(open('scripts.json')); EPS = {e['id']: e for e in S['episodes']}
GROWTH = os.environ.get('GROWTH_DIR', os.path.join(HERE, 'growth'))
MEDIA_HAVE = set(filter(None, os.environ.get('MEDIA_HAVE', '').split()))
REPORT = []
OUT = os.environ.get('BS_OUT', 'out'); MEDIA = os.environ.get('BS_MEDIA', 'media')   # 이 컴퓨터 시험 땐 다른 폴더로

def ask_ai(prompt):
    """역할 facts: Groq 먼저, 안 되면 제미나이(한 AI만 답, 겹치지 않게)."""
    g = os.environ.get('GROQ_API_KEY')
    if g:
        for model in ('openai/gpt-oss-120b', 'llama-3.3-70b-versatile'):
            try:
                req = urllib.request.Request('https://api.groq.com/openai/v1/chat/completions', method='POST',
                    headers={'Authorization': 'Bearer ' + g, 'Content-Type': 'application/json'},
                    data=json.dumps({'model': model, 'messages': [{'role': 'user', 'content': prompt}], 'temperature': 0}).encode())
                return 'groq/' + model, json.load(urllib.request.urlopen(req, timeout=120))['choices'][0]['message']['content']
            except Exception as ex: print('groq', model, ex)
    k = os.environ.get('GEMINI_API_KEY') or os.environ.get('GOOGLE_AI_API_KEY')
    if k:
        for model in ('gemini-3-flash-preview', 'gemini-flash-latest'):
            try:
                req = urllib.request.Request(f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent', method='POST',
                    headers={'x-goog-api-key': k, 'Content-Type': 'application/json'},
                    data=json.dumps({'contents': [{'parts': [{'text': prompt}]}]}).encode())
                j = json.load(urllib.request.urlopen(req, timeout=120))
                return 'gemini/' + model, ''.join(p.get('text', '') for p in j['candidates'][0]['content']['parts'])
            except Exception as ex: print('gemini', model, ex)
    return None, None

def fact_gate(e):
    if e.get('fact_ok') is True: return True, 'Claude 확인(fact_ok)'
    p = ('You are a strict medical fact-checker. Flag ONLY lines that are factually wrong, exaggerated, or stated as settled when it is a hypothesis. '
         'Reply with JSON only: {"issues":[{"line":"...","problem":"..."}]} or {"issues":[]}.\n\n' + ' / '.join(l['say'] for l in e['lines']) +
         '\n\nSources the writer used:\n' + '\n'.join(f"- {f['claim']} ({f['src']})" for f in e.get('facts', [])))
    who, ans = ask_ai(p)
    if not ans: return False, 'AI 점검 못 함(키·한도) → 보류'
    try: issues = json.loads(ans[ans.find('{'):ans.rfind('}') + 1]).get('issues', [])
    except Exception: return False, f'{who} 답을 못 읽음 → 보류'
    return (not issues), f'{who}: 지적 {len(issues)}개' + ('' if not issues else ' → ' + '; '.join(i.get('problem', '')[:80] for i in issues[:3]))

def have_voice(e):
    d = os.path.join('voice', e['id']); n = len(e['lines'])
    return all(os.path.exists(os.path.join(d, k + '.mp3')) for k in [f'{i:02d}' for i in range(n)] + ['share', 'ask'])

async def tts(e):
    try: import edge_tts
    except ImportError: return   # 이 컴퓨터엔 edge-tts가 없음 → 이미 만든 목소리만 씀
    d = os.path.join('voice', e['id']); os.makedirs(d, exist_ok=True)
    items = [(f'{k:02d}', l['say']) for k, l in enumerate(e['lines'])] + [('share', e['share']), ('ask', e['ask'])]
    for k, t in items:
        p = os.path.join(d, k + '.mp3')
        if os.path.exists(p) and os.path.getsize(p) > 1000: continue
        for i in range(4):
            try: await edge_tts.Communicate(t, S['voice'], rate=S['rate']).save(p); break
            except Exception as ex: print('tts retry', p, ex); await asyncio.sleep(3 * (i + 1))

def build(eid):
    e = EPS[eid]; ok, why = fact_gate(e)
    if not ok: REPORT.append((eid, '사실 관문 불합격', why)); return
    asyncio.run(tts(e))
    if not have_voice(e): REPORT.append((eid, '목소리 없음', 'edge-tts를 못 써서 목소리 파일이 없음')); return
    out = os.path.join(OUT, eid, 'video.mp4'); os.makedirs(os.path.dirname(out), exist_ok=True)
    r = subprocess.run([sys.executable, 'bs_core.py', eid, out])
    if r.returncode or not os.path.exists(out): REPORT.append((eid, '렌더 실패', '')); return
    q = subprocess.run([sys.executable, os.path.join(GROWTH, 'check_growth.py'), out, '--channel', 'bodyscience'], capture_output=True, text=True).stdout
    try: qa = json.loads(q[q.find('{'):q.rfind('}') + 1])
    except Exception: qa = {}
    if not (qa.get('qa_all') and qa.get('pass_all')):   # 컷·소리·형식(qa_*) + 첫 소리·첫 움직임·정지·루프·음량·길이(pass_*) 모두
        REPORT.append((eid, '검수 불합격', ', '.join(k for k, v in qa.items() if k.startswith(('qa_', 'pass_')) and v is False))); return
    subprocess.run([sys.executable, 'make_meta.py'], capture_output=True)   # out/<id>/upload.txt·upload_settings.json
    m = os.path.join(MEDIA, eid); os.makedirs(m, exist_ok=True)
    shutil.copy(out, os.path.join(m, 'video.mp4'))
    for f in ('upload.txt', 'upload_settings.json'): shutil.copy(os.path.join('out', eid, f), m)
    REPORT.append((eid, '통과 → 대기열', why))

if __name__ == '__main__':
    arg = (sys.argv[1] if len(sys.argv) > 1 else 'new').strip()
    ids = [i for i in EPS if i not in MEDIA_HAVE] if arg in ('', 'new') else [i.strip() for i in arg.split(',') if i.strip() in EPS]
    print('대상:', ids)
    for i in ids: build(i)
    lines = ['| 편 | 결과 | 메모 |', '|---|---|---|'] + [f'| {a} | {b} | {c} |' for a, b, c in REPORT]
    print('\n'.join(lines)); open(os.environ.get('GITHUB_STEP_SUMMARY', '/dev/null'), 'a').write('\n'.join(lines) + '\n')
