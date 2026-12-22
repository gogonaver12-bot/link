"""다국어판 한 편: 원본 비트·그림·박자는 그대로, 화면 글자와 제목·설명만 번역표(i18n/<lang>.json)로.
사용: python3 make_lang.py <lang> <epNNN-id> <원본 beat.mp3>
결과: i18n_build/<lang>/<epNNN-id>/ 에 video.mp4, thumb.png, upload.txt, check.json"""
import os, sys, json, shutil, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
lang, ep, beat_mp3 = sys.argv[1], sys.argv[2], os.path.abspath(sys.argv[3])
tb = json.load(open(os.path.join(HERE, 'i18n', lang + '.json'), encoding='utf-8'))
sp = json.load(open(os.path.join(HERE, 'episodes', ep, 'spec.json'), encoding='utf-8'))
E = tb['episodes'][ep]
LABEL = {'ja': '出典', 'es': 'Fuentes', 'pt': 'Fontes'}
NOTE = {'ja': '分かりやすく単純化した図です。絵と音楽はすべてコードで作りました。',
        'es': 'Imágenes simplificadas con fines educativos. Imagen y música hechas con código.',
        'pt': 'Imagens simplificadas para fins educativos. Imagem e música feitas com código.'}
out = os.path.join(HERE, 'i18n_build', lang, ep); os.makedirs(out, exist_ok=True)
# 1) 원본 비트를 공유 비트 자리에 (make_package가 그대로 씀). 박자표는 spec의 정확한 bpm·마디
bdir = os.path.join(HERE, 'beats', ep); os.makedirs(bdir, exist_ok=True)
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', beat_mp3, '-ac', '2', '-ar', '44100', os.path.join(bdir, 'beat.wav')], check=True)
bpm = sp['song']['bpm']; bars = sp['song']['bars']
json.dump({'bpm': bpm, 'bars': bars, 'kick': [round(i * 60 / bpm, 4) for i in range(bars * 4)]}, open(os.path.join(bdir, 'beat.json'), 'w'))
# 2) 번역된 spec
sp2 = dict(sp); sp2['title'] = E['title']; sp2['thumb'] = dict(sp['thumb'], line1=E['thumb1'], line2=E['thumb2'])
desc = E.get('description') or []
sp2['description'] = list(desc) + ['', NOTE[lang]]
claims = E.get('facts') or []
sp2['facts'] = [dict(f, claim=(claims[i] if i < len(claims) else f['claim'])) for i, f in enumerate(sp['facts'])]
sp2['tags'] = [h.lstrip('#') for h in (E.get('hashtags') or ['shorts'])]
sp2['sources_label'] = LABEL[lang]
json.dump(sp2, open(os.path.join(out, 'spec.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
# 3) 만들기(그림 코드는 원본 그대로, DP_LANG으로 글자만 바뀜)
r = subprocess.run([sys.executable, os.path.join(HERE, 'make_package.py'), out], env={**os.environ, 'DP_LANG': lang}, capture_output=True, text=True)
print(r.stdout[-800:], r.stderr[-1500:])
shutil.rmtree(bdir, ignore_errors=True)
for f in ('song.wav', 'song.json'):
    if os.path.exists(os.path.join(out, f)): os.remove(os.path.join(out, f))
sys.exit(r.returncode)
