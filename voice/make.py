"""Narration: Gemini TTS (voice from job, default Charon) with Edge Andrew backup; Whisper word timings.
usage: make.py <job_dir> <out_dir>. job_dir/lines.json = [{"id","text","voice"?, "style"?}]. Never prints script text or key values."""
import json, os, sys, base64, wave, subprocess, urllib.request, urllib.error, difflib, re
from pathlib import Path
JOB, OUT = Path(sys.argv[1]), Path(sys.argv[2]); OUT.mkdir(parents=True, exist_ok=True)
LINES = json.load(open(JOB / 'lines.json'))
SEC = {k: os.environ.get(k, '') for k in ('GEMINI_API_KEY', 'GOOGLE_AI_API_KEY', 'GROQ_API_KEY')}
gkeys = []
for k, v in SEC.items():
    if v and re.search(r'GEMINI|GOOGLE', k, re.I) and v.strip() not in gkeys and len(v.strip()) > 20: gkeys.append(v.strip())
print('gemini key count', len(gkeys))
MODELS = ['gemini-2.5-pro-preview-tts', 'gemini-2.5-flash-preview-tts', 'gemini-3-pro-preview-tts', 'gemini-3-flash-preview-tts']
dead = set(); report = {}
def gemini(text, voice):
    last = ''
    for model in MODELS:
        for ki, key in enumerate(gkeys):
            if (model, ki) in dead: continue
            body = {"contents": [{"parts": [{"text": text}]}],
                    "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}}}}
            req = urllib.request.Request(f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent',
                                         data=json.dumps(body).encode(), headers={'Content-Type': 'application/json', 'x-goog-api-key': key})
            try:
                j = json.loads(urllib.request.urlopen(req, timeout=300).read())
                return base64.b64decode(j['candidates'][0]['content']['parts'][0]['inlineData']['data']), f'{model} key{ki+1}'
            except urllib.error.HTTPError as e:
                last = f'{model} key{ki+1} HTTP {e.code}'; print('  ', last, flush=True)
                if e.code in (400, 403, 404, 429): dead.add((model, ki))
            except Exception as e:
                last = f'{model} key{ki+1} {type(e).__name__}'; print('  ', last, flush=True)
    raise RuntimeError(last or 'no key')
def pcm_to_wav(pcm, path):
    with wave.open(str(path), 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(pcm)
def words(s): return re.findall(r"[a-z0-9']+", s.lower())
from faster_whisper import WhisperModel
wm = WhisperModel('small.en', device='cpu', compute_type='int8')
def transcribe(path):
    try:
        import numpy as np
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(path), '-f', 'f32le', '-ac', '1', '-ar', '16000', '-'], capture_output=True, check=True).stdout
        segs, _ = wm.transcribe(np.frombuffer(raw, np.float32), word_timestamps=True, beam_size=5, language='en')
        return [[w.word.strip(), round(w.start, 3), round(w.end, 3)] for s in segs for w in s.words]
    except Exception as e:
        print('  transcribe failed', type(e).__name__, flush=True); return []
def score(text, W):
    return round(difflib.SequenceMatcher(None, words(text), words(' '.join(w[0] for w in W))).ratio(), 4)
for c in LINES:
    cid = c['id']; voice = c.get('voice', 'Charon')
    prompt = (c.get('style', '') + '\n' + c['text']).strip() if c.get('style') else c['text']
    best = None
    for attempt in range(3):
        try:
            pcm, used = gemini(prompt, voice)
            p = OUT / f'g_{cid}.wav'; pcm_to_wav(pcm, p)
            W = transcribe(p); sc = score(c['text'], W)
            print(cid, 'gemini', used, 'score', sc, flush=True)
            report[f'g_{cid}'] = {'used': used, 'score': sc}; json.dump(W, open(OUT / f'g_{cid}.words.json', 'w'))
            if sc >= 0.93 or not W: break
        except Exception as e:
            report[f'g_{cid}'] = {'fail': str(e)[:120]}; print(cid, 'gemini fail', str(e)[:80], flush=True); break
    try:
        p = OUT / f'e_{cid}.mp3'
        subprocess.run(['edge-tts', '--voice', 'en-US-AndrewMultilingualNeural', '--rate=-4%', '--text', c['text'], '--write-media', str(p)], check=True, capture_output=True)
        W = transcribe(p); sc = score(c['text'], W)
        report[f'e_{cid}'] = {'used': 'edge andrew', 'score': sc}; json.dump(W, open(OUT / f'e_{cid}.words.json', 'w'))
        print(cid, 'edge score', sc, flush=True)
    except Exception as e:
        report[f'e_{cid}'] = {'fail': str(e)[:120]}
json.dump(report, open(OUT / 'report.json', 'w'), indent=1)
print('done', len(LINES))
