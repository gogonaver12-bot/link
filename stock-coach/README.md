# stock-coach — 차트·수급·뉴스 판단 계산기 (진짜 주문 기능 없음)
- `engine.js` 전문가 규칙 점수(오닐·미너비니·와인스타인·와이코프·수급·뉴스), 몬테카를로 5만 번, 학습/검증 백테스트, 가상 장부
- `fetch.js` 네이버 금융 공개 페이지: 일별 시세, 외국인·기관 순매매 수량, 종목 뉴스 제목 (키 불필요)
- `daily.js` 평일 계산 → `out/report.md`, 기준 넘을 때만 `out/alert.txt`
- `backtest2y.js` 2년 걷기 전진 + 스스로 고치기(학습 70%/검증 30%) → `out/backtest2y.md`
- `guard.js` 실행 잠금: 저장소 주인의 Actions에서만 동작
- 규칙: `RULES.md`, 여러 AI 피드백 구조: `AI-REVIEW.md`
숫자는 확률이지 확정이 아님. 투자 결정은 본인 몫, 손실 가능.
