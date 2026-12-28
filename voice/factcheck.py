"""Fact check job_dir/factcheck.md (a prompt) with Groq then Gemini as a second reader. Writes out_dir/factcheck_<ai>.md. Prints only status."""
import json, os, sys, re, urllib.request, urllib.error
from pathlib import Path
JOB, OUT = Path(sys.argv[1]), Path(sys.argv[2]); OUT.mkdir(parents=True, exist_ok=True)
pf = JOB / 'factcheck.md'
if not pf.exists(): print('no factcheck prompt'); sys.exit(0)
prompt = pf.read_text()
SEC = {k: os.environ.get(k, '') for k in ('GEMINI_API_KEY', 'GOOGLE_AI_API_KEY', 'GROQ_API_KEY')}
def keys(pat): return [v.strip() for k, v in SEC.items() if v and re.search(pat, k, re.I) and len(v.strip()) > 20]
def post(url, body, headers):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={'Content-Type': 'application/json', **headers})
    return json.loads(urllib.request.urlopen(req, timeout=240).read())
for key in keys(r'GROQ'):
    for model in ['openai/gpt-oss-120b', 'llama-3.3-70b-versatile']:
        try:
            j = post('https://api.groq.com/openai/v1/chat/completions', {'model': model, 'messages': [{'role': 'user', 'content': prompt}], 'temperature': 0.2},
                     {'Authorization': f'Bearer {key}'})
            (OUT / 'factcheck_groq.md').write_text(f'model: {model}\n\n' + j['choices'][0]['message']['content']); print('groq ok', model); break
        except Exception as e: print('groq fail', model, type(e).__name__, getattr(e, 'code', ''))
    if (OUT / 'factcheck_groq.md').exists(): break
for key in keys(r'GEMINI|GOOGLE'):
    for model in ['gemini-3-flash-preview', 'gemini-2.5-flash', 'gemini-2.5-pro']:
        try:
            j = post(f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent', {'contents': [{'parts': [{'text': prompt}]}]}, {'x-goog-api-key': key})
            (OUT / 'factcheck_gemini.md').write_text(f'model: {model}\n\n' + j['candidates'][0]['content']['parts'][0]['text']); print('gemini ok', model); break
        except Exception as e: print('gemini fail', model, type(e).__name__, getattr(e, 'code', ''))
    if (OUT / 'factcheck_gemini.md').exists(): break
