// 키 이름별로 연결 여부와 'mistral·medium·astra' 들어간 모델 이름만 찍어요 (키 값은 안 찍음)
(async () => {
  const P = { NVIDIA_API_KEY: 'https://integrate.api.nvidia.com/v1', MISTRAL_API_KEY: 'https://api.mistral.ai/v1', OPENROUTER_API_KEY: 'https://openrouter.ai/api/v1', GROQ_API_KEY: 'https://api.groq.com/openai/v1', GEMINI_API_KEY: 'https://generativelanguage.googleapis.com/v1beta/openai', OPENAI_API_KEY: 'https://api.openai.com/v1' };
  for (const [k, base] of Object.entries(P)) {
    const key = process.env[k]; if (!key) { console.log(k, '없음'); continue; }
    try { const r = await fetch(base + '/models', { headers: { Authorization: 'Bearer ' + key } }); const j = await r.json(); const ids = (j.data || []).map(m => m.id); console.log(k, 'HTTP', r.status, '모델', ids.length, '|', (k === 'NVIDIA_API_KEY' || k === 'GROQ_API_KEY' ? ids : ids.filter(m => /mistral|medium|astra|gpt-5|gemini-3/i.test(m))).join(', ')); } catch (e) { console.log(k, '실패', e.message); }
  }
  const key = process.env.NVIDIA_API_KEY;
  if (key) for (const model of []) {
    const r = await fetch('https://integrate.api.nvidia.com/v1/chat/completions', { method: 'POST', headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + key }, body: JSON.stringify({ model, messages: [{ role: 'user', content: '한 단어로 답해: 안녕' }], max_tokens: 20 }) });
    const j = await r.json().catch(() => ({})); console.log('시험 호출', model, r.status, (j.choices?.[0]?.message?.content || JSON.stringify(j).slice(0, 160)));
  }
})();
