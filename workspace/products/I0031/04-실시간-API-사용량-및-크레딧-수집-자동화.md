## 4. 실시간 API 사용량 및 크레딧 수집 자동화

AI 서비스를 여러 개 운영하면 **누가, 언제, 얼마나** 호출했는지 파악하기가 쉽지 않습니다. 이 장에서는 **Cron Job**을 이용해 **일일·시간별** 사용량을 자동으로 수집하고, **OpenAI**와 **Anthropic**의 공식 사용량 조회 API를 연동해 토큰 수치를 원화·달러 비용으로 변환하는 전체 흐름을 구현합니다.  

> **핵심 흐름**  
> 1️⃣ Cron → 스크립트 실행 (시간/일 단위)  
> 2️⃣ API → 사용량(토큰) 조회  
> 3️⃣ 토큰 → 비용 변환 로직 적용  
> 4️⃣ 결과 DB/CSV 저장 + 알림(옵션)  
> 5️⃣ 오류 발생 시 재시도 + 로깅  

아래 단계별 가이드를 따라 하면 **코드 복붙**만으로 바로 운영 환경에 적용할 수 있습니다.

---

### 1️⃣ 사전 준비

| 항목 | 내용 | 비고 |
|------|------|------|
| Python | 3.9 이상 | 가상환경 권장 (`venv` 혹은 `conda`) |
| 패키지 | `requests`, `pytz`, `python-dotenv`, `backoff`, `loguru` | `pip install -r requirements.txt` |
| 환경 변수 | `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `USD_KRW_RATE` | `.env` 파일에 저장 |
| DB/파일 | SQLite 혹은 CSV (예시에서는 CSV) | 추후 대시보드와 연동 가능 |

**`.env` 예시**

```dotenv
OPENAI_API_KEY=sk-****************
ANTHROPIC_API_KEY=claude-****************
USD_KRW_RATE=1330   # 1 USD = 1330 KRW (실시간 API로 교체 가능)
OPENAI_COST_PER_1K_TOKENS=0.02   # USD
ANTHROPIC_COST_PER_1K_TOKENS=0.015   # USD
```

---

### 2️⃣ Cron Job 설정

#### 2‑1. 시스템 Crontab 열기
```bash
crontab -e
```

#### 2‑2. 일일·시간별 실행 스케줄 추가  
```cron
# 매일 00:10에 전일 전체 사용량 수집
0 10 * * * /usr/bin/python3 /home/you/ai_cost_collector/daily_collect.py >> /var/log/ai_cost_daily.log 2>&1

# 매시간 5분에 현재 시간 구간(지난 1시간) 사용량 수집
5 * * * * /usr/bin/python3 /home/you/ai_cost_collector/hourly_collect.py >> /var/log/ai_cost_hourly.log 2>&1
```

> **팁**: 로그 파일은 `logrotate` 로 관리하면 디스크 용량 초과를 방지할 수 있습니다.

---

### 3️⃣ 사용량 조회 스크립트 구현

#### 3‑1. 공통 유틸리티 (`utils.py`)

```python
import os, json, time
import requests
from dotenv import load_dotenv
from loguru import logger
import backoff

load_dotenv()

HEADERS_OPENAI = {"Authorization": f"Bearer {os.getenv('OPENAI_API_KEY')}"}
HEADERS_ANTHROPIC = {"x-api-key": os.getenv('ANTHROPIC_API_KEY')}

# 재시도 정책 (exponential backoff, 최대 5회)
def retry_on_exception():
    return backoff.on_exception(backoff.expo,
                                (requests.exceptions.RequestException, ),
                                max_tries=5,
                                jitter=backoff.full_jitter)

@retry_on_exception()
def get_json(url, headers, params=None):
    resp = requests.get(url, headers=headers, params=params, timeout=10)
    resp.raise_for_status()
    return resp.json()
```

#### 3‑2. OpenAI 사용량 조회 (`openai_collect.py`)

```python
from datetime import datetime, timedelta
from utils import get_json, HEADERS_OPENAI, logger

