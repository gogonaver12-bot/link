// ai-relay: 같은 지시문을 제미나이와 챗GPT에 각각 보내 결과를 파일로 저장 (키는 Actions 시크릿에서만 읽음, 출력·저장 안 함)
const fs = require('fs');
const path = require('path');
const promptName = process.argv[2] || 'roblox-story-shorts';
const which = (process.argv[3] || 'all').toLowerCase();
// all = gemini, chatgpt, nvidia
const prompt = fs.readFileSync(path.join(__dirname, 'prompts', promptName + '.md'), 'utf8');
// 같은 이름의 .images 파일이 있으면 그 그림들을 함께 보냄(그림을 읽는 AI만)
const imgList = path.join(__dirname, 'prompts', promptName + '.images');
const images = fs.existsSync(imgList) ? fs.readFileSync(imgList, 'utf8').split('\n').map(s => s.trim()).filter(Boolean)
  .map(f => 'data:image/jpeg;base64,' + fs.readFileSync(path.join(__dirname, 'prompts', f)).toString('base64')) : [];
const content = images.length ? [{ type: 'text', text: prompt }, ...images.map(u => ({ type: 'image_url', image_url: { url: u } }))] : prompt;
const outDir = path.join(__dirname, 'out');
fs.mkdirSync(outDir, { recursive: true });

const P = {
  gemini: { base: 'https://generativelanguage.googleapis.com/v1beta/openai', keys: [process.env.GEMINI_API_KEY, process.env.GOOGLE_AI_API_KEY], pref: ['gemini-pro-latest', 'gemini-flash-latest', 'gemini-2.5-pro', 'gemini-2.5-flash'], auto: /^gemini-[\d.]+-(pro|flash)(-preview)?$/ },
  nvidia: { base: 'https://integrate.api.nvidia.com/v1', keys: [process.env.NVIDIA_API_KEY], pref: ['openai/gpt-oss-120b', 'qwen/qwen3-235b-a22b', 'meta/llama-4-maverick-17b-128e-instruct', 'deepseek-ai/deepseek-v3.1', 'meta/llama-3.3-70b-instruct'], auto: /^(?!.*(vision|embed|guard|reward|vl|nemoretriever|rerank|parse|safety|riva|translate|coder|math|medical|4b|8b|1b|3b|mini|nano)).*(llama-3\.3-70b|llama-4|gpt-oss|qwen3|deepseek-v3|nemotron-super|nemotron-ultra)/i },
  groq: { base: 'https://api.groq.com/openai/v1', keys: [process.env.GROQ_API_KEY], pref: [...(fs.existsSync(path.join(__dirname, 'prompts', (process.argv[2] || '') + '.images')) ? ['meta-llama/llama-4-maverick-17b-128e-instruct', 'meta-llama/llama-4-scout-17b-16e-instruct'] : []), 'openai/gpt-oss-120b', 'llama-3.3-70b-versatile', 'qwen/qwen3-32b', 'moonshotai/kimi-k2-instruct'] },
  chatgpt: { base: 'https://api.openai.com/v1', keys: [process.env.OPENAI_API_KEY, process.env.CHATGPT_API_KEY, process.env.GPT_API_KEY], pref: ['gpt-5', 'gpt-5-mini', 'gpt-4.1', 'gpt-4o'] },
};

