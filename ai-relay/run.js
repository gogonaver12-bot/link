// ai-relay: 같은 지시문을 제미나이와 챗GPT에 각각 보내 결과를 파일로 저장 (키는 Actions 시크릿에서만 읽음, 출력·저장 안 함)
const fs = require('fs');
const path = require('path');
const promptName = process.argv[2] || 'roblox-story-shorts';
const which = (process.argv[3] || 'all').toLowerCase();
// all = gemini, chatgpt, nvidia
const basePrompt = fs.readFileSync(path.join(__dirname, 'prompts', promptName + '.md'), 'utf8');
// 역할이 다른 AI별 지시문: prompts/<이름>.<ai>.md 가 있으면 뒤에 붙임
const roleOf = n => { const f = path.join(__dirname, 'prompts', promptName + '.' + n + '.md'); return fs.existsSync(f) ? '\n\n' + fs.readFileSync(f, 'utf8') : ''; };
const outDir = path.join(__dirname, 'out');
fs.mkdirSync(outDir, { recursive: true });

const P = {
  gemini: { base: 'https://generativelanguage.googleapis.com/v1beta/openai', keys: [process.env.GEMINI_API_KEY, process.env.GOOGLE_AI_API_KEY], pref: ['gemini-pro-latest', 'gemini-flash-latest', 'gemini-2.5-pro', 'gemini-2.5-flash'], auto: /^gemini-[\d.]+-(pro|flash)(-preview)?$/ },
  nvidia: { base: 'https://integrate.api.nvidia.com/v1', keys: [process.env.NVIDIA_API_KEY], pref: ['nvidia/llama-3.3-nemotron-super-49b-v1.5', 'meta/llama-3.3-70b-instruct', 'deepseek-ai/deepseek-v3.1'], auto: /^(nvidia\/.*nemotron.*(super|ultra)|deepseek-ai\/deepseek-v3|qwen\/qwen3-235b|openai\/gpt-oss-120b)/, role: 'chatgpt' },
  // 챗GPT·그록이 막힐 때 같은 역할을 이어받는 무료 AI (role = 이어받는 역할)
  groq: { base: 'https://api.groq.com/openai/v1', keys: [process.env.GROQ_API_KEY], pref: ['openai/gpt-oss-120b', 'llama-3.3-70b-versatile'], role: 'chatgpt' },
  cerebras: { base: 'https://api.cerebras.ai/v1', keys: [process.env.CEREBRAS_API_KEY], pref: ['gpt-oss-120b', 'qwen-3-235b-a22b-instruct-2507', 'llama-3.3-70b'], role: 'chatgpt' },
  deepseek: { base: 'https://api.deepseek.com/v1', keys: [process.env.DEEPSEEK_API_KEY], pref: ['deepseek-chat'], role: 'chatgpt' },
  mistral: { base: 'https://api.mistral.ai/v1', keys: [process.env.MISTRAL_API_KEY], pref: ['mistral-large-latest', 'mistral-medium-latest'], role: 'grok' },
  openrouter: { base: 'https://openrouter.ai/api/v1', keys: [process.env.OPENROUTER_API_KEY], pref: ['x-ai/grok-4-fast:free', 'deepseek/deepseek-chat-v3.1:free', 'openai/gpt-oss-120b:free', 'meta-llama/llama-3.3-70b-instruct:free'], role: 'grok' },
  groqllama: { base: 'https://api.groq.com/openai/v1', keys: [process.env.GROQ_API_KEY], pref: ['moonshotai/kimi-k2-instruct', 'qwen/qwen3-32b'], auto: /^(moonshotai\/kimi|qwen\/qwen3|meta-llama\/llama-4|deepseek)/, role: 'grok' },
  grok: { base: 'https://api.x.ai/v1', keys: [process.env.XAI_API_KEY], pref: ['grok-4', 'grok-4-latest', 'grok-3', 'grok-3-mini'], auto: /^grok-\d/ },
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
    if (cfg.auto && ids.length) { const extra = ids.filter(m => cfg.auto.test(m)).sort().reverse(); order = [...new Set(extra.filter(m => /pro|grok-4/.test(m)).concat(order, extra))]; }
    for (const model of order.length ? order : cfg.pref) {
      try {
        const r = await fetch(cfg.base + '/chat/completions', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + key },
          body: JSON.stringify({ model, messages: [{ role: 'user', content: basePrompt + (roleOf(name) || roleOf(cfg.role || name)) }] }),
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
  const names = which === 'all' ? ['gemini', 'chatgpt', 'grok', 'nvidia'] : which.split(',');
  const results = [];
  for (const n of names) if (P[n]) results.push(await call(n, P[n]));
  console.log(JSON.stringify(results));
  fs.writeFileSync(path.join(outDir, `${promptName}.summary.json`), JSON.stringify(results, null, 2));
  if (!results.some(r => r.status === 'ok')) process.exit(1);
})();
