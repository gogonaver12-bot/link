// 검의 문장: 찍은 화면을 제미나이(아트 디렉터 역할)에게 보여 주고 고칠 점만 받아요. 키는 시크릿에서만 읽어요. (새 파일)
const fs = require('fs'), path = require('path');
const dir = path.join(__dirname, 'out-bb'); const files = fs.readdirSync(dir).filter(f => f.endsWith('.png')).sort();
const imgs = files.filter(f => /stage[0-9]-[a-z+]+\.png$/.test(f)).filter((f, i) => [0, 3, 6].includes(i)).concat(files.filter(f => /gale-[0-2]/.test(f)).filter((f, i) => [1, 4, 7].includes(i)));

const prompt = `너는 상용 픽셀아트 게임(스팀 판매 수준)의 아트 디렉터야. 첨부는 '검의 문장'(중세 판타지 도트 턴제 배틀)을 실제 크롬에서 찍은 화면이야. 앞 3장은 새로 그린 전투 배경(어두운 숲, 버려진 성, 화산 요새), 뒤 3장은 새로 그린 바람 검사 영웅 '게일'(초록 머리, 검)이 기술을 쓰는 장면(마지막은 각성 컷인일 수 있음).\n맡은 것: 배경 3장의 구도·깊이·빛·색·디테일이 사람이 그린 상용 도트 배경처럼 보이는지, 캐릭터가 배경 위에서 잘 읽히는지. 게일이 다른 영웅들(제미나이 원화 기반 고밀도 도트)과 같은 수준으로 보이는지.\n맡지 않는 것: 코드, 밸런스, UI 글자, 스킬 이펙트, 몬스터.\n칭찬 빼고 고칠 것만, 효과 큰 순서로 최대 10개. 한 줄: 번호. 대상 | 문제 | 고칠 방법(어디를 몇 픽셀, 어떤 색 코드) | 심각도(상/중/하). 한국어로.\n첨부 순서: ${imgs.join(', ')}`;
const cfg = { base: 'https://generativelanguage.googleapis.com/v1beta/openai', keys: [process.env.GEMINI_API_KEY, process.env.GOOGLE_AI_API_KEY].filter(Boolean) };
(async () => {
  const content = [{ type: 'text', text: prompt }].concat(imgs.map(f => ({ type: 'image_url', image_url: { url: 'data:image/png;base64,' + fs.readFileSync(path.join(dir, f)).toString('base64') } })));
  for (const key of cfg.keys) {
    let ids = []; try { const r = await fetch(cfg.base + '/models', { headers: { Authorization: 'Bearer ' + key } }); const j = await r.json(); ids = (j.data || []).map(m => String(m.id).replace(/^models\//, '')); } catch (e) {}
    const ok = m => !/image|tts|customtools|audio|live|embed/.test(m); const pro = ids.filter(m => /^gemini-[\d.]+-pro/.test(m) && ok(m)).sort().reverse().slice(0, 2); const fl = ids.filter(m => /^gemini-[\d.]+-flash(-preview)?$/.test(m) && ok(m)).sort().reverse(); const order = pro.concat(fl, ['gemini-flash-latest', 'gemini-pro-latest']);
    for (const model of [...new Set(order)].slice(0, 7)) for (let a = 0; a < 2; a++) {
      const r = await fetch(cfg.base + '/chat/completions', { method: 'POST', headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + key }, body: JSON.stringify({ model, messages: [{ role: 'user', content }], max_tokens: 12000 }) });
      const j = await r.json().catch(() => ({})); const t = j.choices?.[0]?.message?.content;
      if (t) { fs.writeFileSync(path.join(dir, 'gemini-art-review.md'), `<!-- model: ${model} -->\n` + t); console.log('gemini ok', model); return; }
      console.log(model, 'HTTP', r.status); if (r.status === 429 || r.status === 503) await new Promise(s => setTimeout(s, 15000)); else break;
    }
  }
  console.log('gemini failed');
})();
