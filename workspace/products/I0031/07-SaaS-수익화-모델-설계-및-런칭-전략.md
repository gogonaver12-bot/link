## 7. SaaS 수익화 모델 설계 및 런칭 전략

우리가 만든 멀티 LLM 비용 관리 대시보드는 개발자와 스타트업 CTO의 실질적인 고통(비용 폭탄)을 해결한다. 고통이 큰 만큼 지갑을 열게 만드는 것은 쉽다. 이 장에서는 이 도구를 혼자서도 3일 안에 팔 수 있는 SaaS로 만드는 현실적인 방법을 다룬다.

---

### 1. 구독 티어(Tier) 가격 책정: 직관적이고 잔인하게

개발자 대상 SaaS의 핵심은 ‘복잡한 계산 금지’다. 기능 나열식이 아니라, ‘관리하는 API 호출량’과 ‘팀 규모’로 가격을 쪼개야 한다.

*   **Free (개인용 - $0/월)**
    *   타겟: 1인 개발자, 사이드 프로젝트
    *   제한: API 키 2개 등록 가능, 최근 7일간의 사용량 데이터만 보관, 일일 예산 알림 1개.
    *   목적: 바이럴 및 입소문 유도.
*   **Pro (프로용 - $19/월)**
    *   타겟: 헤비 1인 개발자, 인디 해커
    *   제한: API 키 무제한, 데이터 무기한 보관, 실시간 예산 초과 차단(Kill-switch) 기능, 슬랙 웹훅 연동.
    *   목적: 확실한 실무 효용 제공. 개발자 커피값 수준으로 결제 장벽 제거.
*   **Team (팀용 - $79/월부터)**
    *   타겟: 3인 이상의 스타트업 CTO 및 개발팀
    *   제한: 팀원 5명 포함(추가 인원당 $10/월), 역할 기반 접근 제어(RBAC), 부서별 예산 분할 관리, CSV 리포트 내보내기.
    *   목적: 회사 법인카드로 결제하는 B2B 매출 확보.

---

### 2. Stripe 결제 모듈 연동 (실전 코드 구현)

결제는 복잡하면 이탈률만 높아진다. Stripe Checkout을 이용해 가장 빠르게 구독 모델을 붙인다.

#### ① 의존성 설치
```bash
npm install stripe @stripe/stripe-js
```

#### ② 환경 변수 설정 (`.env.local`)
```env
STRIPE_SECRET_KEY=sk_test_...
NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY=pk_test_...
STRIPE_PRO_PRICE_ID=price_1Nx...
```

#### ③ Next.js API Route: 결제 세션 생성 (`app/api/checkout/route.js`)
```javascript
import { NextResponse } from 'next/server';
import Stripe from 'stripe';

const stripe = new Stripe(process.env.STRIPE_SECRET_KEY);

export async function POST(req) {
  try {
    const { priceId, userId } = await req.json();

    const session = await stripe.checkout.sessions.create({
      payment_method_types: ['card'],
      line_items: [{ price: priceId, quantity: 1 }],
      mode: 'subscription',
      success_url: `${process.env.NEXT_PUBLIC_BASE_URL}/dashboard?success=true`,
      cancel_url: `${process.env.NEXT_PUBLIC_BASE_URL}/pricing?canceled=true`,
      metadata: { userId },
    });

    return NextResponse.json({ url: session.url });
  } catch (error) {
    return NextResponse.json({ error: error.message }, { status: 500 });
  }
}
```

#### ④ 프론트엔드 연동 버튼
```javascript
const handleUpgrade = async (priceId) => {
  const res = await fetch('/api/checkout', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ priceId, userId: 'user_123' }),
  });
  const data = await res.json();
  if (data.url) window.location.href = data.url;
};
```

---

### 3. 제품 런칭 플레이북 (Product Hunt & 개발자 커뮤니티)

개발자 제품은 '완벽한 마케팅'보다 '솔직한 문제 해결 과정 공유'가 더 먹힌다.

#### A. 국내 런칭: 디스콰이엇, 긱뉴스, 인프런 커뮤니티
*   **전략:** "API 비용이 너무 많이 나와서 직접 만든 대시보드 공유합니다"라는 메인 카피를 쓴다. 영업용 멘트는 즉시 거른다.
*   **공유 내용:** 개발 동기, 시행착오(예: OpenAI 스트리밍 응답 파싱의 어려움), 무료로 쓸 수 있는 방법.

#### B. 글로벌 런칭: Product Hunt
*   **런칭 타이밍:** 미국 서부 시간 기준 화요일 또는 수요일 오전 00:01 (PDT).
*   **Maker Comment 템플릿 (복붙용):**
    > "Hi Product Hunt! I'm [이름], a developer. Last month, my OpenAI + Claude API bill hit $400 by accident due to a runaway recursive loop. I built [SaaS명] because I couldn't find a lightweight tool to set hard caps across multiple LLM providers. It alerts you via Slack before you burn your budget. Would love your feedback!"

---

### 4. 초기 유저 피드백 수집 및 SaaS 고도화 엑싯 체크리스트

런칭 직후 일주일이 제품의 생사를 결정한다. 아래 체크리스트에 따라 움직여라.

*   [ ] **결제 오류 테스트 완료:** 실제로 카드를 긁어보고 Stripe Webhook이 유저 권한을 정상적으로 `pro`로 바꿔주는지 확인했는가?
*   [ ] **1인 개발자 인터뷰 5건 확보:** 무료 가입자 중 이탈한 사람 3명, Pro 결제한 사람 2명에게 이메일을 보내 "왜 쓰는지/왜 안 쓰는지" 물어봤는가?
*   [ ] **핵심 피드백 반영 루프 구축:** 유저가 가장 많이 요구하는 기능(예: "Gemini API도 추가해 주세요")을 로드맵 최상단에 올렸는가?

> **실전 조언:** 첫 달부터 수천 달러를 벌겠다는 망상을 버려라. 월 $19짜리 구독자 10명을 모아 첫 달 $190을 만드는 것이, API 비용 폭탄을 막아주는 진짜 실용적인 SaaS의 첫걸음이다.
