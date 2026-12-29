// Actions 안에서만 도는 부분: 잠긴 할 일을 풀고 → 역할별 AI에게 맡기고 → 답을 다시 잠가서 내보낸다.
// 저장소와 로그가 공개라서, 화면에 찍는 것은 순번·AI 이름·성공 여부·잠긴 글뿐이다. 내용·역할·오류 본문·키는 찍지 않는다.
const fs = require('fs'), os = require('os'), path = require('path');
const L = require('./lib');
const { roles: ROLES, order: ORDER } = require('./roles.json');
const E = process.env, K = (...n) => [...new Set(n.map(x => (E[x] || '').trim()).map(v => /\s/.test(v) ? (v.match(/(sk-|xai-|gsk_|nvapi-|AIza)[\w-]{16,}/) || [''])[0] : v).filter(Boolean))];   // 다른 글과 섞여 들어간 열쇠는 열쇠 부분만, 열쇠가 없으면 뺀다
const SLOW = { gemini4: 400000, qwen4: 300000, nemotron: 240000, kimi: 240000, glm: 240000, minimax: 240000, step: 240000 }, TIMEOUT = 100000, MAX_TRY = 12;

const BAD = /embed|guard|safety|reward|retriev|parse|translate|vision|image|tts|audio|live|whisper/i;
const AI = {
  gemini: { base: 'https://generativelanguage.googleapis.com/v1beta/openai', keys: K('GEMINI_API_KEY', 'GOOGLE_AI_API_KEY'), pref: ['gemini-pro-latest'], auto: /^gemini-[\d.]+-pro(-preview)?$/ },
  geminiflash: { base: 'https://generativelanguage.googleapis.com/v1beta/openai', keys: K('GEMINI_API_KEY', 'GOOGLE_AI_API_KEY'), pref: ['gemini-flash-latest'], auto: /^gemini-[\d.]+-flash(-preview)?$/ },
  gemini4: { base: 'https://generativelanguage.googleapis.com/v1beta/openai', keys: K('GEMINI_API_KEY', 'GOOGLE_AI_API_KEY'), pref: ['gemini-4-helium', 'gemini-4-hydrogen'] },   // 느리지만 가장 잘함 (12-29 시험)
  gemini3: { base: 'https://generativelanguage.googleapis.com/v1beta/openai', keys: K('GEMINI_API_KEY', 'GOOGLE_AI_API_KEY'), pref: ['gemini-3-flash-preview'] },
  geminilite: { base: 'https://generativelanguage.googleapis.com/v1beta/openai', keys: K('GEMINI_API_KEY', 'GOOGLE_AI_API_KEY'), pref: ['gemini-3.5-flash-lite'] },
  nemotron: { base: 'https://integrate.api.nvidia.com/v1', keys: K('NVIDIA_API_KEY'), pref: ['nvidia/nemotron-3.5-super-vl-120b-a12b'] },
  kimi: { base: 'https://integrate.api.nvidia.com/v1', keys: K('NVIDIA_API_KEY'), pref: ['moonshotai/kimi-k3.1-pro'] },
  glm: { base: 'https://integrate.api.nvidia.com/v1', keys: K('NVIDIA_API_KEY'), pref: ['z-ai/glm-5.3-flash'] },
  minimax: { base: 'https://integrate.api.nvidia.com/v1', keys: K('NVIDIA_API_KEY'), pref: ['minimaxai/minimax-m3.1-flash'] },
  step: { base: 'https://integrate.api.nvidia.com/v1', keys: K('NVIDIA_API_KEY'), pref: ['stepfun-ai/step-5-preview'] },
  nemolight: { base: 'https://integrate.api.nvidia.com/v1', keys: K('NVIDIA_API_KEY'), pref: ['nvidia/nemotron-3.5-lightning-30b-a3b'] },
  qwen38: { base: 'https://api.groq.com/openai/v1', keys: K('GROQ_API_KEY'), pref: ['qwen/qwen3.8-27b'] },
  grok: { base: 'https://api.x.ai/v1', keys: K('XAI_API_KEY', 'GROK_API_KEY'), pref: [], auto: /^grok-\d[\w.]*(-fast)?$/ },   // 열쇠가 들어오면 저절로 쓰인다
  qwen4: { base: 'https://integrate.api.nvidia.com/v1', keys: K('NVIDIA_API_KEY'), pref: ['qwen/qwen4-35b-a3b'] },
  gptoss: { base: 'https://api.groq.com/openai/v1', keys: K('GROQ_API_KEY'), pref: ['openai/gpt-oss-120b', 'llama-3.3-70b-versatile'] },
  qwen: { base: 'https://api.groq.com/openai/v1', keys: K('GROQ_API_KEY'), pref: [], auto: /^(qwen\/|moonshotai\/kimi)/ },
  nvidia: { base: 'https://integrate.api.nvidia.com/v1', keys: K('NVIDIA_API_KEY'), pref: [], auto: [/^nvidia\/.*nemotron.*(super|ultra)/, /^(deepseek-ai\/deepseek-v|moonshotai\/kimi|z-ai\/glm|minimaxai\/|mistralai\/mistral-(large|medium)|openai\/gpt-oss-120b)/, /^(qwen\/qwen3|nvidia\/.*nemotron|meta\/llama)/] },
  chatgpt: { base: 'https://api.openai.com/v1', keys: K('OPENAI_API_KEY', 'CHATGPT_API_KEY', 'GPT_API_KEY'), pref: ['gpt-5', 'gpt-4.1', 'gpt-4o'], auto: /^gpt-\d+(\.\d+)?$/ },
};
const newest = (a, b) => b.localeCompare(a, 'en', { numeric: true });
const say = s => console.log(s);

