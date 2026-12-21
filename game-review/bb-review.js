// 검의 문장: 찍은 화면을 제미나이(아트 디렉터 역할)에게 보여 주고 고칠 점만 받아요. 키는 시크릿에서만 읽어요. (새 파일)
const fs = require('fs'), path = require('path');
const dir = path.join(__dirname, 'out-bb'); const files = fs.readdirSync(dir).filter(f => f.endsWith('.png')).sort();
const pick = ['title', 'select', 'battle-start', 'awaken-3', 'awaken-6', 'move'].map(k => files.find(f => f.includes(k))).filter(Boolean);
const extra = files.filter(f => /len[45]/.test(f)).slice(0, 3); const imgs = [...new Set(pick.concat(extra))].slice(0, 9);
const prompt = `너는 상용 픽셀아트 모바일 게임의 아트 디렉터야. 첨부 화면은 '검의 문장'(중세 판타지 도트 턴제 블록 퍼즐 배틀, 같은 색 룬을 이으면 영웅이 스킬을 씀, 4칸 궁극기 컷인, 5칸 각성 연출) 실제 플레이 캡처야.
맡은 것: 그래픽 퀄리티, 캐릭터·적 도트, 배경, UI 배치, 글씨 가독성, 스킬 이펙트가 웅장하고 사람이 만든 상용 게임처럼 보이는지.
맡지 않는 것: 코드, 밸런스 숫자, 수익화.
칭찬 빼고 고칠 것만, 효과 큰 순서로 최대 8개. 한 줄 형식: 번호. 어느 화면 | 무엇이 문제 | 어떻게 고칠지(색 코드·픽셀 크기·타이밍 숫자) | 난이도. 한국어로.
첨부 순서: ${imgs.join(', ')}`;
const cfg = { base: 'https://generativelanguage.googleapis.com/v1beta/openai', keys: [process.env.GEMINI_API_KEY, process.env.GOOGLE_AI_API_KEY].filter(Boolean) };
(async () => {
  const content = [{ type: 'text', text: prompt }].concat(imgs.map(f => ({ type: 'image_url', image_url: { url: 'data:image/png;base64,' + fs.readFileSync(path.join(dir, f)).toString('base64') } })));
  for (const key of cfg.keys) {
    let ids = []; try { const r = await fetch(cfg.base + '/models', { headers: { Authorization: 'Bearer ' + key } }); const j = await r.json(); ids = (j.data || []).map(m => String(m.id).replace(/^models\//, '')); } catch (e) {}
    const ok = m => !/image|tts|customtools|audio|live|embed/.test(m); const pro = ids.filter(m => /^gemini-[\d.]+-pro/.test(m) && ok(m)).sort().reverse().slice(0, 2); const fl = ids.filter(m => /^gemini-[\d.]+-flash(-preview)?$/.test(m) && ok(m)).sort().reverse(); const order = pro.concat(fl, ['gemini-flash-latest', 'gemini-pro-latest']);
    for (const model of [...new Set(order)].slice(0, 7)) for (let a = 0; a < 2; a++) {
      const r = await fetch(cfg.base + '/chat/completions', { method: 'POST', headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + key }, body: JSON.stringify({ model, messages: [{ role: 'user', content }], max_tokens: 3000 }) });
      const j = await r.json().catch(() => ({})); const t = j.choices?.[0]?.message?.content;
      if (t) { fs.writeFileSync(path.join(dir, 'gemini-art-review.md'), `<!-- model: ${model} -->\n` + t); console.log('gemini ok', model); return; }
      console.log(model, 'HTTP', r.status); if (r.status === 429 || r.status === 503) await new Promise(s => setTimeout(s, 15000)); else break;
    }
  }
  console.log('gemini failed');
})();
