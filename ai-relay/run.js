// ai-relay: 같은 지시문을 제미나이와 챗GPT에 각각 보내 결과를 파일로 저장 (키는 Actions 시크릿에서만 읽음, 출력·저장 안 함)
const fs = require('fs');
const path = require('path');
const promptName = process.argv[2] || 'roblox-story-shorts';
const which = (process.argv[3] || 'all').toLowerCase();
// all = gemini, chatgpt, nvidia
const prompt = fs.readFileSync(path.join(__dirname, 'prompts', promptName + '.md'), 'utf8');
// 그림 첨부(선택): prompts/<이름>.images 에 images/ 안 파일 이름을 공백으로. 그림 볼 수 있는 AI(gemini, chatgpt)에만 보냄
const imgList = path.join(__dirname, 'prompts', promptName + '.images');
const images = fs.existsSync(imgList) ? fs.readFileSync(imgList, 'utf8').trim().split(/\s+/).filter(Boolean).map(f => 'data:image/png;base64,' + fs.readFileSync(path.join(__dirname, 'images', f)).toString('base64')) : [];
const content = (name) => images.length && name !== 'nvidia' ? [{ type: 'text', text: prompt }, ...images.map(u => ({ type: 'image_url', image_url: { url: u } }))] : prompt;
const outDir = path.join(__dirname, 'out');
fs.mkdirSync(outDir, { recursive: true });

const P = {
  gemini: { base: 'https://generativelanguage.googleapis.com/v1beta/openai', keys: [process.env.GEMINI_API_KEY, process.env.GOOGLE_AI_API_KEY], pref: ['gemini-pro-latest', 'gemini-flash-latest', 'gemini-2.5-pro', 'gemini-2.5-flash'], auto: /^gemini-[\d.]+-(pro|flash)(-preview)?$/ },
  nvidia: { base: 'https://integrate.api.nvidia.com/v1', keys: [process.env.NVIDIA_API_KEY], pref: ['openai/gpt-oss-120b', 'deepseek-ai/deepseek-v3.2', 'qwen/qwen3-235b-a22b', 'meta/llama-4-maverick-17b-128e-instruct', 'nvidia/llama-3.1-nemotron-ultra-253b-v1'], auto: /^(openai\/gpt-oss|deepseek-ai\/deepseek-v3|qwen\/qwen3|meta\/llama-4|nvidia\/.*nemotron.*(ultra|super))/ },
  chatgpt: { base: 'https://api.openai.com/v1', keys: [process.env.OPENAI_API_KEY, process.env.CHATGPT_API_KEY, process.env.GPT_API_KEY], pref: ['gpt-5', 'gpt-5-mini', 'gpt-4.1', 'gpt-4o'] },
};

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
    let order = cfg.pref.filter(m => !ids.length || cfg.noList || ids.includes(m));
    if (cfg.auto && ids.length) { const extra = ids.filter(m => cfg.auto.test(m)).sort().reverse(); order = [...new Set(extra.filter(m => /pro/.test(m)).concat(order, extra))]; }
    for (const model of order.length ? order : cfg.pref) {
      try {
        const r = await fetch(cfg.base + '/chat/completions', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + key },
          body: JSON.stringify({ model, messages: [{ role: 'user', content: content(name) }] }),
        });
        if (!r.ok) { console.log(`${name}/${model}: HTTP ${r.status}`); if ((r.status === 429 || r.status === 503) && !cfg._retried) { cfg._retried = 1; await new Promise(z => setTimeout(z, 20000)); } continue; }
        const j = await r.json();
        const text = j.choices && j.choices[0] && j.choices[0].message && j.choices[0].message.content;
        if (!text) { console.log(`${name}/${model}: empty`); continue; }
        fs.writeFileSync(path.join(outDir, `${promptName}.${name}.md`), `<!-- model: ${model} -->\n` + text);
        return { name, status: 'ok', model, chars: text.length };
      } catch (e) { console.log(`${name}/${model}: error`); }
    }
  }
  return { name, status: 'failed' };
}

(async () => {
  const names = which === 'all' ? Object.keys(P) : which.split(',');
  const results = [];
  for (const n of names) if (P[n]) results.push(await call(n, P[n]));
  console.log(JSON.stringify(results));
  fs.writeFileSync(path.join(outDir, `${promptName}.summary.json`), JSON.stringify(results, null, 2));
  if (!results.some(r => r.status === 'ok')) process.exit(1);
})();
