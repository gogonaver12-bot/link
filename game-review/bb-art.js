// 검의 문장 그림 공장: 작업 목록(JSON)을 읽어 제미나이 그림 모델로 그림을 만들고 out-art/에 저장해요.
// 키는 Actions 시크릿에서만 읽고, 출력·저장하지 않아요. 제미나이가 안 되면 NVIDIA·허깅페이스 무료 그림 모델로 대신해요.
const fs = require('fs'), path = require('path');
const jobsFile = process.argv[2] || 'bb-art-jobs/probe.json';
const only = (process.argv[3] || '').split(',').filter(Boolean);
const spec = JSON.parse(fs.readFileSync(path.join(__dirname, jobsFile), 'utf8'));
const STY = JSON.parse(fs.readFileSync(path.join(__dirname, 'bb-art-jobs/styles.json'), 'utf8'));
const out = path.join(__dirname, 'out-art'); fs.mkdirSync(out, { recursive: true });
const log = []; const L = s => { console.log(s); log.push(s); };
const GKEYS = [process.env.GEMINI_API_KEY, process.env.GOOGLE_AI_API_KEY].filter(Boolean);
const NV = process.env.NVIDIA_API_KEY; const HF = [process.env.HF_TOKEN, process.env.HUGGINGFACE_TOKEN, process.env.HUGGINGFACE_API_KEY, process.env.HF_API_KEY].filter(Boolean)[0];
const G = 'https://generativelanguage.googleapis.com/v1beta';
const tfetch = (u, o = {}) => fetch(u, { ...o, signal: AbortSignal.timeout(150000) }).catch(e => ({ ok: false, status: 'timeout', text: async () => String(e.name), json: async () => ({}) }));
const sleep = ms => new Promise(r => setTimeout(r, ms));
let models = null;
async function listModels(key) {
  const r = await tfetch(G + '/models?pageSize=1000', { headers: { 'x-goog-api-key': key } }); if (!r.ok) { L('gemini list HTTP ' + r.status); return []; }
  const j = await r.json(); return (j.models || []).map(m => ({ id: m.name.replace(/^models\//, ''), meth: m.supportedGenerationMethods || [] }));
}
function rank(ms) {
  const img = ms.filter(m => /image/.test(m.id) && m.meth.includes('generateContent') && !/tts|audio|embed/.test(m.id));
  const score = id => (/pro/.test(id) ? 100 : 0) + (parseFloat((id.match(/(\d+(\.\d+)?)/) || [0, 0])[1]) * 10) - (/preview|exp/.test(id) ? 1 : 0);
  img.sort((a, b) => score(b.id) - score(a.id));
  const imagen = ms.filter(m => /^imagen/.test(m.id)).sort((a, b) => b.id.localeCompare(a.id));
  return { img: img.map(m => m.id), imagen: imagen.map(m => m.id) };
}
async function gemImg(key, model, text, refs, aspect) {
  const parts = [{ text }].concat(refs.map(b => ({ inline_data: { mime_type: 'image/png', data: b } })));
  const body = { contents: [{ role: 'user', parts }], generationConfig: { responseModalities: ['TEXT', 'IMAGE'], imageConfig: { aspectRatio: aspect || '1:1' } } };
  const r = await tfetch(`${G}/models/${model}:generateContent`, { method: 'POST', headers: { 'Content-Type': 'application/json', 'x-goog-api-key': key }, body: JSON.stringify(body) });
  if (!r.ok) { const t = await r.text(); return { err: r.status, msg: t.slice(0, 300).replace(/\s+/g, ' ') }; }
  const j = await r.json(); const p = (j.candidates?.[0]?.content?.parts || []).find(p => p.inlineData || p.inline_data);
  if (!p) return { err: 'noimg', msg: JSON.stringify(j.candidates?.[0]?.finishReason || j.promptFeedback || '').slice(0, 120) };
  return { b64: (p.inlineData || p.inline_data).data };
}
async function imagen(key, model, text, aspect) {
  const r = await tfetch(`${G}/models/${model}:predict`, { method: 'POST', headers: { 'Content-Type': 'application/json', 'x-goog-api-key': key }, body: JSON.stringify({ instances: [{ prompt: text }], parameters: { sampleCount: 1, aspectRatio: aspect || '1:1' } }) });
  if (!r.ok) return { err: r.status, msg: (await r.text()).slice(0, 300).replace(/\s+/g, ' ') };
  const j = await r.json(); const b = j.predictions?.[0]?.bytesBase64Encoded; return b ? { b64: b } : { err: 'noimg' };
}
async function nvidia(text) {
  if (!NV) return { err: 'nokey' };
  for (const m of ['black-forest-labs/flux.1-dev', 'black-forest-labs/flux.1-schnell', 'stabilityai/stable-diffusion-3-medium']) {
    const body = /flux/.test(m) ? { prompt: text.slice(0, 1500), width: 1024, height: 1024, steps: /schnell/.test(m) ? 4 : 30, seed: 7 } : { prompt: text.slice(0, 1500), steps: 40, cfg_scale: 5, seed: 7 };
    const r = await tfetch('https://ai.api.nvidia.com/v1/genai/' + m, { method: 'POST', headers: { 'Content-Type': 'application/json', Accept: 'application/json', Authorization: 'Bearer ' + NV }, body: JSON.stringify(body) });
    if (!r.ok) { L(`  nvidia/${m} HTTP ${r.status}`); continue; }
    const j = await r.json(); const b = j.artifacts?.[0]?.base64 || j.image; if (b) return { b64: b, model: 'nvidia/' + m };
  }
  return { err: 'nvidia failed' };
}
async function hf(text) {
  if (!HF) return { err: 'nokey' };
  const r = await tfetch('https://router.huggingface.co/hf-inference/models/black-forest-labs/FLUX.1-schnell', { method: 'POST', headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + HF }, body: JSON.stringify({ inputs: text.slice(0, 1500) }) });
  if (!r.ok) return { err: r.status };
  return { b64: Buffer.from(await r.arrayBuffer()).toString('base64'), model: 'hf/FLUX.1-schnell' };
}
const T0 = Date.now();
(async () => {
  const done = {}; const made = [];
  for (const f of fs.readdirSync(out)) if (f.endsWith('.png')) done[f.replace(/\.png$/, '')] = fs.readFileSync(path.join(out, f)).toString('base64');
  let key = GKEYS[0], order = { img: [], imagen: [] };
  for (const k of GKEYS) { const ms = await listModels(k); if (ms.length) { key = k; order = rank(ms); L('gemini image models: ' + order.img.join(', ') + ' | imagen: ' + order.imagen.join(', ')); break; } }
  let deadModels = new Set();
  for (const job of spec.jobs) {
    if (Date.now() - T0 > 30 * 60000) { L('time up'); break; }
    if (only.length && !only.includes(job.id) && !only.some(o => job.id.startsWith(o.replace('*', '')) && o.endsWith('*'))) continue;
    if (!only.length && done[job.id]) continue;
    const text = [STY[job.style] || '', job.prompt].join('\n\n').trim();
    const refs = (job.refs || []).map(r => done[r]).filter(Boolean);
    let res = null, by = '';
    for (const m of order.img) { if (deadModels.has(m)) continue;
      for (let a = 0; a < 2; a++) { res = await gemImg(key, m, text, refs, job.aspect); if (res.b64) { by = m; break; }
        L(`  ${job.id} ${m}: ${res.err} ${res.msg || ''}`); if (res.err === 429 && /limit: 0|quota/i.test(res.msg || '')) { deadModels.add(m); break; } if (res.err === 429 || res.err === 503 || res.err === 500) await sleep(15000); else break; }
      if (res && res.b64) break; if (res && res.err && res.err !== 503 && res.err !== 500) deadModels.add(m);
    }
    if (!(res && res.b64)) for (const m of order.imagen) { if (deadModels.has(m)) continue; res = await imagen(key, m, text, job.aspect); if (res.b64) { by = m; break; } L(`  ${job.id} ${m}: ${res.err} ${res.msg || ''}`); deadModels.add(m); }
    if (!(res && res.b64) && !job.geminiOnly) { res = await nvidia(text); if (res.b64) by = res.model; else { res = await hf(text); if (res.b64) by = res.model; } }
    if (res && res.b64) { fs.writeFileSync(path.join(out, job.id + '.png'), Buffer.from(res.b64, 'base64')); done[job.id] = res.b64; made.push({ id: job.id, by }); L(`OK ${job.id} by ${by}`); }
    else { made.push({ id: job.id, by: 'FAILED' }); L(`FAIL ${job.id}`); }
    await sleep(spec.gap || 4000);
  }
  fs.writeFileSync(path.join(out, 'made.json'), JSON.stringify(made, null, 1)); fs.writeFileSync(path.join(out, 'log.txt'), log.join('\n'));
  if (!made.some(m => m.by !== 'FAILED')) process.exit(1);
})();
