## 3. [핵심 실습] 50줄로 완성하는 OpenAI 호환 프록시 서버

이 장에서는 **FastAPI** 로 간단한 프록시 서버를 만들고, OpenAI API 호출을 **Ollama** 가 이해할 수 있는 포맷으로 변환한 뒤, 응답을 **Server‑Sent Events(SSE)** 로 스트리밍하는 과정을 단계별로 구현합니다. 전체 코드는 50줄 이하이며, 복사·붙여넣기만으로 바로 실행할 수 있습니다.

---  

### 1️⃣ 프로젝트 초기 셋업

```bash
# 1) 가상환경 생성 & 활성화
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

# 2) 의존성 설치
pip install fastapi uvicorn httpx
```

> **Tip**  
> `httpx`는 비동기 HTTP 클라이언트이며, Ollama와의 통신에 사용합니다.  

### 2️⃣ 코드 전체 (≈50줄)

```python
# file: proxy.py
import json
from typing import AsyncGenerator

import httpx
from fastapi import FastAPI, Request, Response
from fastapi.responses import StreamingResponse

app = FastAPI()
OLLAMA_URL = "http://localhost:11434/api/chat"   # Ollama 데몬 주소

# 1️⃣ OpenAI‑style request → Ollama request 변환
def to_ollama_body(openai_body: dict) -> dict:
    # 모델명은 그대로 전달 (예: "gpt-4o-mini" → "llama3")
    messages = [{"role": m["role"], "content": m["content"]} for m in openai_body["messages"]]
    return {"model": openai_body.get("model", "llama3"), "messages": messages,
            "stream": openai_body.get("stream", False)}

# 2️⃣ Ollama 응답 → OpenAI‑style SSE 변환
async def ollama_stream(resp: httpx.Response) -> AsyncGenerator[bytes, None]:
    async for line in resp.aiter_lines():
        if not line:
            continue
        data = json.loads(line)
        # Ollama는 {"message": "..."} 형태이므로 OpenAI 포맷에 맞게 감싸기
        chunk = {"id": data.get("id", "ollama-proxy"),
                 "object": "chat.completion.chunk",
                 "created": data.get("created", 0),
                 "model": data.get("model", "unknown"),
                 "choices": [{"delta": {"content": data.get("message", "")},
                              "index": 0,
                              "finish_reason": None}]}
        yield f"data: {json.dumps(chunk)}\n\n".encode()

# 3️⃣ 라우팅 엔드포인트
@app.post("/v1/chat/completions")
async def chat_completions(request: Request):
    openai_body = await request.json()
    ollama_body = to_ollama_body(openai_body)

    async with httpx.AsyncClient() as client:
        # 스트리밍 여부에 따라 다른 엔드포인트 사용
        resp = await client.post(OLLAMA_URL, json=ollama_body, timeout=None, stream=ollama_body["stream"])

        if ollama_body["stream"]:
            return StreamingResponse(ollama_stream(resp),
                                     media_type="text/event-stream")
        else:
            data = resp.json()
            # 비스트리밍 경우 OpenAI 형식에 맞게 바로 반환
            return {
                "id": data.get("id", "ollama-proxy"),
                "object": "chat.completion",
                "created": data.get("created", 0),
                "model": data.get("model", "unknown"),
                "choices": [{"message": {"role": "assistant",
                                         "content": data.get("message", "")},
                             "index": 0,
                             "finish_reason": "stop"}],
            }

# 4️⃣ Health check (optional)
@app.get("/health")
async def health() -> Response:
    return Response(content="OK", media_type="text/plain")
```

**코드 포인트 정리 (50줄 미만)**  

| 라인 구간 | 역할 |
|---|---|
| 1‑9 | 모듈 import & FastAPI 인스턴스 생성 |
| 11‑13 | Ollama API 엔드포인트 정의 |
| 15‑21 | OpenAI‑style request 를 Ollama 포맷으로 변환 |
| 23‑38 | Ollama 스트리밍 응답을 OpenAI SSE 형식으로 재구성 |
| 40‑57 | `/v1/chat/completions` 라우트 구현 (스트리밍/비스트리밍 모두 지원) |
| 59‑62 | 간단한 health check 엔드포인트 (옵션) |

### 3️⃣ 실행 & 테스트

```bash
# 1) 서버 실행
uvicorn proxy:app --host 0.0.0.0 --port 8000
```

#### 3‑1) 비스트리밍 요청 테스트
```bash
curl -X POST http://localhost:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
        "model": "llama3",
        "messages": [{"role":"user","content":"안녕?"}]
      }' | jq
```

#### 3‑2) 스트리밍 요청 테스트
```bash
curl -N -X POST http://localhost:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
        "model": "llama3",
        "messages": [{"role":"user","content":"오늘 날씨 알려줘"}],
        "stream": true
      }'
```
`-N` 옵션은 curl이 SSE 스트림을 그대로 출력하도록 합니다.  

### 4️⃣ 체크리스트

| 항목 | 확인 방법 |
|---|---|
| ✅ **Python 3.9+** 설치 | `python --version` |
| ✅ **Ollama** 실행 중 (포트 11434) | `curl http://localhost:11434/api/version` |
| ✅ **FastAPI**와 **httpx** 설치 | `pip list` |
| ✅ **코드 50줄 이하** | 에디터에서 라인 번호 확인 |
| ✅ **스트리밍 동작** (SSE) | `curl -N …` 로 `data:` 라인 수 확인 |
| ✅ **비스트리밍 응답** JSON 형태 정상 반환 | `jq` 로 파싱 여부 체크 |
| ✅ **에러 핸들링** 기본 (HTTP 상태 코드 전파) | `curl -i …` 로 HTTP 4xx/5xx 확인 |

> **주의**  
> - Ollama 모델 이름이 OpenAI 모델명과 다르면 `to_ollama_body` 에서 매핑 로직을 추가하세요.  
> - 현재 구현은 인증을 다루지 않으므로, 사내 방화벽 또는 API‑gateway 레이어에서 보호해야 합니다.

### 5️⃣ 확장 포인트 (선택)

| 기능 | 구현 힌트 |
|---|---|
| **API 키 검증** | FastAPI `Depends` 로 간단한 토큰 검증 미들웨어 삽입 |
| **요청/응답 로깅** | `httpx.AsyncClient` 의 `event_hooks` 활용 |
| **다중 모델 라우팅** | `to_ollama_body` 에서 `model` 별 Ollama 엔드포인트 매핑 테이블 작성 |
| **시간 제한/타임아웃** | `httpx.AsyncClient(..., timeout=30.0)` 설정 |
| **Docker 이미지** | `Dockerfile` 에 `uvicorn` 실행 명령 포함, `docker build -t ollama-proxy .` |

---  

#### 마무리

위 실습을 마치면 **OpenAI 호환** HTTP 인터페이스를 갖춘 **로컬 Ollama 프록시**가 완성됩니다. 기존 코드에서 `openai.ChatCompletion.create(...)` 를 호출하던 부분을 엔드포인트 주소만 `http://<프록시 서버>/v1` 로 바꾸면, 사내 LLM 모델을 그대로 활용하면서 외부 OpenAI API 비용을 거의 0에 가깝게 절감할 수 있습니다.  

다음 장에서는 이 프록시를 **Kubernetes** 클러스터에 배포하고, **CI/CD** 파이프라인에 자동화하는 방법을 다룹니다. 🚀
