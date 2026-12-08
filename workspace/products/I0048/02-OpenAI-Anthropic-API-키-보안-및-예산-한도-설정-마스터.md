## 2. OpenAI & Anthropic API 키 보안 및 예산 한도 설정 마스터

AI를 세무 업무에 도입한 사무소들이 가장 먼저 마주하는 공포는 기능 구현의 실패가 아니라 '어느 날 갑자기 날아온 수천 달러의 API 청구서'다. 직원 한 명이 반복문 로직을 잘못 짜거나, 대용량 클라이언트 재무제표를 무심코 통째로 업로드해 수십 번 연산이 돌면 하룻밤 사이 수백 달러가 순식간에 사라진다.

이 장에서는 세무사무소의 계좌를 보호하기 위해 API 키를 안전하게 숨기고, 예산 한도를 걸어 잠그며, 직원들의 무분별한 사용을 통제하는 실전 설정을 다룬다. 복사해서 바로 쓸 수 있는 템플릿과 설정 값만 제공한다.

---

### 1. API 키 유출 방지: .env 설정 템플릿

API 키는 소스 코드 내에 하드코딩해서는 절대 안 된다. 특히 깃허브(GitHub) 같은 곳에 코드가 공개되거나, 직원 교육용으로 파일을 공유할 때 키가 노출되면 전 세계 해커들의 타겟이 된다. 키 관리는 무조건 환경 변수 파일(`.env`) 하나로 격리해야 한다.

#### 단계별 설정 방법

1. 프로젝트 루트 디렉토리에 `.env` 파일을 생성한다.
2. 아래 템플릿을 복사해서 붙여넣고 본인의 API 키를 입력한다.
3. `.gitignore` 파일에 `.env`를 반드시 추가하여 버전 관리 시스템에 업로드되지 않도록 막는다.

#### [복붙용] `.env` 템플릿
```env
# OpenAI API Settings
OPENAI_API_KEY="sk-proj-실제당신의오픈에이아이키입력여기에"
OPENAI_ORG_ID="org-당신의조직아이디선택사항"

# Anthropic API Settings
ANTHROPIC_API_KEY="sk-ant-api03-실제당신의앤트로픽키입력여기에"

# Budget Control Limits (USD)
DAILY_BUDGET_LIMIT=50.00
MONTHLY_BUDGET_LIMIT=1000.00
ALERT_EMAIL="admin@yourcpafirm.com"
```

#### [복붙용] `.gitignore` 설정
```text
# OS generated files
.DS_Store
Thumbs.db

# Environment variables
.env
*.env
```

---

### 2. 예산 초과 자동 차단 및 슬랙/이메일 알람 설정 스크립트

OpenAI와 Anthropic 대시보드 자체에서도 예산 경고(Usage Limit)를 설정할 수 있지만, 반영이 수 시간씩 늦어 실시간 폭탄 방어에는 한계가 있다. API를 호출하는 파이썬(Python) 백엔드 단에서 일일 누적 사용량을 체크하고, 한도 초과 시 즉시 프로세스를 중단시키며 관리자에게 알리는 방어 스크립트를 상시 구동해야 한다.

아래 코드는 API 호출 직전에 비용을 계산하고 한도를 검사하는 실전 미들웨어 모듈이다.

