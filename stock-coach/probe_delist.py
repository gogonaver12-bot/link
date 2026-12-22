# 로그인 없이 상장폐지 종목 자료를 받을 수 있는지 확인
import json, re, traceback, urllib.request, urllib.parse
UA = {'User-Agent': 'Mozilla/5.0'}
def get(url, data=None, ref=None):
    h = dict(UA); 
    if ref: h['Referer'] = ref
    req = urllib.request.Request(url, data=urllib.parse.urlencode(data).encode() if data else None, headers=h)
    return urllib.request.urlopen(req, timeout=30).read()
codes = []
# 1) KIND 상장폐지 목록 (공시 사이트, 로그인 없음)
try:
    b = get('https://kind.krx.co.kr/investwarn/delcompany.do', {'method': 'searchDelCompanySub', 'currentPageSize': '3000', 'pageIndex': '1', 'orderMode': '1', 'orderStat': 'D', 'searchMode': '', 'marketType': '1', 'fromDate': '2015-01-01', 'toDate': '2026-12-21'}, 'https://kind.krx.co.kr/investwarn/delcompany.do?method=searchDelCompanyMain')
    t = b.decode('utf-8', 'ignore'); rows = re.findall(r'<tr[\s\S]*?</tr>', t)
    print('KIND 길이', len(t), '행', len(rows)); 
    for r in rows[1:4]: print(' ', re.sub(r'<[^>]+>', ' ', r).split()[:8])
    codes = re.findall(r"companysummary_open\('(\d{5,6})'", t)[:5] or re.findall(r'>(\d{6})<', t)[:5]
    print('KIND 코드 예', codes)
except Exception: traceback.print_exc()
# 2) FinanceDataReader
try:
    import FinanceDataReader as fdr
    d = fdr.StockListing('KRX-DELISTING'); print('fdr 폐지 목록', len(d), list(d.columns)[:8]); print(d.head(3).to_string()[:600])
    if not codes and 'Symbol' in d: codes = list(d['Symbol'].astype(str).str.zfill(6))[:5]
except Exception: traceback.print_exc()
# 3) 폐지 종목 과거 시세: 네이버 siseJson, 야후, fdr
for c in codes[:3]:
    c = c.zfill(6)
    try:
        b = get(f'https://api.finance.naver.com/siseJson.naver?symbol={c}&requestType=1&startTime=20150101&endTime=20211231&timeframe=day')
        rows = [r for r in b.decode('utf-8', 'ignore').split('\n') if r.strip().startswith('["2')]
        print('네이버 siseJson', c, len(rows), rows[:1])
    except Exception as e: print('네이버 실패', c, str(e)[:80])
    try:
        j = json.loads(get(f'https://query1.finance.yahoo.com/v8/finance/chart/{c}.KS?period1=1420070400&period2=1640995200&interval=1d'))
        ts = (j.get('chart', {}).get('result') or [{}])[0].get('timestamp') or []; print('야후', c, len(ts))
    except Exception as e: print('야후 실패', c, str(e)[:80])
    try:
        import FinanceDataReader as fdr
        df = fdr.DataReader(c, '2015-01-01', '2021-12-31'); print('fdr 시세', c, len(df))
    except Exception as e: print('fdr 시세 실패', c, str(e)[:80])
# 4) 과거 특정 날짜 전 종목 시가총액 (그해 상위 종목 고르기용): 네이버 과거 시총 페이지는 없음 → fdr 'KRX' 날짜 지정 확인
try:
    import FinanceDataReader as fdr
    s = fdr.StockListing('KRX', '2014-12-30') if hasattr(fdr, 'StockListing') else None
    print('fdr 날짜 목록', None if s is None else len(s))
except Exception as e: print('fdr 날짜 목록 실패', str(e)[:120])
