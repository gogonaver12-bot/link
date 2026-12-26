import multiprocessing as mp, os, time
from mother import wallet, llm
wallet.BRANCH = "claude-budget-test"
def job(i):
    try:
        t = wallet.reserve(1.0, f"race{i}")
    except wallet.Blocked as e:
        return ("no", str(e)[:60])
    ok = wallet.settle(t, 0.9)
    return ("yes", ok)
if __name__ == "__main__":
    assert not any(os.getenv(k) for k in ("ANTHROPIC_API_KEY", "CLAUDE_API_KEY"))
    c = llm.anthropic.Anthropic(api_key="not-a-key", max_retries=0)
    assert callable(c.beta.messages.create) and callable(c.models.retrieve) and c.max_retries == 0
    t0 = time.time()
    with mp.Pool(10) as p:
        r = p.map(job, range(10), chunksize=1)
    print(*r, sep="\n")
    led, _ = wallet._load(); m = led["months"][wallet.month()]
    print("합계", wallet._total(m), "한도", wallet.limit_usd(), "초", round(time.time() - t0, 1))
    assert wallet._total(m) <= wallet.limit_usd()
    wallet.BRANCH = "없는-가지"
    try: wallet.reserve(0.01, "x"); raise SystemExit("막혀야 함")
    except wallet.Blocked as e: print("장부 없음 →", e)
