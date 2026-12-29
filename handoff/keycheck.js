// 링크 메인 시크릿의 AI 열쇠가 지금 되는지 하나씩 불러 본다. 공개 로그라서 열쇠 이름, 되는지, 짧은 이유만 찍는다(값, 오류 본문은 찍지 않음).
const P = {   // 이름: [주소, 시크릿 이름들, 열쇠 모양, 고를 모델]
  챗GPT: ['https://api.openai.com/v1', /^(OPENAI|CHATGPT|GPT|OPEN_AI|OPENAPI|CHAT_GPT)/, /^sk-(?!ant|or)/, /^gpt-[\d.]+(-mini|-nano)?$/],
  그록: ['https://api.x.ai/v1', /^(XAI|GROK|X_AI|X_API)/, /^xai-/, /^grok-(?!.*(image|video|imagine))/],
  제미나이: ['https://generativelanguage.googleapis.com/v1beta/openai', /^(GEMINI|GOOGLE_AI|GOOGLE_API)/, /^(AIza|AQ\.)/, /^gemini-[\d.]+-flash(-lite)?(-preview)?$/],
  엔비디아: ['https://integrate.api.nvidia.com/v1', /^(NVIDIA|NVAPI|NIM)/, /^nvapi-/, /^nvidia\/.*nemotron.*(super|nano)(?!.*(embed|guard|safety|reward|parse|vl))/],
  Groq: ['https://api.groq.com/openai/v1', /^GROQ/, /^gsk_/, /^openai\/gpt-oss-120b$/],
  클로드: ['https://api.anthropic.com/v1', /^(CLAUDE|ANTHROPIC)/, /^sk-ant-/, null],
  오픈라우터: ['https://openrouter.ai/api/v1', /^OPENROUTER/, /^sk-or-/, /:free$/],
  미스트랄: ['https://api.mistral.ai/v1', /^MISTRAL/, /./, /^mistral-(large|medium|small)-latest$/],
  세레브라스: ['https://api.cerebras.ai/v1', /^CEREBRAS/, /^csk-/, /./],
  딥시크: ['https://api.deepseek.com', /^DEEPSEEK/, /^sk-/, /^deepseek-/],
  투게더: ['https://api.together.xyz/v1', /^TOGETHER/, /./, /(Llama|Qwen|gpt-oss).*(Turbo|Free|120b|Instruct)/],
  퍼플렉시티: ['https://api.perplexity.ai', /^PERPLEXITY/, /^pplx-/, 'sonar'],
  문샷: ['https://api.moonshot.ai/v1', /^(MOONSHOT|KIMI)/, /^sk-/, /^kimi/],
  업스테이지: ['https://api.upstage.ai/v1', /^UPSTAGE/, /^up_/, /^solar-(pro|mini)/],
  알리바바큐원: ['https://dashscope-intl.aliyuncs.com/compatible-mode/v1', /^(DASHSCOPE|QWEN)/, /^sk-/, /^qwen.*(plus|flash)$/],
  허깅페이스: ['https://router.huggingface.co/v1', /^(HF_TOKEN|HUGGINGFACE|HF_API_KEY$)/, /^hf_/, /(gpt-oss-120b|Llama-3\.3-70B)/],
  메타라마: ['https://api.llama.com/compat/v1', /^(LLAMA|META)/, /^LLM/, /./],
  클로바: ['https://clovastudio.stream.ntruss.com/v1/openai', /^CLOVA/, /^nv-/, /^HCX/],
  코히어: ['https://api.cohere.ai/compatibility/v1', /^COHERE/, /./, 'command-a-03-2025'],
  깃허브모델: ['https://models.github.ai/inference', /^GH_MODELS$/, /./, ['openai/gpt-5', 'openai/gpt-5-mini', 'openai/gpt-4.1', 'xai/grok-3', 'xai/grok-3-mini', 'deepseek/DeepSeek-V3-0324', 'mistral-ai/mistral-medium-2505', 'meta/Llama-4-Maverick-17B-128E-Instruct-FP8']],
};
const why = (s, b) => /credit|quota|billing|spend|balance|payment|license/i.test(b) ? '잔액 없음' : /rate|limit|exhaust/i.test(b) ? '한도' : /(invalid|incorrect|not valid).{0,20}key|unauthori/i.test(b) ? '틀린 열쇠' : /permission|denied|forbidden|disabled|blocked/i.test(b) ? '권한 없음' : '기타';
async function call(url, key, body, h) {
  try { const r = await fetch(url, { method: body ? 'POST' : 'GET', signal: AbortSignal.timeout(60000), headers: h || { 'Content-Type': 'application/json', Authorization: 'Bearer ' + key }, body: body && JSON.stringify(body) }); const t = await r.text(); let j = {}; try { j = JSON.parse(t); } catch {} return { s: r.status, j, w: r.ok ? '' : why(r.status, t) }; }
  catch (e) { return { s: 0, j: {}, w: '시간 초과' }; }
}
const ask = m => ({ model: m, messages: [{ role: 'user', content: 'What is 1+1? Answer with the number only.' }] });
async function one(ai, name, raw) {
  const [base, , shape, pick] = P[ai], key = raw.trim().replace(/^["']|["']$/g, ''), dirt = key !== raw ? ' (앞뒤에 빈칸이나 따옴표 있음)' : '';
  if (/\s/.test(key)) {   // 이름이나 다른 글과 같이 붙여 넣은 경우: 열쇠 모양인 부분만 꺼내 본다
    const got = [...new Set(key.match(/(sk-(?!ant|or)|xai-|gsk_|nvapi-|sk-or-|sk-ant-|AIza)[A-Za-z0-9_-]{16,}/g) || [])], kinds = got.map(k => k.match(/^(sk-proj|sk-svcacct|sk-ant|sk-or|xai|gsk|nvapi|AIza|sk)/)[0]);
    const mine = got.filter(k => shape.test(k)), head = `${ai} ${name}: 여러 줄이나 빈칸이 섞여 있음 (조각 ${key.split(/\s+/).length}개, 열쇠 모양 ${kinds.join(',') || '없음'}, 한글 ${/[가-힣]/.test(key) ? '있음' : '없음'}, 길이 ${key.length < 30 ? '30자보다 짧음' : key.length < 80 ? '30~80자' : '80자 넘음'}, 'sk' ${/sk/i.test(key) ? '있음' : '없음'}, 주소나 등호 ${/https?:|=/.test(key) ? '있음' : '없음'})`;
    const glued = key.replace(/\s+/g, ''), tryk = [...new Set([...mine, ...(shape.test(glued) ? [glued] : [])])]; if (!tryk.length) return head;
    return head + ' → ' + (await Promise.all(tryk.map((k, i) => one(ai, `꺼낸 열쇠${i + 1}`, k)))).join(' | ');
  }
  if (!shape.test(key)) return `${ai} ${name}: 안 부름, 이 회사 열쇠 모양이 아님${dirt}`;
  if (ai === '클로드') { const r = await call(base + '/models', key, null, { 'x-api-key': key, 'anthropic-version': '2023-06-01' }); return `${ai} ${name}: ${r.s === 200 ? '열쇠 됨(목록만 봄, 돈 안 씀)' : `안 됨 ${r.s} ${r.w}`}${dirt}`; }
  let ids = [].concat(pick instanceof RegExp ? [] : pick), n = '';
  if (pick instanceof RegExp) {
    const m = await call(base + '/models', key); if (m.s !== 200) return `${ai} ${name}: 안 됨, 목록 ${m.s} ${m.w}${dirt}`;
    const all = (m.j.data || (Array.isArray(m.j) ? m.j : [])).map(x => String(x.id).replace(/^models\//, '')); n = ` 모델 ${all.length}개`;
    ids = all.filter(x => pick.test(x)).sort((a, b) => b.localeCompare(a, 'en', { numeric: true })).slice(0, 5); if (!ids.length) return `${ai} ${name}: 목록은 됨${n}, 맞는 모델 없음 (${all.slice(0, 8).join(', ')})`;
  }
  if (ai === '깃허브모델') { try { const r = await fetch(base + '/chat/completions', { method: 'POST', headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + key }, body: JSON.stringify(ask(ids[2])) }); const t = await r.text(); console.log('깃허브모델 답 모양:', r.status, r.headers.get('content-type'), t.length, t.slice(0, 160).replace(/\s+/g, ' ')); } catch {} }
  const out = []; for (const m of ids) { const r = await call(base + '/chat/completions', key, ask(m)); const ok = r.s === 200 && /2/.test(JSON.stringify(r.j.choices?.[0]?.message || '')); out.push(`${m} ${ok ? '됨' : `안 됨 ${r.s} ${r.w}`}`); if (ok && pick instanceof RegExp) break; }
  return `${ai} ${name}:${n} ${out.join(' / ')}${dirt}`;
}
(async () => {
  const E = Object.entries(process.env).filter(([k, v]) => k.startsWith('KC_') && v.trim()).map(([k, v]) => [k.slice(3), v]), seen = new Map(), jobs = [];
  for (const [ai, p] of Object.entries(P)) { const mine = E.filter(([k]) => p[1].test(k)); if (!mine.length) console.log(`${ai}: 시크릿 없음`); for (const [k, v] of mine) { const t = ai + v.trim(); if (seen.has(t)) console.log(`${ai} ${k}: ${seen.get(t)}와 같은 열쇠`); else { seen.set(t, k); jobs.push(one(ai, k, v)); } } }
  for (const l of await Promise.all(jobs)) console.log(l);
  // 깃허브 모델 옛 주소와 목록, 엔비디아와 Groq에 어떤 AI가 더 있나
  const g = process.env.KC_GH_MODELS; if (g) for (const [n, u, b] of [['목록', 'https://models.github.ai/catalog/models'], ['옛 주소', 'https://models.inference.ai.azure.com/chat/completions', ask('gpt-4.1')]]) { const r = await call(u, g, b); console.log('깃허브모델', n, r.s, r.w, Array.isArray(r.j) ? r.j.length + '개 ' + r.j.map(x => x.id).slice(0, 60).join(',') : r.j.choices ? '답함' : '답 없음'); }
  for (const ai of ['엔비디아', 'Groq']) { const k = (process.env[ai === 'Groq' ? 'KC_GROQ_API_KEY' : 'KC_NVIDIA_API_KEY'] || '').trim(); if (!k) continue; const m = await call(P[ai][0] + '/models', k); const all = (m.j.data || []).map(x => String(x.id)).filter(x => !/embed|guard|safety|reward|retriev|parse|translate|whisper|tts|clip|orpheus|deplot|compound/i.test(x)); console.log(ai, '목록', all.join(', '));
    console.log(ai, '시험', (await Promise.all(all.map(async q => { const t0 = Date.now(), r = await call(P[ai][0] + '/chat/completions', k, ask(q)); return `${q} ${r.s === 200 && /2/.test(JSON.stringify(r.j.choices?.[0]?.message || '')) ? '됨 ' + Math.round((Date.now() - t0) / 1000) + '초' : '안 됨 ' + r.s}`; }))).join(' / ')); }
})();
