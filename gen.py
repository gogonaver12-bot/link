"""무료 AI 영상 시험(민님 허락 12-24 '시험 돌리기'): 허깅페이스 무료 GPU 공개 Space를 gradio_client로 호출 → out/<tool>_<n>.mp4 + notes.json"""
import json, os, time, shutil
from gradio_client import Client
PROMPTS = [
  ("stomach", "glossy 3D medical illustration, a cute translucent pink stomach character with big eyes on a dark navy background, soft rim light, slow camera push-in, gentle squishy motion, clean, no text"),
  ("eye", "extreme close-up of a cartoon 3D eyeball character blinking, glossy, soft studio light, dark teal background, smooth motion, clean, no text"),
  ("bone", "3D animation inside a bone, tiny glowing cells rebuilding white bone tissue, cinematic depth of field, warm and cool light, smooth slow camera move, clean, no text"),
]
SPACES = [("ltx", "Lightricks/LTX-2-3"), ("wan", "zerogpu-aoti/wan2-2-fp8da-aoti")]
os.makedirs('out', exist_ok=True); notes = []
def fill(params, prompt, tag):
    kw = {}
    for p in params:
        name = p.get('parameter_name') or ''; n = name.lower(); d = p.get('parameter_default')
        if 'neg' in n: kw[name] = "text, letters, watermark, blurry, distorted, low quality"
        elif 'prompt' in n: kw[name] = prompt
        elif n == 'height' and tag == 'ltx': kw[name] = 1536
        elif n == 'width' and tag == 'ltx': kw[name] = 1024
        elif 'duration' in n or 'seconds' in n: kw[name] = 4
        elif p.get('parameter_has_default'): kw[name] = d
    return kw
def find_path(res):
    if isinstance(res, str): return res
    if isinstance(res, dict): return res.get('video') or res.get('path') or res.get('value')
    if isinstance(res, (list, tuple)):
        for x in res:
            p = find_path(x)
            if p and isinstance(p, str) and os.path.exists(p): return p
    return None
for tag, space in SPACES:
    try:
        c = Client(space, verbose=False, **({'token': os.environ['HF_TOKEN']} if os.environ.get('HF_TOKEN') else {}))
        eps = c.view_api(return_format='dict', print_info=False).get('named_endpoints', {})
        print(space, 'endpoints:', list(eps))
        name = next((e for e in eps if 'generate' in e), None) or next((e for e in eps if 'video' in e), None) or list(eps)[0]
        params = eps[name]['parameters']; print(name, json.dumps([(p.get('parameter_name'), p.get('parameter_default')) for p in params], ensure_ascii=False)[:1500])
    except Exception as ex:
        notes.append({'tool': tag, 'space': space, 'error': repr(ex)[:400]}); print('connect fail', space, ex); continue
    for ptag, prompt in PROMPTS:
        t0 = time.time()
        try:
            res = c.predict(**fill(params, prompt, tag), api_name=name)
            path = find_path(res); dst = f'out/{tag}_{ptag}.mp4'; shutil.copy(path, dst)
            notes.append({'tool': tag, 'space': space, 'prompt': prompt, 'file': dst, 'gen_s': round(time.time() - t0, 1)}); print('ok', dst)
        except Exception as ex:
            notes.append({'tool': tag, 'space': space, 'prompt': prompt, 'error': repr(ex)[:600], 'gen_s': round(time.time() - t0, 1)}); print('fail', tag, ptag, repr(ex)[:300])
json.dump(notes, open('out/notes.json', 'w'), ensure_ascii=False, indent=1)