const LEFT = {};
async function http(url, key, body, ms = TIMEOUT) {
  const r = await fetch(url, { method: body ? 'POST' : 'GET', signal: AbortSignal.timeout(body ? ms : 20000),
    headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + key }, body: body && JSON.stringify(body) });
  // 남은 사용량(알려 주는 곳만): 오늘 부를 수 있는 횟수가 얼마나 남았나 (0~1)
  const max = +r.headers.get('x-ratelimit-limit-requests'); if (body && max) LEFT[body.model] = +r.headers.get('x-ratelimit-remaining-requests') / max;
  if (!r.ok) { await r.body?.cancel(); return { status: r.status }; }   // 오류 본문은 읽지도 찍지도 않음
  return { status: 200, json: await r.json() };
}

async function listModels(name) {
  const c = AI[name]; for (const key of c.keys) { try { const m = await http(c.base + '/models', key); if (m.json) return m.json.data.map(x => String(x.id)); } catch { /* 다음 열쇠 */ } } return [];
}

// 돌려주는 값: { text, model } 또는 { why }  (why = nokey / HTTP 번호 / timeout / empty)
async function askOne(name, prompt, log = () => {}, only = '', ms = SLOW[name] || TIMEOUT) {
  const c = AI[name]; let why = 'nokey', slow = 0;
  const set = w => { if (![429, 503, 'timeout'].includes(why)) why = w; };   // 한도 표시는 남겨서 나중에 다시 시도
  for (const key of c.keys) {
    let ids = [];
    try {
      const m = await http(c.base + '/models', key);
      if (m.status === 401 || m.status === 403) { set(m.status); continue; }
      ids = (m.json?.data || []).map(x => String(x.id).replace(/^models\//, ''));
    } catch { /* 목록 없이 시도 */ }
    const auto = [c.auto || []].flat().flatMap(re => ids.filter(x => re.test(x) && !BAD.test(x)).sort(newest));
    const models = only ? [only] : [...new Set([...c.pref.filter(x => !ids.length || ids.includes(x)), ...auto])].slice(0, MAX_TRY);
    if (!models.length) set('nomodel');
    for (const model of models) {
      try {
        const r = await http(c.base + '/chat/completions', key, { model, messages: [{ role: 'user', content: prompt }] }, ms);
        if (r.status !== 200) { log(model, r.status); set(r.status); if (r.status === 401 || r.status === 402) break; continue; }
        const text = (r.json.choices?.[0]?.message?.content || '').replace(/<think>[\s\S]*?<\/think>/g, '').trim();
        if (text) return { text, model };
        log(model, 'empty'); set('empty');
      } catch { log(model, 'timeout'); set('timeout'); if (++slow > 1) return { why }; }
    }
  }
  return { why };
}

// 맡은 AI가 막히면 다음 AI로. 이번 실행에서 이미 일한 AI는 뒤로 미룬다(역할이 한 AI에 몰리지 않게).
async function askChain(chain, prompt, used, no, ask = askOne, wait = 30000, dead = new Set()) {
  chain = chain.filter(a => !dead.has(a));
  const order = [...chain.filter(a => !used.has(a)), ...chain.filter(a => used.has(a))], tried = [];
  for (let round = 0; round < 2; round++) {
    const list = round ? order.filter(a => tried.some(t => t.ai === a && [429, 503, 'timeout'].includes(t.why))) : order;
    if (round && list.length) await new Promise(z => setTimeout(z, wait));
    for (const ai of list) {
      const r = await ask(ai, prompt);
      if (r.text) { say(`${no}번: ${ai} (${r.model}) 응답`); used.add(ai); return { ...r, ai, tried }; }
      say(`${no}번: ${ai} 안 됨 (${r.why}) → 다음 AI`); tried.push({ ai, why: r.why }); if (![413, 429, 503, 'timeout'].includes(r.why)) dead.add(ai);   // 413은 이번 글이 길 뿐
    }
  }
  return { tried };
}

function openJob(id) {
  const ev = JSON.parse(fs.readFileSync(E.GITHUB_EVENT_PATH, 'utf8'));  // 입력을 env로 받으면 로그에 찍히므로 여기서 읽음
  const raw = (ev.inputs?.job || '').trim();
  if (!raw) return null;
  const f = path.join(os.tmpdir(), 'job.age'); fs.writeFileSync(f, Buffer.from(raw, 'base64'));
  return JSON.parse(L.unlockFile(f, id));
}
const readPlan = (n, id) => { if (!L.RE_NAME.test(n)) throw new Error('BAD_PLAN_NAME'); return L.unlockFile(path.join(__dirname, 'locked', n + '.age'), id); };
const read = f => fs.readFileSync(path.join(__dirname, 'roles', f), 'utf8');

async function main() {
  const id = L.deriveIdentity(E.LOCK_SEED), me = L.recipientOf(id);
  say('RECIPIENT ' + me);                                   // 공개해도 되는 '잠그기 전용' 열쇠
  const pub = path.join(__dirname, 'recipient.txt');
  if (fs.existsSync(pub) && fs.readFileSync(pub, 'utf8').trim() !== me) say('::warning::잠금 열쇠가 바뀜: 기획을 원본에서 다시 잠가야 함 (README 참고)');
  const job = openJob(id);
  if (!job) {                                               // 할 일 없이 누르면 점검: 어떤 AI가 지금 답하는지만 봄
    if (E.SELFTEST) return;
    await Promise.all(Object.keys(AI).map(async a => { const tr = [], r = await askOne(a, '1+1은? 숫자만 답해.', (m, w) => tr.push(`${m} ${w}`)); say(`점검 ${a}: ${r.text ? '됨 ' + r.model : '안 됨 ' + r.why}${tr.length ? '  (막힌 모델: ' + tr.join(', ') + ')' : ''}`); }));
    return;
  }
  if (!L.RE_RECIPIENT.test(job.reply_to)) throw new Error('BAD_REPLY_TO');
  const plans = {}; for (const n of job.plans || []) plans[n] = readPlan(n, id);
  const out = { id: job.id, answers: [] };
  if (job.kind === 'export') out.plans = plans;             // 새 열쇠로 다시 잠가 내보내기
  else {
    const want = ORDER.filter(r => job.roles.includes(r)); if (!want.length) throw new Error('NO_ROLE');
    const used = new Set(), dead = new Set(), ctx = Object.values(plans).map(t => '\n\n[기획 자료]\n' + t).join('');
    let no = 0;
    for (const r of want) {
      const prev = out.answers.filter(a => a.text).map(a => `\n\n[앞 역할 결정: ${ROLES[a.role].name}]\n${a.text}`).join('');
      const prompt = `${read('_common.md')}\n${read(r + '.md')}${ctx}${prev}\n\n[할 일]\n${job.task}`;
      const chain = ROLES[r].ai.filter(a => !(job.skip || []).includes(a));
      const held = r !== 'review' && want.includes('review') ? [ROLES.review.ai[0]] : [];   // 검수 담당은 비워 둠
      const a = await askChain(chain, prompt, new Set([...used, ...held]), ++no, askOne, 30000, dead);
      if (a.ai) used.add(a.ai);
      out.answers.push({ role: r, ...a });
    }
  }
  const locked = L.lock(JSON.stringify(out), job.reply_to);
  if (!L.isLocked(locked)) throw new Error('NOT_LOCKED');   // 잠기지 않은 글은 절대 내보내지 않음
  say(locked.trim());
  if (out.answers.some(a => !a.text)) process.exitCode = 1;
}
module.exports = { listModels, askChain, AI, askOne, LEFT };
if (require.main === module) main().catch(e => { say('::error::실패 ' + (/^[A-Z_]+$/.test(e.message) ? e.message : e.name)); process.exit(1); });
