"""랭킹형 쇼츠 재생 순서 (2026-12-23 흡수: 랭킹 쇼츠는 5~7개, 7·6·5 순서대로 말고 섞어서, 1위는 마지막).
사용: python3 rank_order.py 6 [seed]  →  예: [2, 6, 4, 5, 3, 1]
규칙: 첫 장면은 2위나 3위(센 것으로 시작), 1위는 맨 끝, 세 개 연속 내림차순(6,5,4) 금지, 개수 5~7."""
import json, random, sys

def order(n, seed=0):
    if not 5 <= n <= 7:
        raise ValueError('랭킹은 5~7개 (가장 잘 된 랭킹 쇼츠가 약 6개)')
    rng = random.Random(seed)
    for _ in range(500):
        first = rng.choice([2, 3])
        mid = [r for r in range(2, n + 1) if r != first]
        rng.shuffle(mid)
        seq = [first] + mid + [1]
        ok = all(not (seq[i] > seq[i + 1] > seq[i + 2]) for i in range(len(seq) - 2))
        if ok:
            return seq
    raise RuntimeError('no order')

if __name__ == '__main__':
    n = int(sys.argv[1]); s = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    print(json.dumps(order(n, s)))