def fetch_openai_usage(start_ts, end_ts):
    """
    start_ts, end_ts: UTC timestamp (seconds)
    """
    url = "https://api.openai.com/v1/usage"
    params = {
        "start_date": datetime.utcfromtimestamp(start_ts).strftime("%Y-%m-%d"),
        "end_date": datetime.utcfromtimestamp(end_ts).strftime("%Y-%m-%d")
    }
    data = get_json(url, HEADERS_OPENAI, params)
    # 반환 예시: {"total_tokens": 123456, "total_requests": 78}
    return data
```

#### 3‑3. Anthropic 사용량 조회 (`anthropic_collect.py`)

```python
from utils import get_json, HEADERS_ANTHROPIC, logger
from datetime import datetime, timedelta

def fetch_anthropic_usage(start_ts, end_ts):
    url = "https://api.anthropic.com/v1/usage"
    params = {
        "start": datetime.utcfromtimestamp(start_ts).isoformat() + "Z",
        "end": datetime.utcfromtimestamp(end_ts).isoformat() + "Z"
    }
    data = get_json(url, HEADERS_ANTHROPIC, params)
    # 반환 예시: {"token_count": 98765}
    return data
```

> **주의**: 실제 Anthropic API 엔드포인트와 파라미터는 문서 버전에 따라 다를 수 있으니 최신 스펙을 확인한다.

---

### 4️⃣ 비용 변환 로직 (`cost_calc.py`)

```python
import os
from decimal import Decimal, ROUND_HALF_UP

USD_KRW = Decimal(os.getenv('USD_KRW_RATE'))
OPENAI_COST = Decimal(os.getenv('OPENAI_COST_PER_1K_TOKENS'))   # USD per 1k tokens
ANTH_COST  = Decimal(os.getenv('ANTHROPIC_COST_PER_1K_TOKENS'))

def token_to_usd(token_cnt, provider):
    if provider == "openai":
        cost = (Decimal(token_cnt) / 1000) * OPENAI_COST
    elif provider == "anthropic":
        cost = (Decimal(token_cnt) / 1000) * ANTH_COST
    else:
        raise ValueError("unknown provider")
    return cost.quantize(Decimal('0.0001'), rounding=ROUND_HALF_UP)

def usd_to_krw(usd):
    return (usd * USD_KRW).quantize(Decimal('1'), rounding=ROUND_HALF_UP)
```

---

### 5️⃣ 일일·시간별 수집 메인 스크립트

#### 5‑1. `daily_collect.py`

```python
import csv, time
from datetime import datetime, timedelta, timezone
from openai_collect import fetch_openai_usage
from anthropic_collect import fetch_anthropic_usage
from cost_calc import token_to_usd, usd_to_krw
from loguru import logger

def main():
    today = datetime.now(timezone.utc).date()
    yesterday = today - timedelta(days=1)

    start_ts = int(datetime.combine(yesterday, datetime.min.time(), tzinfo=timezone.utc).timestamp())
    end_ts   = int(datetime.combine(yesterday, datetime.max.time(), tzinfo=timezone.utc).timestamp())

    # OpenAI
    o_data = fetch_openai_usage(start_ts, end_ts)
    o_usd = token_to_usd(o_data["total_tokens"], "openai")
    o_krw = usd_to_krw(o_usd)

    # Anthropic
    a_data = fetch_anthropic_usage(start_ts, end_ts)
    a_usd = token_to_usd(a_data["token_count"], "anthropic")
    a_krw = usd_to_krw(a_usd)

    # CSV 저장
    file_path = f"data/usage_{yesterday}.csv"
    with open(file_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["date","provider","tokens","usd","krw"])
        writer.writerow([yesterday,"openai",o_data["total_tokens"],float(o_usd),int(o_krw)])
        writer.writerow([yesterday,"anthropic",a_data["token_count"],float(a_usd),int(a_krw)])

    logger.info(f"✅ {yesterday} 사용량 저장 완료: {file_path}")

if __name__ == "__main__":
    main()
