// 팩터 결과 교차 검사: Gemini=데이터·편향 점검, NVIDIA=숫자 해석. 판정은 숫자로만. 키는 환경변수에서만.
require('./guard.js')();
const fs = require('fs');
const OUT = (process.argv.includes('--full') ? 'factors-full' : 'factors') + (process.env.Y0 ? '-' + process.env.Y0 + '-' + process.env.Y1 : '');
const F = JSON.parse(fs.readFileSync(`out/${OUT}.json`)), V = JSON.parse(fs.readFileSync(`out/${OUT}-verify.json`));
const PROV = {
  gemini: { base: 'https://generativelanguage.googleapis.com/v1beta/openai', key: [process.env.GEMINI_API_KEY, process.env.GOOGLE_AI_API_KEY], pref: ['gemini-2.5-flash', 'flash-latest', 'flash-lite', 'flash'] },
  nvidia: { base: 'https://integrate.api.nvidia.com/v1', key: [process.env.NVIDIA_API_KEY], pref: ['nemotron-3', 'nemotron', 'llama-3.3-70b', 'qwen'] },
};
async function ask(p, prompt) {
  for (const key of p.key.filter(Boolean)) {
    const h = { Authorization: 'Bearer ' + key, 'Content-Type': 'application/json' };
    let ms = []; try { ms = ((await (await fetch(p.base + '/models', { headers: h })).json()).data || []).map(m => m.id.replace(/^models\//, '')); } catch (e) {}
    console.log(p.base.slice(8, 30), '모델 수', ms.length);
    const c = []; for (const w of p.pref) for (const m of ms) if (m.includes(w) && !/guard|safety|reward|image|audio|embed|vision|tts/.test(m) && !c.includes(m)) c.push(m);
    for (const model of c.slice(0, 6)) for (let a = 0; a < 2; a++) {
      try { const j = await (await fetch(p.base + '/chat/completions', { method: 'POST', headers: h, body: JSON.stringify({ model, messages: [
        { role: 'system', content: '너는 퀀트 백테스트 검사관이다. 맡은 항목만, 한국어로 최대 6줄, 문제마다 심각/보통/사소. 매수 추천 금지.' }, { role: 'user', content: prompt }] }) })).json();
        if (!j.choices) console.log('실패', model, String(j.error?.code || j.status || '').slice(0, 40)); if (j.choices?.[0]?.message?.content) return model + ': ' + j.choices[0].message.content.slice(0, 1400); } catch (e) {}
      await new Promise(r => setTimeout(r, 3000));
    }
  }
  return '(응답 못 받음)';
}
(async () => {
  const sum = { years: F.years.map(y => ({ y: y.year, pick: y.pick, train: y.trainRet, ret: y.ret, hold: y.hold })), verify: V, note: F.note,
    method: '매년 직전 2년 성적으로 28개 팩터 방식 중 1개 고름, 매월 리밸런싱, 10~20종목 동일비중. 유니버스는 note에 적힌 대로', fixedTotals: F.totalFixed, walkTotal: F.totalWalk, holdTotal: F.totalHold };
  const [g, n] = await Promise.all([
    ask(PROV.gemini, '맡은 일: 데이터와 편향만 점검(생존 편향, 데이터 오류, 표본 크기). 숫자 해석은 하지 마라.\n' + JSON.stringify(sum)),
    ask(PROV.nvidia, '맡은 일: 숫자 해석만(과적합, 우연일 가능성, 해마다 방식이 바뀌는 문제). 데이터 출처는 따지지 마라.\n' + JSON.stringify(sum)),
  ]);
  const md = ['# 팩터 결과 교차 검사', '', '## Gemini (데이터·편향)', g, '', '## NVIDIA (숫자 해석)', n].join('\n');
  fs.writeFileSync(`out/${OUT}-review.md`, md); console.log(md);
})();
