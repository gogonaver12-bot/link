"""무료 AI 영상 시험(민님 허락 12-24 '시험 돌리기'): 허깅페이스 무료 GPU 공개 Space를 gradio_client로 호출 → out/<tool>_<n>.mp4 + notes.json"""
import json, os, time, shutil
from gradio_client import Client, handle_file
# 우리 장면 그림(코드 렌더)을 넣어 AI가 움직임만 부드럽게 만들게 함 → 그림 스타일은 그대로
PROMPTS = [
  ("stomach", "img/stomach.png", "the cute glossy stomach character happily bounces and wiggles, blinks and smiles, sparkles float around, gentle slow camera push-in, smooth 3D animation, clean, no text"),
  ("eye", "img/eye.png", "the cute eyeball character blinks twice and waves its little arms, floats up and down softly, twinkling stars, smooth 3D animation, clean, no text"),
  ("bone", "img/bone.png", "the cute bone character dances and cheers with raised arms, glowing light pulses behind it, gentle camera orbit, smooth 3D animation, clean, no text"),
]
SPACES = [("ltx", "Lightricks/LTX-2-3")]
os.makedirs('out', exist_ok=True); notes = []
def fill(params, prompt, tag, img=None):
    kw = {}
    for p in params:
        name = p.get('parameter_name') or ''; n = name.lower(); d = p.get('parameter_default')
        if n in ('input_image', 'image'): kw[name] = handle_file(img) if img else None
        elif 'neg' in n: kw[name] = "text, letters, watermark, blurry, distorted, low quality"
        elif 'prompt' in n: kw[name] = prompt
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
    for ptag, img, prompt in PROMPTS:
        t0 = time.time()
        try:
            res = c.predict(**fill(params, prompt, tag, img), api_name=name)
            path = find_path(res); dst = f'out/{tag}_{ptag}.mp4'; shutil.copy(path, dst)
            notes.append({'tool': tag, 'space': space, 'prompt': prompt, 'file': dst, 'gen_s': round(time.time() - t0, 1)}); print('ok', dst)
        except Exception as ex:
            notes.append({'tool': tag, 'space': space, 'prompt': prompt, 'error': repr(ex)[:600], 'gen_s': round(time.time() - t0, 1)}); print('fail', tag, ptag, repr(ex)[:300])
json.dump(notes, open('out/notes.json', 'w'), ensure_ascii=False, indent=1)