```

#### 5‑2. `hourly_collect.py` (지난 1시간 기준)

```python
import csv, time
from datetime import datetime, timedelta, timezone
# 동일한 fetch·calc 함수 재사용
from openai_collect import fetch_openai_usage
from anthropic_collect import fetch_anthropic_usage
from cost_calc import token_to_usd, usd_to_krw
from loguru import logger

def main():
    now = datetime.now(timezone.utc)
    one_hour_ago = now - timedelta(hours=1)

    start_ts = int(one_hour_ago.timestamp())
    end_ts   = int(now.timestamp())

    # OpenAI
    o_data = fetch_openai_usage(start_ts, end_ts)
    o_usd = token_to_usd(o_data["total_tokens"], "openai")
    o_krw = usd_to_krw(o_usd)

    # Anthropic
    a_data = fetch_anthropic_usage(start_ts, end_ts)
    a_usd = token_to_usd(a_data["token_count"], "anthropic")
    a_krw = usd_to_krw(a_usd)

    # CSV append
    file_path = "data/hourly_usage.csv"
    with open(file_path, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        ts_str = now.strftime("%Y-%m-%d %H:%M")
        writer.writerow([ts_str, "openai", o_data["total_tokens"], float(o_usd), int(o_krw)])
        writer.writerow([ts_str, "anthropic", a_data["token_count"], float(a_usd), int(a_krw)])

    logger.info(f"⏱️ {ts_str} 시간대 사용량 기록 완료")

if __name__ == "__main__":
    main()
```

---

### 6️⃣ 오류 처리 & 로깅 체크리스트

- [ ] **네트워크 오류** → `backoff` 적용 (위 `utils.py` 참고)  
- [ ] **API 레이트 제한** → 응답 헤더 `Retry-After` 확인 후 `time.sleep()`  
- [ ] **JSON 파싱 실패** → `try/except` 로 `KeyError` 잡고 원본 응답을 별도 파일에 저장  
- [ ] **시계열 정합성** → UTC 기준 `datetime` 사용, 로컬 타임존 변환은 `pytz` 로 명시  
- [ ] **로그 레벨** → `INFO`는 정상 흐름, `ERROR`는 재시도 후에도 실패한 경우  

`loguru` 설정 예시 (`logger_config.py`)

```python
from loguru import logger
logger.add("logs/{time:YYYY-MM-DD}.log",
           rotation="00:00",
           retention="14 days",
           level="INFO",
           backtrace=True,
           diagnose=True)
```

---

### 7️⃣ 바로 복붙 가능한 프롬프트·템플릿

| 목적 | 프롬프트(예시) |
|------|----------------|
| **Slack 알림** (비용 급증) | `curl -X POST -H 'Content-type: application/json' --data '{"text":"⚠️ OpenAI 오늘 비용이 200,000 KRW를 초과했습니다."}' https://hooks.slack.com/services/…` |
| **대시보드 CSV 로드** | `SELECT date, provider, SUM(tokens) AS tokens, SUM(usd) AS usd, SUM(krw) AS krw FROM usage GROUP BY date, provider ORDER BY date DESC;` |
| **환율 자동 업데이트** (선택) | `curl "https://open.er-api.com/v6/latest/USD" | jq -r '.rates.KRW'` → `export USD_KRW_RATE=$(…)` |

---

### 8️⃣ 마무리 점검

1. `crontab -l` 로 등록된 스케줄 확인  
2. `tail -f /var/log/ai_cost_daily.log` 로 첫 실행 로그 검증  
3. `data/` 디렉터리에 CSV 파일이 정상 생성됐는지 확인  
4. 비용이 급증하면 알림 로직(슬랙/메일) 추가  

위 과정을 자동화하면 **시간당·일별 사용량을 정확히 파악**하고, **예산 초과 위험을 사전에 차단**할 수 있습니다. 이제 수집된 데이터를 기반으로 대시보드(예: Grafana, Metabase)와 연동하면 실시간 비용 모니터링이 완성됩니다. 🚀