#### [복붙용] `cost_guard.py` (예산 통제 모듈)
```python
import os
import sys
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

# 설정된 예산 한도 불러오기
DAILY_LIMIT = float(os.getenv("DAILY_BUDGET_LIMIT", 50.00))
# 실제 운영 시 DB나 Redis에 일일 누적 비용을 저장해야 합니다.
# 여기서는 간단히 로컬 파일(current_spend.txt)을 예시로 씁니다.
SPEND_FILE = "current_spend.txt"

def get_current_daily_spend():
    if not os.path.exists(SPEND_FILE):
        return 0.0
    with open(SPEND_FILE, "r") as f:
        data = f.read().strip().split(",")
        if len(data) != 2:
            return 0.0
        date_str, amount = data
        if date_str != datetime.now().strftime("%Y-%m-%d"):
            # 날짜가 바뀌었으면 초기화
            return 0.0
        return float(amount)

def add_spend(cost: float):
    today = datetime.now().strftime("%Y-%m-%d")
    current = get_current_daily_spend()
    new_total = current + cost
    with open(SPEND_FILE, "w") as f:
        f.write(f"{today},{new_total}")

def check_budget_before_call(estimated_cost: float = 0.05):
    current = get_current_daily_spend()
    if current + estimated_cost > DAILY_LIMIT:
        print(f"[CRITICAL] 일일 예산 한도 초과! (현재: ${current:.2f} / 한도: ${DAILY_LIMIT:.2f})")
        print("API 호출을 강제 중단합니다. 관리자에게 문의하세요.")
        # 이 부분에 슬랙(Slack) 웹훅이나 이메일 발송 함수를 연동합니다.
        sys.exit(1)
    return True

# 사용 예시
if __name__ == "__main__":
    try:
        check_budget_before_call(0.10)
        print("예산 범위 내입니다. API를 호출합니다.")
        # API 호출 성공 가정 후 비용 누적
        add_spend(0.10)
    except SystemExit:
        pass
```

---

### 3. 직원별 프롬프트 테스트 제한 및 권한 분리 가이드

세무사무소 직원이 연구나 테스트 목적으로 최신 대형 모델(GPT-4o, Claude 3.5 Sonnet 등)을 무제한 쓰게 두면 비용이 감당되지 않는다. 특히 프롬프트 엔지니어링 테스트는 토큰 소모가 매우 크다. 이를 막기 위해 **역할 기반 접근 제어(RBAC)** 구조를 적용해야 한다.

#### 부서별/직급별 API 모델 등급 분리 기준표

| 대상 그룹 | 허용 모델 | 토큰당 최대 허용치 | 용도 | 비고 |
| :--- | :--- | :--- | :--- | :--- |
| **대표 및 파트너** | GPT-4o, Claude 3.5 Sonnet | 제한 없음 | 최종 검토, 복잡한 세무 자문 검토 | 예산 알람만 수신 |
| **시니어 세무사** | GPT-4o-mini, Claude 3.5 Haiku | 월 $200 한도 | 세무 조정서 초안 검토, 판례 분석 | 고성능 모델 사용 시 승인 필요 |
| **주니어/행정 직원** | GPT-4o-mini (단일 모델 고정) | 월 $50 한도 | 단순 문서 분류, 영수증 텍스트 추출 | 프롬프트 자유 입력 금지 (정형화된 폼만 사용) |

#### 구현 가이드: 주니어 직원용 제한 UI 구축 원칙

1. **자유 프롬프트 입력창 차단**: 직원이 직접 챗봇 대화창에 글을 치게 두지 말고, "영수증 업로드 후 [분류 실행] 버튼 클릭", "급여 대장 엑셀 업로드 후 [검증 실행] 버튼 클릭"과 같이 사전에 정의된 백엔드 로직만 실행되도록 제한한다.
2. **시스템 프롬프트 고정**: 사용자가 시스템 프롬프트를 임의로 수정하여 토큰을 낭비하거나 엉뚱한 답변을 유도하는 것을 방지하기 위해, 모든 프롬프트의 뼈대는 코드로 고정(`System Message Locked`)한다.

---

### [현장 체크리스트] 2장 마스터 점검표

- [ ] 프로젝트 폴더에 `.env` 파일이 생성되었으며, 실제 API 키가 정상 입력되었는가?
- [ ] `.gitignore`에 `.env` 파일이 추가되어 외부 유출 가능성이 원천 차단되었는가?
- [ ] 파이썬 백엔드 코드에 일일 예산 초과 시 프로세스를 중단하는 `check_budget_before_call` 로직이 적용되었는가?
- [ ] OpenAI와 Anthropic 공식 대시보드(Billing 설정 페이지)에 하드 리밋(Hard Limit)과 소프트 리밋(Soft Limit, 예: 월 $500 도달 시 알람)이 각각 걸려 있는가?
- [ ] 주니어 직원들이 사용하는 내부 툴에 고비용 모델(GPT-4o 등) 접근 권한이 차단되고 저비용 모델로 고정되었는가?
