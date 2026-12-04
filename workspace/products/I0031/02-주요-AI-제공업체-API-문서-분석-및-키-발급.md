## 2. 주요 AI 제공업체 API 문서 분석 및 키 발급

대시보드를 만들기 전, 우리가 싸워야 할 전장을 파악해야 한다. OpenAI와 Anthropic(Claude)의 과금 체계는 다르다. 요금 구조를 정확히 모르면 대시보드를 만들어도 허점이 생긴다. 이번 장에서는 두 플랫폼의 요금 체계 분석, API 키 발급, 그리고 비용 조회 시 반드시 부딪히는 Rate Limit(요청 제한) 방어 전략을 실전 코드로 다룬다.

---

### 1. OpenAI API 요금제 체계 및 크레딧 구조 완벽 이해

OpenAI는 후불제(Pay-as-you-go)와 선불제(Prepaid)를 혼용한다. 비용 폭탄을 막으려면 이 구조를 명확히 알아야 한다.

*   **토큰(Token) 기반 과금:** 글자 수가 아니라 토큰 단위로 과금된다. 입력(Prompt) 토큰과 출력(Completion) 토큰의 단가가 다르다 (보통 출력이 더 비쌈).
*   **Tier(등급) 시스템:** API를 사용한 누적 금액과 충전 금액에 따라 Tier 1부터 Tier 5까지 올라간다. 등급이 높을수록 분당 요청 수(RPM)와 분당 토큰 수(TPM) 한도가 늘어난다.
*   **크레딧과 자동 충전:** 선불로 크레딧을 충전해두고 차감하는 방식이다. 여기서 **'Auto-recharge(자동 충전)'** 기능을 켜두면 한도가 초과될 때 자동으로 결제되므로, 비용 폭탄 방지를 위해 반드시 한도 설정을 걸어둬야 한다.

#### [실전 체크리스트] OpenAI 비용 통제 설정
1. OpenAI 플랫폼(platform.openai.com) 접속
2. **Settings > Billing > Limits** 이동
3. **Hard limit(하드 한도):** 절대 넘지 못할 월 최대 금액 설정 (예: $50)
4. **Soft limit(소프트 한도):** 이 금액을 넘으면 이메일 알림을 받을 금액 설정 (예: $40)

---

### 2. Anthropic(Claude) API 사용량 조회 엔드포인트 파악

Anthropic은 OpenAI와 달리, API 상에서 현재 사용중인 비용이나 잔액을 직접 조회할 수 있는 공식적인 'Billing API 엔드포인트'를 제공하지 않는다. 

대신, **Usage API** 혹은 헤더 응답을 통해 토큰 사용량을 파악하고, 정확한 비용은 **Anthropic Console 대시보드**의 Billing 탭에서 확인해야 한다. 통합 대시보드를 만들 때는 각 요청(Request) 시 반환되는 응답 헤더를 파싱하는 방식을 쓴다.

*   **응답 헤더 활용:** Anthropic API 호출 시 반환되는 헤더에서 사용된 토큰(`anthropic-ratelimit-requests-remaining` 등)을 추정하여 자체 DB에 누적하는 방식으로 비용을 계산해야 한다.

---

### 3. 각 플랫폼별 API Key 발급 및 보안 관리 모범 사례

API 키가 유출되면 하루 아침에 수천 달러가 청구될 수 있다. 다음 원칙을 반드시 지킨다.

#### 단계별 API Key 발급
*   **OpenAI:** API Keys 메뉴 -> `+ Create new secret key` -> 프로젝트 선택 후 생성 (생성 즉시 복사해 둘 것. 다시 볼 수 없음)
*   **Anthropic:** Console > API Keys -> `Create Key`

#### 보안 관리 모범 사례 (코드 절대 노출 금지)
1. 소스 코드(`git`)에 키를 하드코딩하지 않는다.
2. 환경 변수(`.env`) 파일을 사용한다.
3. 서버사이드(Node.js, Python 등)에서만 호출하고, 프론트엔드(React, Vue 등 브라우저)에서 직접 API를 호출하지 않는다.

**[복붙해서 쓰는 .env 템플릿]**
```env
# .env 파일 예시 (절대 깃허브에 업로드하지 말 것)
OPENAI_API_KEY=sk-proj-xxxxxxxxxxxxxxxxxxxxxxxx
ANTHROPIC_API_KEY=sk-ant-api03-xxxxxxxxxxxxxxxxxxxx
ALERT_WEBHOOK_URL=https://hooks.slack.com/services/T00/B00/XXXX
```

---

### 4. 비용 조회 및 모니터링 시 발생하는 Rate Limit 예외 처리 전략

대시보드가 비용을 실시간으로 가져오거나, 여러 LLM을 자동 호출할 때 가장 먼저 만나는 벽이 바로 **Rate Limit(429 Too Many Requests 에러)**이다. 대시보드가 멈추지 않으려면 재시도(Retry) 로직과 지수 백오프(Exponential Backoff)를 구현해야 한다.

#### 실전 예외 처리 패턴 (Python 예시)

아래 코드를 복사해서 API 호출 모듈의 기본 뼈대로 사용하라.

```python
import time
import openai
from openai import OpenAI

client = OpenAI(api_key="your_api_key")

def safe_openai_call(prompt, max_retries=3, initial_delay=2):
    """
    Rate Limit(429) 발생 시 지수 백오프로 재시도하는 함수
    """
    delay = initial_delay
    for attempt in range(max_retries):
        try:
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}]
            )
            return response
            
        except openai.RateLimitError as e:
            if attempt == max_retries - 1:
                print(f"[오류] Rate Limit 초과. 최대 재시도 횟수 도달: {e}")
                raise e
            
            print(f"[경고] Rate Limit 감지. {delay초} 대기 후 재시도 중... ({attempt + 1}/{max_retries})")
            time.sleep(delay)
            delay *= 2  # 대기 시간을 2배씩 늘림 (Exponential Backoff)
            
        except openai.APIError as e:
            print(f"[오류] OpenAI API 오류 발생: {e}")
            raise e

# 사용 예시
# result = safe_openai_call("비용 절감 대시보드 구축 중입니다.")
```

#### 핵심 요약
* OpenAI는 Hard Limit 설정을 통해 물리적인 지출 상한선을 걸어라.
* Anthropic은 별도의 비용 조회 API가 없으므로 헤더 기반 토큰 로깅 및 콘솔 모니터링을 병행하라.
* API 호출 시 Rate Limit 예외 처리를 필수로 넣어야 대시보드가 에러로 다운되지 않는다.