const REPEAT = (() => { const f = path.join(__dirname, 'prompts', promptName + '.repeat'); return fs.existsSync(f) ? parseInt(fs.readFileSync(f, 'utf8')) || 1 : 1; })();
async function callN(name, cfg) {
  let last; const all = [];
  for (let i = 0; i < REPEAT; i++) {
    last = await call(name, cfg);
    const f = path.join(outDir, `${promptName}.${name}.md`);
    if (last.status === 'ok' && fs.existsSync(f)) { all.push(`### run ${i + 1}\n` + fs.readFileSync(f, 'utf8')); }
  }
  if (all.length) fs.writeFileSync(path.join(outDir, `${promptName}.${name}.md`), all.join('\n\n'));
  return { ...last, runs: all.length };
}
async function call(name, cfg) {
  const keys = cfg.keys.filter(Boolean);
  if (!keys.length) return { name, status: 'skipped', reason: 'no key' };
  for (const [ki, key] of keys.entries()) {
    let ids = [];
    try {
      const r = await fetch(cfg.base + '/models', { headers: { Authorization: 'Bearer ' + key } });
      if (r.status === 401 || r.status === 403) { console.log(`${name}: key #${ki + 1} rejected (${r.status})`); continue; }
      const j = await r.json();
      ids = (j.data || []).map(m => String(m.id).replace(/^models\//, ''));
    } catch (e) { console.log(`${name}: model list failed`); }
    if (name === 'groq' && images.length) { const vis = ids.filter(m => /llama-4|vision|scout|maverick|vl|gemma|pixtral|kimi/i.test(m)); console.log('groq vision candidates:', vis.join(', ')); cfg.pref = [...vis, ...cfg.pref]; }
    if (name === 'nvidia' && images.length) { const vis = ids.filter(m => /vision|vl|multimodal|gemma-3|llama-4|phi-4-multimodal|kimi-vl|qwen2\.5-vl|qwen3-vl/i.test(m)); console.log('nvidia vision candidates:', vis.slice(0, 20).join(', ')); cfg.pref = [...vis.slice(0, 6)]; cfg.auto = null; }
    if (name === 'nvidia' && cfg.auto) console.log('nvidia models matching:', ids.filter(m => cfg.auto.test(m)).slice(0, 30).join(', '));
    let order = cfg.pref.filter(m => !ids.length || cfg.noList || ids.includes(m));
    if (cfg.auto && ids.length) { const extra = ids.filter(m => cfg.auto.test(m)).sort().reverse(); order = name === 'gemini' ? [...new Set(extra.filter(m => /pro/.test(m)).concat(order, extra))] : [...new Set(order.concat(extra.slice(0, 8)))]; }
    for (const model of order.length ? order : cfg.pref) {
      try {
        const ac = new AbortController(); const tm = setTimeout(() => ac.abort(), 90000);
        const r = await fetch(cfg.base + '/chat/completions', {
          signal: ac.signal,
          method: 'POST',
          headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + key },
          body: JSON.stringify({ model, messages: [{ role: 'user', content }] }),
        });
        clearTimeout(tm);
        if (!r.ok) { console.log(`${name}/${model}: HTTP ${r.status}`); if ((r.status === 429 || r.status === 503) && !cfg._retried) { cfg._retried = 1; await new Promise(z => setTimeout(z, 20000)); } continue; }
        const j = await r.json();
        const text = j.choices && j.choices[0] && j.choices[0].message && j.choices[0].message.content;
        if (!text) { console.log(`${name}/${model}: empty`); continue; }
        fs.writeFileSync(path.join(outDir, `${promptName}.${name}.md`), `<!-- model: ${model} -->\n` + text);
        return { name, status: 'ok', model, chars: text.length };
      } catch (e) { console.log(`${name}/${model}: error ${e.name}`); }
    }
  }
  return { name, status: 'failed' };
}

// .video 파일이 있으면: 제미나이 기본 API로 영상(소리 포함)을 하나씩 보여 주고 답을 모음
async function geminiVideo() {
  const list = path.join(__dirname, 'prompts', promptName + '.video');
  if (!fs.existsSync(list)) return null;
  const vids = fs.readFileSync(list, 'utf8').split('\n').map(s => s.trim()).filter(Boolean);
  const keys = [process.env.GEMINI_API_KEY, process.env.GOOGLE_AI_API_KEY].filter(Boolean);
  const models = ['gemini-3-flash-preview', 'gemini-flash-latest', 'gemini-3.6-flash', 'gemini-2.5-flash', 'gemini-pro-latest'];
  let out = '';
  for (const v of vids) {
    const data = fs.readFileSync(path.join(__dirname, 'prompts', v)).toString('base64');
    let done = false;
    for (const key of keys) { for (const model of models) {
      if (done) break;
      try {
        const ac = new AbortController(); const tm = setTimeout(() => ac.abort(), 240000);
        const r = await fetch(`https://generativelanguage.googleapis.com/v1beta/models/${model}:generateContent`, {
          signal: ac.signal, method: 'POST', headers: { 'Content-Type': 'application/json', 'x-goog-api-key': key },
          body: JSON.stringify({ contents: [{ parts: [{ inline_data: { mime_type: 'video/mp4', data } }, { text: prompt }] }] }) });
        clearTimeout(tm);
        if (!r.ok) { console.log(`video ${v} ${model}: HTTP ${r.status}`); continue; }
        const j = await r.json();
        const text = (((j.candidates || [])[0] || {}).content || {}).parts?.map(p => p.text || '').join('') || '';
        if (!text) { console.log(`video ${v} ${model}: empty`); continue; }
        out += `\n\n## ${v} (${model})\n` + text; done = true;
      } catch (e) { console.log(`video ${v} ${model}: error ${e.name}`); }
    } }
  }
  fs.writeFileSync(path.join(outDir, `${promptName}.gemini.md`), out || 'no answer');
  return out ? [{ name: 'gemini-video', status: 'ok' }] : [{ name: 'gemini-video', status: 'failed' }];
}

(async () => {
  const vres = await geminiVideo();
  if (vres) { console.log(JSON.stringify(vres)); if (vres[0].status !== 'ok') process.exit(1); return; }
  const names = which === 'all' ? Object.keys(P) : which.split(',');
  const results = [];
  for (const n of names) if (P[n]) results.push(await callN(n, P[n]));
  console.log(JSON.stringify(results));
  fs.writeFileSync(path.join(outDir, `${promptName}.summary.json`), JSON.stringify(results, null, 2));
  if (!results.some(r => r.status === 'ok')) process.exit(1);
})();
