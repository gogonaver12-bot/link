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
  // 12-23 추가: 링크 메인 Actions 키로 쓸 수 있는 나머지 AI (키 없으면 건너뜀)
  openrouter: { base: 'https://openrouter.ai/api/v1', keys: [process.env.OPENROUTER_API_KEY], pref: ['deepseek/deepseek-chat-v3.1:free', 'meta-llama/llama-3.3-70b-instruct:free', 'qwen/qwen3-235b-a22b:free', 'google/gemma-3-27b-it:free'], auto: /:free$/ },
  mistral: { base: 'https://api.mistral.ai/v1', keys: [process.env.MISTRAL_API_KEY], pref: ['mistral-large-latest', 'mistral-medium-latest', 'mistral-small-latest'] },
  cerebras: { base: 'https://api.cerebras.ai/v1', keys: [process.env.CEREBRAS_API_KEY], pref: ['gpt-oss-120b', 'llama-3.3-70b', 'qwen-3-235b-a22b-instruct-2507', 'llama3.1-8b'] },
  deepseek: { base: 'https://api.deepseek.com/v1', keys: [process.env.DEEPSEEK_API_KEY], pref: ['deepseek-chat', 'deepseek-reasoner'] },
  xai: { base: 'https://api.x.ai/v1', keys: [process.env.XAI_API_KEY, process.env.GROK_API_KEY], pref: ['grok-4', 'grok-3-mini', 'grok-3'] },
  hf: { base: 'https://router.huggingface.co/v1', keys: [process.env.HF_TOKEN, process.env.HUGGINGFACE_TOKEN, process.env.HF_API_KEY, process.env.HUGGINGFACEHUB_API_TOKEN], pref: ['openai/gpt-oss-120b', 'meta-llama/Llama-3.3-70B-Instruct', 'Qwen/Qwen3-235B-A22B-Instruct-2507', 'deepseek-ai/DeepSeek-V3.1'], noList: true },
};
// 키 이름(값 아님): 어떤 시크릿이 있는지 보고용
const KEYNAMES = { gemini: ['GEMINI_API_KEY', 'GOOGLE_AI_API_KEY'], nvidia: ['NVIDIA_API_KEY'], groq: ['GROQ_API_KEY'], chatgpt: ['OPENAI_API_KEY', 'CHATGPT_API_KEY', 'GPT_API_KEY'],
  openrouter: ['OPENROUTER_API_KEY'], mistral: ['MISTRAL_API_KEY'], cerebras: ['CEREBRAS_API_KEY'], deepseek: ['DEEPSEEK_API_KEY'], xai: ['XAI_API_KEY', 'GROK_API_KEY'], hf: ['HF_TOKEN', 'HUGGINGFACE_TOKEN', 'HF_API_KEY', 'HUGGINGFACEHUB_API_TOKEN'] };
// 역할 → AI 순서(앞이 주 담당, 한도·오류면 다음으로 자동 넘김). 역할마다 주 담당이 달라 의견·일이 겹치지 않음.
const ROLES = JSON.parse(fs.readFileSync(path.join(__dirname, 'roles.json'), 'utf8')).roles;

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
// 같은 이름의 .fps 파일이 있으면 그 초당 프레임으로 영상을 봄(기본 1장/초는 움직임·깜빡임 평가에 부족)
const VFPS = (() => { const f = path.join(__dirname, 'prompts', promptName + '.fps'); return fs.existsSync(f) ? parseFloat(fs.readFileSync(f, 'utf8')) || 0 : 0; })();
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
          body: JSON.stringify({ contents: [{ parts: [{ inline_data: { mime_type: 'video/mp4', data }, ...(VFPS ? { videoMetadata: { fps: VFPS } } : {}) }, { text: prompt }] }] }) });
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
  if (which === 'probe') {   // 키마다 한 번씩: 모델 목록 + 짧은 대답 → 되는 키·안 되는 키(이름만) 표
    const rows = [];
    for (const [n, cfg] of Object.entries(P)) {
      const have = KEYNAMES[n].filter(k => process.env[k]);
      if (!have.length) { rows.push({ ai: n, keys_present: [], status: 'no key', want: KEYNAMES[n][0] }); continue; }
      const r = await call(n, { ...cfg, _probe: true });
      rows.push({ ai: n, keys_present: have, status: r.status, model: r.model || null });
    }
    console.log('PROBE ' + JSON.stringify(rows));
    fs.writeFileSync(path.join(outDir, `${promptName}.probe.md`), rows.map(r => `${r.ai}\t${r.status}\t${r.model || ''}\t${(r.keys_present || []).join(',') || 'missing: ' + r.want}`).join('\n'));
    return;
  }
  if (which.startsWith('role:')) {   // 역할 모드: 순서대로 시도, 처음 성공한 AI의 답만 저장
    const role = which.slice(5); const chain = (ROLES[role] || {}).chain || [];
    for (const n of chain) {
      if (!P[n]) continue;
      const r = await callN(n, P[n]); console.log(`role ${role}: ${n} -> ${r.status}${r.model ? ' (' + r.model + ')' : ''}`);
      if (r.status === 'ok') { fs.writeFileSync(path.join(outDir, `${promptName}.summary.json`), JSON.stringify({ role, used: n, model: r.model }, null, 2)); return; }
    }
    console.log(`role ${role}: every AI in the chain failed`); process.exit(1);
  }
  const names = which === 'all' ? Object.keys(P) : which.split(',');
  const results = [];
  for (const n of names) if (P[n]) results.push(await callN(n, P[n]));
  console.log(JSON.stringify(results));
  fs.writeFileSync(path.join(outDir, `${promptName}.summary.json`), JSON.stringify(results, null, 2));
  if (!results.some(r => r.status === 'ok')) process.exit(1);
})();
