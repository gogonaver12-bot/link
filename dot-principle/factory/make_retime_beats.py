"""retime_plan.json대로 같은 스타일·씨앗으로 느린 bpm 곡을 beats/s-<ep>에 만든다(-14 LUFS)."""
import os, sys, json, subprocess
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); ROOT = os.path.dirname(HERE)
plan = json.load(open(os.path.join(HERE, 'factory', 'retime_plan.json')))
only = set(sys.argv[1:])
for ep, v in plan.items():
    if v['new'] == int(v['old']) or (only and ep not in only): continue
    d = os.path.join(HERE, 'beats', 's-' + ep.split('-', 1)[1]); os.makedirs(d, exist_ok=True); base = os.path.join(d, 'beat')
    if os.path.exists(base + '.mp3'): continue
    subprocess.run([sys.executable, os.path.join(ROOT, 'music_make.py'), base, '--bpm', str(v['new']), '--bars', str(v['bars']), '--style', v['style'], '--seed', str(v['seed'])], check=True, capture_output=True)
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', base + '.wav', '-af', 'loudnorm=I=-14:TP=-1:LRA=11', '-ar', '44100', '-c:a', 'libmp3lame', '-b:a', '192k', base + '.mp3'], check=True)
    print(ep, v['new'], flush=True)
