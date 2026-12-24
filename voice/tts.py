"""voice/lines.json {ep, takes:[{name, voice, rate, pitch}], lines:[읽을 말]} → out/<ep>/<take>/NN.mp3 + 단어 시각 NN.json"""
import asyncio, edge_tts, json, os
J = json.load(open('voice/lines.json'))
async def one(t, v, base):
    for i in range(4):
        try:
            c = edge_tts.Communicate(t, v['voice'], rate=v.get('rate', '+0%'), pitch=v.get('pitch', '+0Hz'), boundary='WordBoundary'); W = []
            with open(base + '.mp3', 'wb') as f:
                async for x in c.stream():
                    if x['type'] == 'audio': f.write(x['data'])
                    elif x['type'] == 'WordBoundary': W.append([x['offset'] / 1e7, x['duration'] / 1e7, x['text']])
            json.dump(W, open(base + '.json', 'w'), ensure_ascii=False); return
        except Exception as e: print('retry', e); await asyncio.sleep(3 * (i + 1))
    raise SystemExit('fail ' + base)
async def main():
    for v in J['takes']:
        d = f"out/{J['ep']}/{v['name']}"; os.makedirs(d, exist_ok=True)
        for k, t in enumerate(J['lines']): await one(t, v, f'{d}/{k:02d}')
asyncio.run(main())
