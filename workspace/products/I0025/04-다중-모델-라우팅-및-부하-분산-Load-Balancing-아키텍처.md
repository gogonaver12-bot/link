## 4. 다중 모델 라우팅 및 부하 분산(Load Balancing) 아키텍처

로컬 LLM 도입 초기에는 단일 Ollama 인스턴스로도 충분해 보이지만, 사내 트래픽이 몰리기 시작하면 병목 현상이 발생한다. LLM 추론은 CPU/GPU 연산 비용이 매우 높기 때문에 단일 서버는 쉽게 과부하에 빠진다. 

이번 장에서는 여러 대의 Ollama 인스턴스를 묶어 가용성을 높이고, 프롬프트의 복잡도에 따라 모델을 동적으로 배분(Routing)하며, 장애 발생 시 무중단으로 우회(Fallback)하는 실전 미들웨어 아키텍처를 구축한다.

---

### 1. 단일 서버 한계 극복: 다중 Ollama 인스턴스 연동

Ollama는 기본적으로 로컬 포트(`11343` 등)를 통해 REST API를 제공한다. 서버가 부족하다면 사내 유휴 PC나 클라우드 VM에 Ollama를 분산 설치하고, 미들웨어가 라운드 로빈(Round-Robin) 방식으로 부하를 분산해야 한다.

```
[Client] ---> [FastAPI Router Middleware] 
                   ├── (요청 1) ---> [Ollama Node A (GPU 1)]
                   ├── (요청 2) ---> [Ollama Node B (GPU 2)]
                   └── (요청 3) ---> [Ollama Node C (CPU Server)]
```

#### 분산 노드 관리 클래스 구현
아래 코드는 여러 Ollama 엔드포인트를 관리하고 라운드 로빈 방식으로 요청을 분산하는 파이썬 코드다. 복사해서 그대로 사용할 수 있다.

```python
import itertools
import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import StreamingResponse

app = FastAPI()

# 1. 분산된 Ollama 인스턴스 리스트 정의
OLLAMA_NODES = [
    "http://192.168.1.101:11434",
    "http://192.168.1.102:11434",
]
node_pool = itertools.cycle(OLLAMA_NODES)

def get_next_node() -> str:
    return next(node_pool)
```

---

### 2. 동적 모델 라우팅 전략 (Complexity-based Routing)

모든 요청에 거대 모델(예: Llama 3 70B)을 쓸 필요는 없다. "안녕?" 같은 단순 인사나 맞춤법 검사는 경량 모델(예: Llama 3 8B)로 처리하고, 복잡한 코드 작성이나 아키텍처 설계 요청만 대형 모델로 보내야 비용과 응답 속도를 모두 잡을 수 있다.

#### 프롬프트 복잡도 판별 로직
토큰 수, 키워드(Code, Architecture, Debug 등)를 기준으로 라우팅하는 실전 함수다.

```python
def route_model(prompt: str) -> str:
    """
    요청 내용의 복잡도에 따라 적절한 모델을 동적으로 선택
    """
    heavy_keywords = ["code", "refactor", "architecture", "debug", "설계", "구현", "코드"]
    
    # 조건 1: 프롬프트 길이가 500자 이상이거나 복잡도 키워드가 포함된 경우
    is_complex = len(prompt) > 500 or any(kw in prompt.lower() for kw in heavy_keywords)
    
    if is_complex:
        return "llama3:70b"  # 고성능/고비용 모델 (또는 사내 대형 모델)
    else:
        return "llama3:8b"   # 경량/고속 모델
```

---

### 3. Fallback(대체) 메커니즘으로 서비스 안정성 확보

분산 환경에서는 특정 노드가 다운되거나 OOM(Out of Memory)으로 응답하지 않는 상황이 빈번하다. 1번 노드가 실패하면 즉시 2번 노드로 재시도(Retry)하는 Fallback 로직이 필수적이다.

#### 안정성을 높인 프록시 엔드포인트 구현

