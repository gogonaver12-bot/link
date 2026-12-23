// ARCA 3D: 화면을 제미나이(3D 아트 디렉터)에게 보여 주고 고칠 점만 받아요. 키는 시크릿에서만 읽어요.
const fs = require('fs'), path = require('path');
const dir = path.join(__dirname, 'out-fantasy'); const files = fs.readdirSync(dir).filter(f => f.endsWith('.png')).sort();
const want = ['pc-01-title','pc-02-room1','pc-05-fight2','pc-08-fight5','pc-13-boss2','pc-16-boss5','pc-20-boss9','mobile-05-fight2','mobile-15-boss3'];
const imgs = want.map(k => files.find(f => f.startsWith(k))).filter(Boolean).slice(0, 9);
const log = fs.existsSync(path.join(dir, 'log.txt')) ? fs.readFileSync(path.join(dir, 'log.txt'), 'utf8') : '';
const prompt = `너는 AAA 스튜디오의 아트 디렉터 겸 전투 디자이너야. 기준은 Hades·Death's Door·Shape of Dreams 같은 스팀 상위 판매 쿼터뷰 3D 액션 로그라이트. 첨부는 웹(three.js)으로 만든 오리지널 다크 판타지 액션 로그라이트 '잿빛 맹세' 자동 플레이 캡처야(기사 카엘, 지하묘지·폐허 정원, 해골·고블린 거한·망령, 용암 용광로의 7m 돌 골렘 보스, 애니풍 셀셰이딩).
맡은 것: 화면 품질(조명, 색, 셀셰이딩, 외곽선, 캐릭터 가독성, 이펙트, 하늘·도시 분위기), 카메라 구도, HUD 가독성, 공격 예고 가독성, 타격감 연출, 스팀에서 팔리려면 부족한 점.
맡지 않는 것: 코드 구조, 수익화.
칭찬 빼고 고칠 것만 효과 큰 순서로 최대 10개. 한 줄 형식: 번호. 어느 화면 | 문제 | 구체적 해결(색 코드, 수치, three.js 기법 이름) | 난이도.
기록(FPS·상태): ${log.slice(0, 1500)}
첨부 순서: ${imgs.join(', ')}`;
const cfg = { base: 'https://generativelanguage.googleapis.com/v1beta/openai', keys: [process.env.GEMINI_API_KEY, process.env.GOOGLE_AI_API_KEY].filter(Boolean) };
(async () => {
  const content = [{ type: 'text', text: prompt }].concat(imgs.map(f => ({ type: 'image_url', image_url: { url: 'data:image/png;base64,' + fs.readFileSync(path.join(dir, f)).toString('base64') } })));
  for (const key of cfg.keys) {
    let ids = []; try { const r = await fetch(cfg.base + '/models', { headers: { Authorization: 'Bearer ' + key } }); const j = await r.json(); ids = (j.data || []).map(m => String(m.id).replace(/^models\//, '')); } catch (e) {}
    const ok = m => !/image|tts|customtools|audio|live|embed|lite/.test(m); const pro = ids.filter(m => /^gemini-[\d.]+-pro/.test(m) && ok(m)).sort().reverse().slice(0, 2); const fl = ids.filter(m => /^gemini-[\d.]+-flash(-preview)?$/.test(m) && ok(m)).sort().reverse(); const order = pro.concat(fl, ['gemini-flash-latest', 'gemini-pro-latest']);
    console.log('models tried order', order.slice(0, 7).join(','));
    for (const model of [...new Set(order)].slice(0, 7)) for (let a = 0; a < 2; a++) {
      const r = await fetch(cfg.base + '/chat/completions', { method: 'POST', headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + key }, body: JSON.stringify({ model, messages: [{ role: 'user', content }], max_tokens: 6000 }) });
      const j = await r.json().catch(() => ({})); const t = j.choices?.[0]?.message?.content;
      if (t) { fs.writeFileSync(path.join(dir, 'gemini-art-review.md'), `<!-- model: ${model} -->\n` + t); console.log('gemini ok', model); return; }
      console.log(model, 'HTTP', r.status, JSON.stringify(j).slice(0, 200)); if (r.status === 429 || r.status === 503) await new Promise(s => setTimeout(s, 15000)); else break;
    }
  }
  console.log('gemini failed');
})();
