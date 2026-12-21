// 검의 문장: 제미나이(텍스트 모델)가 도트를 직접 찍게 해요. 결과는 글자 지도(JSON)로 out-pix/에 저장. 키는 시크릿에서만.
const fs = require('fs'), path = require('path');
const spec = JSON.parse(fs.readFileSync(path.join(__dirname, process.argv[2] || 'bb-art-jobs/pix.json'), 'utf8'));
const only = (process.argv[3] || '').split(',').filter(Boolean);
const out = path.join(__dirname, 'out-pix'); fs.mkdirSync(out, { recursive: true });
const KEYS = [process.env.GEMINI_API_KEY, process.env.GOOGLE_AI_API_KEY].filter(Boolean);
const G = 'https://generativelanguage.googleapis.com/v1beta';
const tf = (u, o = {}) => fetch(u, { ...o, signal: AbortSignal.timeout(280000) }).catch(e => ({ ok: false, status: 'timeout', text: async () => '', json: async () => ({}) }));
const sleep = ms => new Promise(r => setTimeout(r, ms)); const log = []; const L = s => { console.log(s); log.push(s); };
(async () => {
  const key = KEYS[0]; const r = await tf(G + '/models?pageSize=1000', { headers: { 'x-goog-api-key': key } }); const j = await r.json();
  const ids = (j.models || []).map(m => m.name.replace('models/', '')).filter(m => /^gemini-[\d.]+-(pro|flash)(-preview)?$/.test(m));
  const order = ids.filter(m => /pro/.test(m)).sort().reverse().concat(ids.filter(m => /flash/.test(m)).sort().reverse()); L('text models: ' + order.join(', '));
  const dead = new Set(); const t0 = Date.now();
  for (const job of spec.jobs) {
    if (only.length && !only.includes(job.id)) continue; if (Date.now() - t0 > 32 * 60000) { L('time up'); break; }
    const prompt = spec.base.replace('{W}', job.w).replace('{H}', job.h).replace(/\{W\}/g, job.w).replace(/\{H\}/g, job.h) + '\n\nSUBJECT: ' + job.prompt;
    let ok = false;
    for (const m of order) { if (dead.has(m) || ok) continue;
      for (let a = 0; a < 2 && !ok; a++) {
        const res = await tf(`${G}/models/${m}:generateContent`, { method: 'POST', headers: { 'Content-Type': 'application/json', 'x-goog-api-key': key }, body: JSON.stringify({ contents: [{ role: 'user', parts: [{ text: prompt }] }], generationConfig: { responseMimeType: 'application/json', temperature: 0.7 } }) });
        if (!res.ok) { const t = (await res.text()).slice(0, 200).replace(/\s+/g, ' '); L(`  ${job.id} ${m}: ${res.status} ${t}`); if (res.status === 429 && /quota/.test(t) && !/minute/i.test(t)) { dead.add(m); break; } await sleep(20000); continue; }
        const jj = await res.json(); const txt = (jj.candidates?.[0]?.content?.parts || []).map(p => p.text || '').join('');
        try { const o = JSON.parse(txt.replace(/^```json|```$/g, '')); o.model = m; fs.writeFileSync(path.join(out, job.id + '.json'), JSON.stringify(o)); L(`OK ${job.id} ${m}`); ok = true; }
        catch (e) { L(`  ${job.id} ${m}: bad json (${txt.length})`); }
      }
    }
    if (!ok) L('FAIL ' + job.id);
  }
  fs.writeFileSync(path.join(out, 'log.txt'), log.join('\n'));
})();
