// AI마다 맡은 부분만 개선 의견을 받아요. 키는 Actions 시크릿에서만 읽고 출력·저장하지 않아요.
const fs = require('fs'), path = require('path');
const out = path.join(__dirname, 'out'); fs.mkdirSync(out, { recursive: true });
const GAMES = [
  { id: 'macaron-sort', name: '마카롱 정리', desc: '병 속 색깔 마카롱을 같은 색끼리 한 병에 모으는 정렬 퍼즐. 병당 4칸, 레벨 4개마다 색 하나씩 3→10개, 막히면 바로 「빈 병 +1」 안내, 빈 병 2개. 보상형 광고: 빈 병 +1(레벨당 1번), 되돌리기 3번 소진 후 충전.', bot: '60레벨 모두 풀이 가능 확인. 생각 없이 두는 봇 성공률: 레벨5 73%, 12레벨 53%, 16레벨 5%, 빈 병 하나 더 있으면 16레벨 98%, 30레벨 73%.' },
  { id: 'color-train', name: '색깔 기차', desc: '12x12 도트 그림(딸기·하트·고양이 등 8종) 둘레 선로로 색깔 기차를 보내 같은 색 칸을 하나씩 실어 감. 기차마다 실을 칸 수가 정해져 있고 다 못 실으면 대기칸(4~5칸)으로 돌아옴. 대기칸 넘치면 짐. 6레벨부터 배경 하늘색 채움, 4레벨부터 테두리, 12레벨부터 2겹 테두리. 보상형 광고: 대기칸 +1, 졌을 때 칸 2개 더.', bot: '생각하는 봇 32레벨 전부 클리어(레벨당 20~170초). 아무렇게나 누르는 봇은 1~5레벨 거의 100%, 6레벨 35%, 11레벨 이후 대부분 0~10%, 평균 33%.' },
  { id: 'tteok-tower', name: '떡탑 쌓기', desc: '좌우로 움직이는 떡을 눌러 떨어뜨려 쌓는 한 손가락 타이밍 게임. 어긋난 만큼 잘림, 5px 안이면 딱 맞음(콤보), 3콤보마다 폭 12 넓어짐. 속도 130→340. 떡 5종(백설기·쑥·딸기·호박·팥시루떡). 보상형 광고: 게임 오버 때 이어 쌓기 1번.', bot: '타이밍 오차 봇(2판): 잘하는 사람 중간 98층(88초/판), 보통 43층(47초), 처음 하는 사람 27층(34초). 속도 105→320, 딱 맞음 7px, 4콤보마다 폭 10. 10층마다 새 떡(6종), 오늘의 목표 3개.' },
];
const COMMON = `[같이 일하는 규칙]
- 이 게임은 토스 앱 안 미니게임(앱인토스)용, 폰 세로 화면, 한국 사용자, 광고는 보상형만.
- 너는 맡은 영역만 말해. 다른 영역(아래 '맡지 않는 것')은 절대 말하지 마. 다른 AI가 맡고 있어.
- 칭찬·요약 빼고, 고칠 것만. 게임당 최대 6개, 효과 큰 순서.
- 형식(줄마다): 번호. 무엇을 | 왜(사용자가 느끼는 문제) | 어떻게(구체적인 숫자·색 코드·코드 위치) | 난이도(쉬움/보통/어려움)
- 확신 없는 건 쓰지 마. 앱인토스 API 이름을 지어내지 마.`;
const ROLE = {
  gemini: '너는 게임 아트 디렉터야. 맡은 것: 그래픽 퀄리티, 색, 캐릭터·소품 그림, 화면 구성, 글씨, 연출(움직임·이펙트)이 사람이 만든 상용 게임처럼 보이는지. 맡지 않는 것: 코드 구조, 성능, 밸런스·난이도 숫자, 수익화.',
  chatgpt: '너는 시니어 게임 클라이언트 개발자야. 맡은 것: 코드로 고칠 조작감·타격감(히트스톱, 흔들림, 효과음 타이밍), 애니메이션 부드러움, 성능, 버그, 폰 터치 처리, 앱인토스 웹 게임 연동 준비. 맡지 않는 것: 그림 스타일·색 선택, 레벨 밸런스 숫자, 수익화.',
  nvidia: '너는 게임 디자이너(밸런스·리텐션 담당)야. 맡은 것: 재미 곡선, 난이도, 한 판 길이, 다시 하고 싶게 만드는 장치(일일 목표·기록·수집), 보상형 광고를 누르고 싶게 만드는 타이밍. 맡지 않는 것: 그림·색·연출, 코드.',
};
const P = {
  gemini: { base: 'https://generativelanguage.googleapis.com/v1beta/openai', keys: [process.env.GEMINI_API_KEY, process.env.GOOGLE_AI_API_KEY], pref: [/^gemini-3[\w.-]*pro/, /^gemini-2\.5-pro$/, /^gemini-3[\w.-]*flash/, /^gemini-2\.5-flash$/, /flash-latest/], vision: true },
  chatgpt: { base: 'https://api.openai.com/v1', keys: [process.env.OPENAI_API_KEY, process.env.CHATGPT_API_KEY, process.env.GPT_API_KEY], pref: [/^gpt-5(\.\d+)?$/, /^gpt-5/, /^gpt-4\.1$/, /^gpt-4o$/] },
  nvidia: { base: 'https://integrate.api.nvidia.com/v1', keys: [process.env.NVIDIA_API_KEY], pref: [/nemotron.*super/, /llama-3\.3-70b-instruct/, /qwen3.*235b/, /deepseek-v3/] },
};
const BAD = /image|tts|audio|embed|live|vision-only|preview-tts|robotics|guard|reward|coder/i;
async function models(cfg, key) {
  try { const r = await fetch(cfg.base + '/models', { headers: { Authorization: 'Bearer ' + key } }); if (r.status === 401 || r.status === 403) return null; const j = await r.json(); return (j.data || []).map(m => String(m.id).replace(/^models\//, '')); } catch (e) { return []; }
}
function order(cfg, ids) { const out = []; for (const re of cfg.pref) for (const id of ids) if (re.test(id.split('/').pop()) && !BAD.test(id) && !out.includes(id)) out.push(id); return out.slice(0, 4); }
async function ask(name, content) {
  const cfg = P[name];
  for (const key of cfg.keys.filter(Boolean)) {
    const ids = await models(cfg, key); if (ids === null) { console.log(name + ': key rejected'); continue; }
    const cands = order(cfg, ids); if (!cands.length) { console.log(name + ': no matching model'); continue; }
    for (const model of cands) for (let a = 0; a < 2; a++) {
      try {
        const r = await fetch(cfg.base + '/chat/completions', { method: 'POST', headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + key }, body: JSON.stringify({ model, messages: [{ role: 'user', content }], max_tokens: 4000 }) });
        const j = await r.json().catch(() => ({}));
        const t = j.choices?.[0]?.message?.content; if (t) return { model, text: t };
        console.log(`${name}/${model}: HTTP ${r.status} ${j.error?.code || ''}`); if (r.status === 429) await new Promise(s => setTimeout(s, 8000));
      } catch (e) { console.log(`${name}/${model}: call failed`); }
    }
  }
  return null;
}
(async () => {
  const sum = [];
  for (const g of GAMES) {
    const head = `${COMMON}\n\n게임: ${g.name}\n설명: ${g.desc}`;
    const tasks = [];
    // 제미나이: 화면만
    const imgs = [1, 2, 3].map(i => path.join(out, `${g.id}-${i}.png`)).filter(f => fs.existsSync(f));
    tasks.push(['gemini', [{ type: 'text', text: `${ROLE.gemini}\n\n${head}\n\n첨부: 실제 크롬에서 찍은 게임 화면 ${imgs.length}장(시작, 몇 번 누른 뒤, 1초 뒤).` }, ...imgs.map(f => ({ type: 'image_url', image_url: { url: 'data:image/png;base64,' + fs.readFileSync(f).toString('base64') } }))]]);
    // 챗GPT: 코드만
    const code = fs.readFileSync(path.join(__dirname, 'games', g.id, 'index.html'), 'utf8');
    tasks.push(['chatgpt', `${ROLE.chatgpt}\n\n${head}\n\n코드(index.html 전체):\n\`\`\`html\n${code}\n\`\`\``]);
    // NVIDIA: 숫자만
    tasks.push(['nvidia', `${ROLE.nvidia}\n\n${head}\n\n봇 플레이 테스트 결과: ${g.bot}`]);
    const res = await Promise.all(tasks.map(([n, c]) => ask(n, c).then(r => [n, r])));
    let md = `# ${g.name} 개선 의견\n`;
    for (const [n, r] of res) { md += `\n## ${n}${r ? ' (' + r.model + ')' : ''}\n\n${r ? r.text : '(실패: 키가 없거나 거절됨)'}\n`; sum.push({ game: g.id, ai: n, ok: !!r, model: r?.model }); }
    fs.writeFileSync(path.join(out, g.id + '.md'), md);
  }
  fs.writeFileSync(path.join(out, 'summary.json'), JSON.stringify(sum, null, 2));
  console.log(JSON.stringify(sum));
})();
