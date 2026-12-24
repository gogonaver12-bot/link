// 컨셉 아트: 제미나이 이미지 먼저 시험 → 안 되면 무료 이미지 AI 순서. 키 값은 절대 출력하지 않음.
const fs = require('fs'), path = require('path');
const k = n => process.env[n] || '';
const out = path.join(__dirname, 'out'); fs.mkdirSync(out, { recursive: true });
const log = []; const L = s => { log.push(s); console.log(s); };
L('keys present: ' + ['GEMINI_API_KEY','GOOGLE_AI_API_KEY','NVIDIA_API_KEY','TOGETHER_API_KEY','HF_TOKEN','POLLINATIONS_TOKEN'].filter(k).join(', '));
const prompts = JSON.parse(fs.readFileSync(path.join(__dirname, 'prompts.json'), 'utf8'));
const save = (id, prov, buf, ext = 'png') => { const f = path.join(out, `${id}__${prov}.${ext}`); fs.writeFileSync(f, buf); L(`saved ${path.basename(f)} ${buf.length}B`); };
const sleep = ms => new Promise(r => setTimeout(r, ms));
async function gemini(p, id) {
  const key = k('GEMINI_API_KEY') || k('GOOGLE_AI_API_KEY') || k('GEMINI_API'); if (!key) return 'nokey';
  const base = 'https://generativelanguage.googleapis.com/v1beta';
  if (!gemini.models) { try { const j = await (await fetch(`${base}/models?pageSize=200&key=${key}`)).json(); gemini.models = (j.models || []).map(m => m.name.replace('models/', '')).filter(n => /image|imagen/i.test(n)); } catch (e) { gemini.models = []; } L('gemini image models listed: ' + gemini.models.join(', ')); }
  for (const m of gemini.models) {
    if (gemini.dead && gemini.dead.has(m)) continue;
    let r, j;
    if (/^imagen/.test(m)) { r = await fetch(`${base}/models/${m}:predict?key=${key}`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ instances: [{ prompt: p }], parameters: { sampleCount: 1, aspectRatio: '16:9' } }) }); j = await r.json(); const b = j.predictions && j.predictions[0] && j.predictions[0].bytesBase64Encoded; if (b) { save(id, 'gemini-' + m, Buffer.from(b, 'base64')); return 'ok'; } }
    else { r = await fetch(`${base}/models/${m}:generateContent?key=${key}`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ contents: [{ parts: [{ text: p }] }], generationConfig: { responseModalities: ['IMAGE', 'TEXT'] } }) }); j = await r.json(); const part = (((j.candidates || [])[0] || {}).content || {}).parts || []; const im = part.find(x => x.inlineData); if (im) { save(id, 'gemini-' + m, Buffer.from(im.inlineData.data, 'base64')); return 'ok'; } }
    L(`gemini ${m} HTTP ${r.status} ${JSON.stringify(j).replace(/key=[^&"]+/g, '').slice(0, 260)}`);
    (gemini.dead = gemini.dead || new Set()).add(m);
  }
  return 'fail';
}
async function nvidia(p, id, model = 'black-forest-labs/flux.1-dev') {
  const key = k('NVIDIA_API_KEY'); if (!key) return 'nokey';
  const body = model.includes('klein') ? { prompt: p, width: +(process.env.W || 1024), height: +(process.env.H || 1024), steps: 4, cfg_scale: 1 } : model.includes('flux') ? { prompt: p, mode: 'base', cfg_scale: 3.5, width: 1344, height: 768, seed: Math.floor(Math.random() * 1e6), steps: model.includes('schnell') ? 4 : 40 } : { prompt: p, cfg_scale: 5, aspect_ratio: '16:9', seed: 0, steps: 40 };
  const r = await fetch(`https://ai.api.nvidia.com/v1/genai/${model}`, { method: 'POST', headers: { Authorization: 'Bearer ' + key, Accept: 'application/json', 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
  const t = await r.text(); let j = {}; try { j = JSON.parse(t); } catch (e) { }
  const b = (j.artifacts && j.artifacts[0] && j.artifacts[0].base64) || j.image; L(`nv finish ${model} ${(j.artifacts && j.artifacts[0] && j.artifacts[0].finishReason) || '-'} len ${b ? b.length : 0}`);
  if (b) { save(id, 'nvidia-' + model.split('/')[1], Buffer.from(b, 'base64'), 'jpg'); return 'ok'; }
  L(`nvidia ${model} HTTP ${r.status} ${t.slice(0, r.status === 422 ? 1500 : 260)}`); return 'fail';
}
async function together(p, id) {
  const key = k('TOGETHER_API_KEY'); if (!key) return 'nokey';
  const r = await fetch('https://api.together.xyz/v1/images/generations', { method: 'POST', headers: { Authorization: 'Bearer ' + key, 'Content-Type': 'application/json' }, body: JSON.stringify({ model: 'black-forest-labs/FLUX.1-schnell-Free', prompt: p, width: 1344, height: 768, steps: 4, n: 1, response_format: 'b64_json' }) });
  const j = await r.json().catch(() => ({})); const b = j.data && j.data[0] && j.data[0].b64_json;
  if (b) { save(id, 'together-flux-schnell-free', Buffer.from(b, 'base64')); return 'ok'; }
  L(`together HTTP ${r.status} ${JSON.stringify(j).slice(0, 260)}`); return 'fail';
}
async function hf(p, id) {
  const key = k('HF_TOKEN') || k('HUGGINGFACE_TOKEN'); if (!key) return 'nokey';
  const r = await fetch('https://router.huggingface.co/hf-inference/models/black-forest-labs/FLUX.1-schnell', { method: 'POST', headers: { Authorization: 'Bearer ' + key, 'Content-Type': 'application/json', Accept: 'image/png' }, body: JSON.stringify({ inputs: p, parameters: { width: 1344, height: 768 } }) });
  if (r.ok && /image/.test(r.headers.get('content-type') || '')) { save(id, 'hf-flux-schnell', Buffer.from(await r.arrayBuffer())); return 'ok'; }
  L(`hf HTTP ${r.status} ${(await r.text()).slice(0, 200)}`); return 'fail';
}
async function pollinations(p, id) {
  const tok = k('POLLINATIONS_TOKEN');
  const u = `https://image.pollinations.ai/prompt/${encodeURIComponent(p)}?width=1344&height=768&model=flux&nologo=true&seed=${Math.floor(Math.random() * 1e6)}`;
  const r = await fetch(u, { headers: tok ? { Authorization: 'Bearer ' + tok } : {} });
  if (r.ok && /image/.test(r.headers.get('content-type') || '')) { save(id, 'pollinations-flux', Buffer.from(await r.arrayBuffer()), 'jpg'); return 'ok'; }
  L(`pollinations HTTP ${r.status}`); return 'fail';
}
(async () => {
  if (process.env.PROBE) { const P = ['a red apple on a wooden table, studio photo', 'a knight in silver armor standing in a castle courtyard, digital painting', prompts[0].p, prompts[2].p]; for (let i = 0; i < P.length; i++) await nvidia(P[i], 'probe' + i, 'black-forest-labs/flux.2-klein-4b'); fs.writeFileSync(path.join(out, 'log.txt'), log.join('\n')); return; }
  const only = process.env.ONLY ? process.env.ONLY.split(',') : null;
  // 1) 제미나이 이미지 시험 (첫 그림 1장으로)
  const g = await gemini(prompts[0].p, prompts[0].id); L('GEMINI_IMAGE_RESULT ' + g);
  const NV = ['black-forest-labs/flux.2-klein-4b','black-forest-labs/flux.2-dev','black-forest-labs/flux.1-kontext-dev','black-forest-labs/flux.1-schnell','black-forest-labs/flux.2-klein-4b','stabilityai/stable-diffusion-3.5-large','stabilityai/stable-diffusion-3-medium','qwen/qwen-image','stabilityai/sdxl-turbo'];
  let nvModel = null;
  for (const m of NV) { const r = await nvidia(prompts[0].p, prompts[0].id + '_probe', m).catch(e => (L('nv err ' + e.message), 'fail')); L('NV_PROBE ' + m + ' ' + r); if (r === 'ok') { nvModel = m; break; } }
  const nvFn = async (p, id) => nvModel ? nvidia(p, id, nvModel) : 'fail';
  const chain = g === 'ok' ? [gemini, nvFn, together, hf] : [nvFn, together, hf];
  for (const pr of prompts) {
    if (only && !only.includes(pr.id)) continue;
    if (g === 'ok' && pr === prompts[0]) continue;
    for (let v = 0; v < (+process.env.VARIANTS || 2); v++) {
      let done = false;
      for (const fn of chain) { try { const r = await fn(pr.p, pr.id + '_v' + v); if (r === 'ok') { done = true; break; } } catch (e) { L(fn.name + ' err ' + e.message); } }
      if (!done) L('FAILED ' + pr.id);
      await sleep(1500);
    }
  }
  fs.writeFileSync(path.join(out, 'log.txt'), log.join('\n'));
})();
