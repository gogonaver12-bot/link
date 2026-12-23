"""scripts.json의 줄마다 edge-tts로 한국어 음성을 만든다 -> out/<ep>/<k>.mp3 (+ share/ask)."""
import json, os, asyncio, edge_tts
S = json.load(open('voice/scripts.json')); V = os.environ.get('VOICE') or S['voice']; R = os.environ.get('RATE') or S['rate']
async def one(text, path):
    if os.path.exists(path) and os.path.getsize(path) > 1000: return
    for i in range(4):
        try:
            await edge_tts.Communicate(text, V, rate=R).save(path); return
        except Exception as e:
            print('retry', path, e); await asyncio.sleep(3 * (i + 1))
    raise SystemExit('fail ' + path)
async def main():
    for ep in S['episodes']:
        d = os.path.join('out', V + R, ep['id']); os.makedirs(d, exist_ok=True)
        items = [(f'{k:02d}', l['say']) for k, l in enumerate(ep['lines'])] + [('share', ep['share']), ('ask', ep['ask'])]
        for k, t in items: await one(t, os.path.join(d, k + '.mp3'))
        print(ep['id'], 'ok')
asyncio.run(main())
