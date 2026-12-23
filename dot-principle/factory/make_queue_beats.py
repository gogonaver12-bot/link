"""순서표에서 곡이 없는 주제의 비트를 비트 담당 생성기(music_make.py)로 만든다. 28초 근처, -14 LUFS.
사용: python3 factory/make_queue_beats.py [id ...]  → beats/f-<id>/beat.wav·json·mp3, queue.json의 beat 칸 채움"""
import os, sys, json, subprocess, zlib
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); ROOT = os.path.dirname(HERE)
qp = os.path.join(HERE, 'factory', 'queue.json'); q = json.load(open(qp))
only = set(sys.argv[1:])
for it in q['queue']:
    if it.get('beat') or (only and it['id'] not in only): continue
    bpm, style = it['bpm'], it['style']; bars = max(8, round(28.0 / (4 * 60 / bpm)))
    name = 'f-' + it['id']; d = os.path.join(HERE, 'beats', name); os.makedirs(d, exist_ok=True); base = os.path.join(d, 'beat')
    seed = zlib.crc32(it['id'].encode()) % 1000 + 100
    subprocess.run([sys.executable, os.path.join(ROOT, 'music_make.py'), base, '--bpm', str(bpm), '--bars', str(bars), '--style', style, '--seed', str(seed)], check=True, capture_output=True)
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', base + '.wav', '-af', 'loudnorm=I=-14:TP=-1:LRA=11', '-ar', '44100', '-c:a', 'libmp3lame', '-b:a', '192k', base + '.mp3'], check=True)
    it['beat'] = name; it['bars'] = bars; print(name, bpm, style, bars)
    json.dump(q, open(qp, 'w'), ensure_ascii=False, indent=1)
