## 5. 프로덕션 레디(Production-Ready) 미들웨어 고도화

로컬 라우팅 미들웨어를 개발 서버에서 실제로 서비스되는 프로덕션 환경으로 올릴 때는 전혀 다른 차원의 고민이 필요하다. 아무리 비용을 90% 아껴준다고 해도, 사내 다른 팀이나 사용자가 무분별하게 요청을 날려 서버가 다운되거나, 외부에서 API Key 탈취로 인해 우리 서버가 악용된다면 소탐대실이다.

이번 장에서는 앞서 만든 50줄짜리 기본 프록시 서버에 **1) API Key 인증 및 Rate Limiting, 2) Redis 기반 응답 캐싱, 3) Prometheus & Grafana 모니터링, 4) Docker Compose 원클릭 배포**를 붙여 즉시 실무에 투입할 수 있는 수준으로 완성한다.

---

### 5.1. 보안과 안정성: API Key 인증 및 Rate Limiting

프로덕션 환경의 기본은 '누가 요청을 보내는지 알고, 너무 많이 보내면 막는 것'이다. FastAPI의 의존성 주입(Dependency Injection)과 `slowapi` 라이브러리를 사용하면 단 몇 줄로 구현할 수 있다.

#### 구현 코드 (`security.py`)
```python
from fastapi import Request, HTTPException, Security
from fastapi.security.api_key import APIKeyHeader
from slowapi import Limiter
from slowapi.util import get_remote_address

# IP 기반 또는 API Key 기반 Rate Limiter 설정
limiter = Limiter(key_func=get_remote_address)

API_KEY_NAME = "X-API-Key"
api_key_header = APIKeyHeader(name=API_KEY_NAME, auto_error=False)

# 실제 운영 환경에서는 DB나 환경 변수로 관리해야 함
VALID_API_KEYS = {"sk-my-company-internal-key-123"}

async def verify_api_key(api_key: str = Security(api_key_header)):
    if api_key not in VALID_API_KEYS:
        raise HTTPException(
            status_code=403,
            detail="Could not validate credentials. Invalid API Key."
        )
    return api_key
```

라우터에 적용할 때는 `@limiter.limit("10/minute")` 데코레이터를 붙여 분당 요청 수를 제한한다. 특정 사용자의 악의적인 루프나 버그로 인한 서버 폭주를 원천 차단하는 방어선이다.

---

### 5.2. 속도 극대화: Redis 캐싱으로 중복 요청 제거

동일한 질문이나 유사한 프롬프트에 대해 매번 Ollama가 LLM 연산을 수행할 필요는 없다. 특히 사내 챗봇이나 코드 리뷰 봇은 중복 질문이 많기 때문에 Redis를 앞에 두는 것만으로도 응답 속도를 밀리초(ms) 단위로 단축할 수 있다.

#### Redis 캐싱 미들웨어 로직 (`cache.py`)
```python
import redis
import hashlib
import json

# Redis 연결 설정
redis_client = redis.Redis(host='redis', port=6379, db=0, decode_responses=True)

def get_cache_key(prompt: str, model: str) -> str:
    """프롬프트와 모델명을 조합해 고유한 해시 키 생성"""
    raw_key = f"{model}:{prompt}"
    return f"llm_cache:{hashlib.sha256(raw_key.encode()).hexdigest()}"

def get_cached_response(prompt: str, model: str):
    key = get_cache_key(prompt, model)
    cached = redis_client.get(key)
    if cached:
        return json.loads(cached)
    return None

def set_cached_response(prompt: str, model: str, response_data: dict, expire_sec: int = 3600):
    key = get_cache_key(prompt, model)
    redis_client.setex(key, expire_sec, json.dumps(response_data))
```

프록시 엔드포인트(`/v1/chat/completions`) 내부에서 OpenAI API 호출 직전 Redis를 조회하고, 캐시 미스(Miss) 시에만 Ollama로 요청을 전달한 뒤 결과를 캐시에 저장하면 된다.

---

### 5.3. 가시성 확보: Prometheus & Grafana 모니터링

"측정할 수 없으면 관리할 수 없다." API 호출 성공률, 평균 응답 시간, 토큰 처리량 등을 실시간으로 모니터링해야 장애에 선제 대응할 수 있다. `prometheus-fastapi-instrumentator`를 활용한다.

#### 메트릭 연동 코드 (`main.py`에 추가)
```python
from prometheus_fastapi_instrumentator import Instrumentator

# FastAPI 앱 생성 후 아래 코드 추가
instrumentator = Instrumentator().instrument(app)

@app.on_event("startup")
async def startup():
    instrumentator.expose(app, endpoint="/metrics")
```

이제 `/metrics` 엔드포인트로 Prometheus가 데이터를 수집할 수 있게 열렸다. Grafana에 연결하면 대시보드에서 초당 요청 수(RPS)와 지연 시간(Latency)을 시각적으로 확인할 수 있다.

---

### 5.4. 원클릭 배포: Docker & Docker Compose 환경 구축

모든 컴포넌트(FastAPI 미들웨어, Ollama, Redis, Prometheus, Grafana)를 하나의 설정으로 묶어 서버에 배포한다.

#### `docker-compose.yml`
```yaml
version: '3.8'

services:
  middleware:
    build: .
    ports:
      - "8000:8000"
    environment:
      - OLLAMA_HOST=http://ollama:11434
      - REDIS_HOST=redis
    depends_on:
      - ollama
      - redis
    restart: always

  ollama:
    image: ollama/ollama:latest
    ports:
      - "11434:11434"
    volumes:
      - ollama_data:/root/.ollama
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: all
              capabilities: [gpu]
    restart: always

  redis:
    image: redis:alpine
    ports:
      - "6379:6379"
    restart: always

  prometheus:
    image: prom/prometheus:latest
    ports:
      - "9090:9090"
    volumes:
      - ./prometheus.yml:/etc/prometheus/prometheus.yml
    restart: always

  grafana:
    image: grafana/grafana:latest
    ports:
      - "3000:3000"
    restart: always

volumes:
  ollama_data:
```

#### `prometheus.yml` 설정 파일
```yaml
global:
  scrape_interval: 15s

scrape_configs:
  - job_name: 'llm-middleware'
    static_configs:
      - targets: ['middleware:8000']
```

이 상태에서 터미널에 아래 명령어 한 줄만 치면 프로덕션 환경 구축이 끝난다.
```bash
docker-compose up -d --build
```

---

### 5.5. 프로덕션 배포 전 체크리스트

서버를 외부에 노출하기 전, 아래 항목을 반드시 점검하자.

1. **GPU 드라이버 확인**: Docker 내부에서 NVIDIA GPU를 정상 인식하는가? (`docker run --rm --gpus all ollama/ollama nvidia-smi` 명령어로 확인)
2. **API Key 보안**: 소스 코드나 `docker-compose.yml`에 하드코딩하지 않고 `.env` 파일로 분리했는가?
3. **메모리(RAM/VRAM) 모니터링**: Llama 3 8B 모델 기준 최소 8GB 이상의 VRAM이 상시 확보되어 있는가?
4. **헬스체크(Health Check)**: 미들웨어가 Ollama와 Redis의 상태를 주기적으로 체크하고 있는가?

이제 사내 시스템은 외부 상용 API 의존성에서 완전히 독립되었으며, 비용 폭탄의 위험 없이 안전하게 고성능 로컬 AI 인프라를 활용할 수 있다.
