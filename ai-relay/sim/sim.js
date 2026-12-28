// AI 시청자 예상 (공개된 영상만). 키는 Actions 시크릿에서만 읽고 출력·저장하지 않음. 실제 성적은 여기에 두지 않음.
// 쓰기: node ai-relay/sim/sim.js <videos|forecast> [제미나이 반복] [그록 반복]
const fs = require('fs'), path = require('path');
const D = __dirname, OUT = path.join(D, '..', 'out'); fs.mkdirSync(OUT, { recursive: true });
const [mode = 'videos', gN = '1', qN = '2'] = process.argv.slice(2);
const items = JSON.parse(fs.readFileSync(path.join(D, 'items.json'))), T = fs.readFileSync(path.join(D, 'viewer.md'), 'utf8');
const zz = s => new Promise(r => setTimeout(r, s * 1000)), t0 = Date.now(), late = () => Date.now() - t0 > 24 * 60e3;
const gKeys = [process.env.GEMINI_API_KEY, process.env.GOOGLE_AI_API_KEY].filter(Boolean);
const G = ['gemini-3-flash-preview', 'gemini-flash-latest', 'gemini-2.5-flash'];
const parse = t => { try { return JSON.parse(t.slice(t.indexOf('{'), t.lastIndexOf('}') + 1)); } catch { return null; } };
const res = []; const save = () => fs.writeFileSync(path.join(OUT, `sim_${mode}.json`), JSON.stringify(res));
async function gemini(parts, tag) {
  for (const model of G) for (const [i, key] of gKeys.entries()) for (let a = 0; a < 2; a++) {
    if (late()) return;
    try {
      const r = await fetch(`https://generativelanguage.googleapis.com/v1beta/models/${model}:generateContent`, { method: 'POST', signal: AbortSignal.timeout(150e3), headers: { 'Content-Type': 'application/json', 'x-goog-api-key': key },
        body: JSON.stringify({ contents: [{ parts }], generationConfig: { responseMimeType: 'application/json' } }) });
      if (!r.ok) { const m = ((await r.json().catch(() => ({}))).error || {}).message || ''; console.log(`gemini ${tag.n} ${model} key${i + 1} HTTP ${r.status} ${m.replace(/\s+/g, ' ').slice(0, 140)}`); if (a === 0 && [429, 500, 503].includes(r.status)) { await zz(25); continue; } break; }
      const j = await r.json(), o = parse((j.candidates?.[0]?.content?.parts || []).map(p => p.text || '').join(''));
      if (o) { res.push({ ai: 'gemini', model, ...tag, out: o }); save(); return; }
      console.log(`gemini ${tag.n} ${model} bad json`);
    } catch (e) { console.log(`gemini ${tag.n} ${model} ${e.name}`); }
  }
}
async function groq(prompt, tag) {
  for (const model of ['openai/gpt-oss-120b', 'llama-3.3-70b-versatile']) for (let a = 0; a < 3; a++) {
    if (late()) return;
    try {
      const r = await fetch('https://api.groq.com/openai/v1/chat/completions', { method: 'POST', signal: AbortSignal.timeout(90e3), headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + process.env.GROQ_API_KEY },
        body: JSON.stringify({ model, messages: [{ role: 'user', content: prompt }], response_format: { type: 'json_object' } }) });
      if (!r.ok) { console.log(`groq ${tag.n} ${model} HTTP ${r.status}`); if (r.status === 429) { await zz(40); continue; } if (r.status === 400) continue; break; }
      const o = parse((await r.json()).choices[0].message.content || ''); if (o) { res.push({ ai: 'groq', model, ...tag, out: o }); save(); return; }
    } catch (e) { console.log(`groq ${tag.n} ${e.name}`); }
  }
}
(async () => {
  if (mode === 'forecast') {
    const p = fs.readFileSync(path.join(D, 'forecast.md'), 'utf8');
    await Promise.all([(async () => { for (let k = 0; k < +gN; k++) await gemini([{ text: p }], { n: 'forecast', run: k }); })(), (async () => { for (let k = 0; k < +qN; k++) await groq(p, { n: 'forecast', run: k }); })()]);
  } else if (mode === 'rank') {   // 한 번에 보고 순위만. 순서를 매번 섞음
    const p = fs.readFileSync(path.join(D, 'rank.md'), 'utf8'), mix = a => a.map(v => [Math.random(), v]).sort((x, y) => x[0] - y[0]).map(x => x[1]);
    const late5 = ['50pHXh6YQzw', 'MnyWGv7OcnY', '_DqSAoQePSE', 'YmkQrARt1fg', 'ikUNrhijAUU'], S = [items.filter(v => !late5.includes(v.id)), items.filter(v => late5.includes(v.id))];
    await Promise.all([
      (async () => { for (let k = 0; k < +gN; k++) for (const [i, set] of S.entries()) { const m = mix(set); await gemini([...m.flatMap(v => [{ text: `번호 ${v.n} · 제목: ${v.title}` }, { file_data: { file_uri: 'https://www.youtube.com/watch?v=' + v.id } }]), { text: p }], { n: 'rank' + i, run: k }); await zz(20); } })(),
      (async () => { for (let k = 0; k < +qN; k++) for (const [i, set] of S.entries()) { await groq(p + '\n\n' + mix(set).map(v => `### 번호 ${v.n} · 제목: ${v.title} (${v.len}초)\n${v.script}`).join('\n\n'), { n: 'rank' + i, run: k }); await zz(35); } })(),
    ]);
  } else {
    const fill = (v, m, s) => T.replace('{{MODE}}', m).replace('{{TITLE}}', v.title).replace('{{LEN}}', v.len).replace('{{SCRIPT}}', s);
    await Promise.all([
      (async () => { for (let k = 0; k < +gN; k++) for (const v of items) { await gemini([{ file_data: { file_uri: 'https://www.youtube.com/watch?v=' + v.id }, videoMetadata: { fps: 2 } }, { text: fill(v, '첨부한 영상을 화면과 소리까지 직접 보고 답하라.', '') }], { n: v.n, run: k }); await zz(6); } })(),
      (async () => { for (let k = 0; k < +qN; k++) for (const v of items) { await groq(fill(v, '너는 화면을 못 보고 대본만 받았다. 이야기의 힘만 보고 답하라.', '대본(시작 시각):\n' + v.script), { n: v.n, run: k }); await zz(20); } })(),
    ]);
  }
  save(); console.log('answers', res.length); if (!res.length) process.exit(1);
})();