```python
@app.post("/v1/chat/completions")
async def proxy_chat(request: Request):
    body = await request.json()
    messages = body.get("messages", [])
    
    # 마지막 유저 메시지 추출
    last_user_message = next((m["content"] for m in reversed(messages) if m["role"] == "user"), "")
    
    # 동적 라우팅 적용
    target_model = route_model(last_user_message)
    body["model"] = target_model
    
    # Fallback을 위한 노드 순회 시도 횟수 제한
    attempts = len(OLLAMA_NODES)
    last_exception = None

    for _ in range(attempts):
        node_url = get_next_node()
        target_url = f"{node_url}/api/chat"
        
        try:
            client = httpx.AsyncClient(timeout=60.0)
            
            # 스트리밍 응답 처리 여부 확인
            is_stream = body.get("stream", False)
            
            if is_stream:
                # 스트리밍인 경우 제너레이터 반환
                req = client.build_request("POST", target_url, json=body)
                response = await client.send(req, stream=True)
                
                if response.status_code != 200:
                    await response.aclose()
                    continue  # 다음 노드로 Fallback
                    
                async def stream_generator():
                    async for chunk in response.aiter_bytes():
                        yield chunk
                    await client.aclose()
                    
                return StreamingResponse(stream_generator(), media_type="application/x-ndjson")
            else:
                # 일반 응답 처리
                response = await client.post(target_url, json=body)
                await client.aclose()
                
                if response.status_code == 200:
                    return response.json()
                else:
                    continue # 다른 노드로 재시도
                    
        except (httpx.RequestError, httpx.TimeoutException) as e:
            last_exception = e
            continue # 네트워크 에러 발생 시 다음 노드로 전환

    # 모든 노드가 실패한 경우
    raise HTTPException(
        status_code=503, 
        detail=f"All Ollama nodes are currently unavailable. Last error: {str(last_exception)}"
    )
```

---

### 4. 라우터 레벨 에러 핸들링 및 예외 처리 체크리스트

프로덕션 환경에서 미들웨어를 운영할 때 반드시 점검해야 할 항목이다.

* [ ] **타임아웃 설정 (Timeout Configuration)**: LLM은 응답 생성 시간이 길므로 HTTP 클라이언트의 기본 타임아웃을 최소 60초 이상으로 설정했는가?
* [ ] **커넥션 풀링 (Connection Pooling)**: `httpx.AsyncClient`를 매 요청마다 생성하지 않고 재사용하여 자원 낭비를 막고 있는가?
* [ ] **상태 코드 매핑**: Ollama 내부 에러(500, 503)를 클라이언트가 이해할 수 있는 표준 OpenAI 형식의 에러 코드로 변환하고 있는가?
* [ ] **헬스체크 (Health Check)**: 주기적으로 백그라운드에서 각 Ollama 노드의 `/api/tags`를 호출해 살아있는 노드만 `node_pool`에 유지하고 있는가?

---

### 실전용 헬스체크 백그라운드 스니펫 추가

노드가 죽었을 때 불필요한 요청을 보내는 시간을 줄이려면 백그라운드에서 살아있는 노드만 필터링하는 로직을 결합하면 완벽하다.

```python
import asyncio

ACTIVE_NODES = OLLAMA_NODES.copy()

async def health_check_loop():
    global ACTIVE_NODES
    while True:
        healthy = []
        async with httpx.AsyncClient(timeout=3.0) as client:
            for node in OLLAMA_NODES:
                try:
                    res = await client.get(f"{node}/api/tags")
                    if res.status_code == 200:
                        healthy.append(node)
                except:
                    pass
        if healthy:
            ACTIVE_NODES = healthy
        await asyncio.sleep(10) # 10초마다 헬스체크

@app.on_event("startup")
async def startup_event():
    asyncio.create_task(health_check_loop())
```

이 미들웨어를 적용하면 단일 서버 장애에 구애받지 않고, 트래픽 분산과 비용 절감(경량 모델 우선 배정)을 동시에 달성할 수 있다. 이제 사내 인프라는 외부 API 장애와 비용 폭탄으로부터 완전히 독립된다.
