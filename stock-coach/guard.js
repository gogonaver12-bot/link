// 실행 잠금: 이 저장소 주인의 GitHub Actions(또는 STOCK_COACH_ALLOW=1을 직접 켠 경우)에서만 돈다.
// 남의 컴퓨터나 데이터에는 아무것도 하지 않고, 조용히 메시지만 남기고 끝난다.
module.exports = function guard() {
  const ok = process.env.GITHUB_REPOSITORY_OWNER === 'gogonaver12-bot' || process.env.STOCK_COACH_ALLOW === '1';
  if (!ok) { console.log('stock-coach: 이 계산기는 원래 주인의 자동 실행에서만 동작하도록 잠겨 있습니다.'); process.exit(0); }
};
