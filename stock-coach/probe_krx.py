# 상장폐지 종목까지 받을 수 있는지 확인 (pykrx = 한국거래소·네이버 공개 자료)
import traceback
try:
    from pykrx import stock
    df = stock.get_market_cap("20141230", market="KOSPI")
    print("2014-12-30 KOSPI 종목 수", len(df)); print(df.sort_values("거래대금", ascending=False).head(3))
    names = {t: stock.get_market_ticker_name(t) for t in list(df.index)[:5]}; print(names)
    now = set(stock.get_market_ticker_list("20261218", market="KOSPI")); gone = [t for t in df.index if t not in now]
    print("지금은 없는 종목 수", len(gone), gone[:10])
    if gone:
        o = stock.get_market_ohlcv("20150101", "20151231", gone[0], adjusted=True); print("폐지 종목 시세 행", len(o)); print(o.head(2))
        f = stock.get_market_trading_volume_by_date("20150101", "20150131", gone[0]); print("수급 열", list(f.columns)[:8], len(f))
except Exception:
    traceback.print_exc()
