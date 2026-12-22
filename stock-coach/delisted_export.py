# 상장폐지 종목 목록(FinanceDataReader, 로그인 없음) → out/delisted.json
import json, pandas as pd, FinanceDataReader as fdr
d = fdr.StockListing('KRX-DELISTING')
d['DelistingDate'] = pd.to_datetime(d['DelistingDate'], errors='coerce'); d['ListingDate'] = pd.to_datetime(d['ListingDate'], errors='coerce')
k = d[d['Market'].astype(str).str.contains('KOSPI') & (d['DelistingDate'] >= '2013-01-01') & d['Symbol'].astype(str).str.fullmatch(r'\d{6}')]
k = k[~k['Name'].astype(str).str.contains('우$|우B|스팩|리츠|ETF|ETN|KDR|투자신탁|호$')]
BAD = '감사의견|자본잠식|부도|파산|회생|매출액 미달|시가총액 미달|거래량 미달|불성실|횡령|배임|기업의 계속성|사업보고서'
out = [{'code': r.Symbol, 'name': r.Name, 'delist': str(r.DelistingDate)[:10], 'reason': str(r.Reason), 'bad': bool(pd.Series([str(r.Reason)]).str.contains(BAD).iloc[0])} for r in k.itertuples()]
json.dump(out, open('out/delisted.json', 'w'), ensure_ascii=False, indent=0)
print('상장폐지 보통주', len(out), '나쁜 사유', sum(o['bad'] for o in out))
