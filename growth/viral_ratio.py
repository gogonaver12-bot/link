"""소재 고르기: 영상 조회수를 그 채널 중간값으로 나눈 배수(2배 이상 = 터진 영상). 출처 아이디어: youtube-agent-skill yt-viral (MIT).
입력 JSON: [{"channel":"..","title":"..","views":123}, ...] (공개 목록에서 손으로 모은 것, 로그인·긁기 없음)
사용: python3 viral_ratio.py collected.json --min 2.0"""
import json, sys, statistics
rows = json.load(open(sys.argv[1], encoding='utf-8')); mn = float(sys.argv[sys.argv.index('--min') + 1]) if '--min' in sys.argv else 2.0
med = {}
for r in rows: med.setdefault(r['channel'], []).append(r['views'])
med = {k: statistics.median(v) for k, v in med.items()}
out = sorted(({**r, 'x_median': round(r['views'] / med[r['channel']], 2)} for r in rows if med[r['channel']] > 0), key=lambda r: -r['x_median'])
for r in out:
    if r['x_median'] >= mn: print(f"{r['x_median']:>6}x  {r['channel']}  {r['title']}")
