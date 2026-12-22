"""유튜브 스튜디오 시청 지속률 내보내기(csv: 시간(초 또는 %), 시청 비율 %)를 읽어 문제 지점 찾기. 아이디어: youtube-agent-skill yt-retention (MIT), 숫자 기준은 우리 규칙.
- 훅 새는 곳: 첫 3초에 15%p 넘게 빠짐
- 절벽: 2초 안에 5%p 넘게 빠지는 곳
- 미끄럼: 중간 구간 평균 기울기가 초당 1%p 넘게 빠짐
사용: python3 retention_read.py retention.csv"""
import csv, sys
rows = []
for r in csv.reader(open(sys.argv[1], encoding='utf-8-sig')):
    try: rows.append((float(r[0]), float(r[1].strip('%'))))
    except (ValueError, IndexError): pass
if not rows: sys.exit('읽을 줄이 없어요')
t0 = rows[0][1]; first3 = [v for (t, v) in rows if t <= 3]
if first3 and t0 - min(first3) > 15: print(f'훅 새는 곳: 첫 3초에 {t0 - min(first3):.0f}%p 빠짐 → 첫 0.5초에 결론 숫자·움직임')
for (ta, va), (tb, vb) in zip(rows, rows[1:]):
    if tb - ta <= 2 and va - vb > 5: print(f'절벽 {ta:.0f}~{tb:.0f}초: {va - vb:.0f}%p 빠짐 → 그 장면 줄이거나 앞당기기')
mid = [x for x in rows if rows[-1][0] * 0.2 <= x[0] <= rows[-1][0] * 0.8]
if len(mid) > 2:
    slope = (mid[0][1] - mid[-1][1]) / max(1e-6, mid[-1][0] - mid[0][0])
    if slope > 1: print(f'미끄럼: 중간에 초당 {slope:.1f}%p씩 빠짐 → 장면 바꾸는 간격 줄이기')
print(f'끝까지 본 비율 {rows[-1][1]:.0f}%')
