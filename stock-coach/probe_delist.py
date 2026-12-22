# 상장폐지 종목 과거 시세를 로그인 없이 받을 수 있는지 (2차)
import json, traceback, urllib.request
import FinanceDataReader as fdr, pandas as pd
UA = {'User-Agent': 'Mozilla/5.0'}
def get(u): return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=30).read()
d = fdr.StockListing('KRX-DELISTING')
d['DelistingDate'] = pd.to_datetime(d['DelistingDate'], errors='coerce'); d['ListingDate'] = pd.to_datetime(d['ListingDate'], errors='coerce')
k = d[(d['Market'].astype(str).str.contains('KOSPI')) & (d['DelistingDate'] >= '2015-01-01') & (d['DelistingDate'] <= '2022-06-30') & (d['ListingDate'] < '2015-01-01')]
k = k[~k['Name'].astype(str).str.contains('우$|우B|스팩|리츠|ETF|ETN')]
print('KOSPI 폐지(2015~2022, 보통주)', len(k)); print(k['Reason'].astype(str).str[:12].value_counts().head(8).to_string())
print(k[['Symbol', 'Name', 'DelistingDate', 'Reason']].head(8).to_string())
for sym in list(k['Symbol'].astype(str).str.zfill(6))[:4]:
    try:
        b = get(f'https://api.finance.naver.com/siseJson.naver?symbol={sym}&requestType=1&startTime=20130101&endTime=20221231&timeframe=day')
        rows = [r for r in b.decode('utf-8', 'ignore').split('\n') if r.strip().startswith('["2')]; print('네이버', sym, len(rows), rows[:1])
    except Exception as e: print('네이버 실패', sym, str(e)[:60])
    for src in [sym, 'KRX-DELISTING:' + sym, 'KRX:' + sym]:
        try: df = fdr.DataReader(src, '2013-01-01', '2022-12-31'); print('fdr', src, len(df), list(df.columns)[:6])
        except Exception as e: print('fdr 실패', src, str(e)[:80])
