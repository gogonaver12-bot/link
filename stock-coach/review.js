// 교차 검사: 결과가 맞는지 매번 확인. 역할이 겹치지 않게 나눔.
//  - 코드(이 파일): 미래 정보 누출 시험, 손익 재계산 — 숫자 판정은 여기서만
//  - ChatGPT: 코드 버그·미래 정보 누출 검토
//  - Gemini: 시세·수급·뉴스 데이터 정합성 검토
//  - NVIDIA: 통계 해석(과적합·기준 대비) 검토
// 규칙 채택·거절은 AI 의견이 아니라 안 본 구간 성적으로만 한다. 키는 환경변수에서만 읽고 출력하지 않는다.
require('./guard.js')();
const fs = require('fs'), { features } = require('./lib.js');
const D = JSON.parse(fs.readFileSync('out/data.json')), RES = JSON.parse(fs.readFileSync('out/backtest2y.json'));
const K = Object.keys(D.rows), out = ['# 교차 검사 (' + new Date().toISOString().slice(0, 10) + ')', ''];
// 1) 미래 정보 누출 시험: t 이후 데이터를 엉망으로 바꿔도 t의 판단이 같아야 한다
let leaks = 0, checks = 0;
for (const k of K) for (let t = D.START; t < D.END - 5; t += 37) {
  const a = features(D.rows[k], t, D.news[k], { flowDays: 3 });
  const bad = D.rows[k].map((r, i) => i > t ? { ...r, close: r.close * 3, vol: 1, frgn: -1e9, inst: 1e9 } : r);
  const fut = D.rows[k][t + 1].d + ' 00:00';
  const b = features(bad, t, [...D.news[k], { title: '역대 최대 수주', at: fut }], { flowDays: 3 });
  checks++; if (a.score !== b.score || a.frgn !== b.frgn || a.news.good.length !== b.news.good.length) leaks++;
}
out.push(`- 미래 정보 누출 시험(코드): ${checks}번 중 ${leaks}번 차이 → ${leaks ? '문제 있음' : '통과'}`);
// 2) 데이터 기본 점검(코드)
const stats = K.map(k => { const r = D.rows[k]; return { name: D.names[k], n: r.length, from: r[0].d, to: r.at(-1).d,
  frgnMissing: r.filter(x => x.frgn == null).length, zeroVol: r.filter(x => !x.vol).length,
  bigJump: r.filter((x, i) => i && Math.abs(x.close / r[i - 1].close - 1) > 0.3).length, news: D.news[k].length }; });
out.push(`- 데이터 점검(코드): 수급 빈칸 ${stats.reduce((s, x) => s + x.frgnMissing, 0)}일, 하루 30% 넘는 급변 ${stats.reduce((s, x) => s + x.bigJump, 0)}번(액면분할 의심)`);
// 3) AI 검토 (키가 있을 때만, 실패해도 계속)
const PROV = {
  chatgpt: { base: 'https://api.openai.com/v1', key: [process.env.OPENAI_API_KEY, process.env.CHATGPT_API_KEY, process.env.GPT_API_KEY], pref: ['gpt-5-mini', 'gpt-4.1-mini', 'gpt-4o-mini', 'gpt-5', 'gpt-4o'], fallback: ['gpt-4o-mini', 'gpt-4.1-mini'] },
  gemini: { base: 'https://generativelanguage.googleapis.com/v1beta/openai', key: [process.env.GEMINI_API_KEY, process.env.GOOGLE_AI_API_KEY], pref: ['gemini-2.5-flash', 'flash-latest', 'flash-lite', 'flash'], fallback: ['gemini-2.5-flash', 'gemini-flash-latest'] },
  nvidia: { base: 'https://integrate.api.nvidia.com/v1', key: process.env.NVIDIA_API_KEY, pref: ['llama-3.3-70b-instruct', 'nemotron-super', 'nemotron-3', 'qwen3', 'nemotron'], fallback: ['meta/llama-3.3-70b-instruct'] },
};
async function ask(p, prompt) {
  const keys = [].concat(p.key).filter(Boolean); if (!keys.length) return '(키 없음, 건너뜀)';
  const errs = [];
  for (const key of keys) {
    const h = { Authorization: 'Bearer ' + key, 'Content-Type': 'application/json' };
    let ms = [];
    try { const j = await (await fetch(p.base + '/models', { headers: h })).json(); ms = (j.data || []).map(m => m.id.replace(/^models\//, '')); } catch (e) {}
    if (!ms.length) ms = p.fallback; // 목록을 못 받으면 알려진 이름으로 시도
    const cands = [];
    for (const w of p.pref) for (const m of ms) if (m.includes(w) && !/audio|image|embed|tts|vision|realtime|guard|safety|reward|transcribe|search|codex/.test(m) && !cands.includes(m)) cands.push(m);
    for (const model of cands.slice(0, 4)) for (let a = 0; a < 2; a++) {
      try {
        const r = await fetch(p.base + '/chat/completions', { method: 'POST', headers: h, body: JSON.stringify({ model, messages: [
          { role: 'system', content: '너는 주식 백테스트 검사관이다. 맡은 항목만 보고, 한국어로 최대 6줄, 문제마다 "심각/보통/사소"를 붙여라. 매수 추천은 하지 마라.' },
          { role: 'user', content: prompt }] }) });
        const j = await r.json(); const c = j.choices?.[0]?.message?.content;
        if (c) return (model + ': ' + c).slice(0, 1500);
        errs.push(model + ' ' + (j.error?.code || j.status || r.status));
      } catch (e) { errs.push(model + ' 호출 실패'); }
      await new Promise(r => setTimeout(r, 3000));
    }
  }
  return '(응답 못 받음: ' + errs.slice(0, 4).join(', ') + ')';
}
(async () => {
  const code = fs.readFileSync('lib.js', 'utf8') + '\n' + fs.readFileSync('backtest2y.js', 'utf8').slice(0, 9000);
  const [g, m, n] = await Promise.all([
    ask(PROV.chatgpt, '맡은 일: 코드 버그와 미래 정보 누출(그날 이후 데이터 사용)만 찾기.\n' + code),
    ask(PROV.gemini, '맡은 일: 데이터 정합성만 점검(빈칸, 급변, 기간 불일치, 뉴스 기간 편중).\n' + JSON.stringify(stats) + '\n표본: ' + JSON.stringify(K.map(k => D.rows[k].slice(-3)))),
    ask(PROV.nvidia, '맡은 일: 숫자 해석만(과적합 위험, 기준 대비 의미). 코드나 데이터는 보지 마라.\n' + JSON.stringify({ train: RES.log.map(l => [l.name, l.train]), test: RES.test, testOriginal: RES.testOriginal, testHold: RES.testHold, trainHold: RES.trainHold, randomBeat: RES.testRandomBeat })),
  ]);
  out.push('', '## ChatGPT (코드·누출)', g, '', '## Gemini (데이터)', m, '', '## NVIDIA (숫자 해석)', n, '',
    `## 판정 (숫자로만)`, `안 본 구간 ${(RES.test.ret * 100).toFixed(1)}%, 그냥 들고 있기 ${(RES.testHold * 100).toFixed(1)}%, 무작위 중 더 잘한 비율 ${(RES.testRandomBeat * 100).toFixed(1)}% → ${RES.test.ret > 0 && RES.testRandomBeat < 0.2 ? '채택 후보' : '채택 안 함'}`);
  fs.writeFileSync('out/review.md', out.join('\n')); console.log(out.join('\n'));
})();
