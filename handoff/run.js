// Actions 안에서만 돎. Claude가 조용하면 잠긴 할 일을 풀어 다른 AI에게 맡기고, 시험하고, 다른 AI가 검수한 뒤 결과를 다시 잠가 남긴다.
// 공개 로그라서 순번·AI 이름·상태만 찍는다. 내용·제목·오류 본문은 찍지 않는다.
const fs = require('fs'), os = require('os'), path = require('path');
const { spawnSync } = require('child_process');
const L = require('../game-studio/lib');
const { AI, askChain, askOne, listModels, LEFT } = require('../game-studio/run');
const B = require('./brief');
const E = process.env, D = E.HANDOFF_DIR || __dirname, say = s => console.log(s);
const SILENT_MIN = 90, MAX_TRIES = 3, MAX_JOBS = 8, BUDGET_MS = 25 * 60000, ROUNDS = 4, LANES = 2;

// 역할별 순서(R15: 한 일은 한 AI만). 앞이 막히면 다음 AI가 같은 일을 이어받는다. 만든 AI는 검수를 못 한다.
const CHAIN = {
  code: ['chatgpt', 'gemini', 'geminiflash', 'nvidia', 'qwen', 'gptoss'],
  text: ['nvidia', 'qwen', 'geminiflash', 'gptoss'],
  review: ['gptoss', 'qwen', 'nvidia', 'geminiflash', 'gemini'],
};

// 실력 시험(2026-12-29)에서 그 종류의 일을 기준만큼 해낸 AI에게만 맡긴다. 순서표는 배울 것과 함께 잠겨서 온다(school.age). 다 막히면 못하는 AI에게 넘기지 않고 기다린다.
const chainOf = (lib, job, kind = B.kindOf(job)) => { const r = (lib?.route?.[kind] || []).filter(a => Object.hasOwn(AI, a)); return r.length ? r : CHAIN[kind === 'review' ? 'review' : job.role] || CHAIN.code; };

// 사용량 90%를 넘기면 limit_until까지는 Claude가 아직 움직여도 다른 AI가 맡는다.
const RE_ISO = /^\d{4}-\d\d-\d\dT\d\d:\d\d(:\d\d(\.\d+)?)?(Z|[+-]\d\d:\d\d)$/;
function setLimit(state, v, now = Date.now()) {
  if (v === 'off') { delete state.limit_until; return; }
  const t = RE_ISO.test(v) ? Date.parse(v) : NaN;
  if (!(t > now && t < now + 8 * 864e5)) throw new Error('BAD_LIMIT_TIME');
  state.limit_until = new Date(t).toISOString();
}
function claudeAlive(state, gitBeat, now = Date.now()) {
  if (Date.parse(state.limit_until || 0) > now) return false;
  const last = Math.max(Date.parse(state.beat || 0) || 0, (Number(gitBeat) || 0) * 1000);
  return now - last < SILENT_MIN * 60000;
}
// PC나 Claude가 올린 한도 표시(signal.json). 시각만 들어 있다. 이상한 값이면 무시한다.
function readSignal(state, text, now = Date.now()) {
  try {
    const s = JSON.parse(text); if (!(Date.parse(s.at) > (Date.parse(state.signal_at) || 0))) return false;   // 이미 본 표시
    state.signal_at = new Date(Date.parse(s.at)).toISOString(); setLimit(state, s.limit_until, now); return true;
  } catch { return false; }
}
// 한도가 가까운 AI는 막히기 전에 뒤로 뺀다: 남은 횟수 15% 아래, 또는 한 시간 안에 두 번 막힘(한도·시간 초과).
const near = (u, now = Date.now()) => !!u && now - Date.parse(u.at || 0) < 3600e3 && ((u.left ?? 1) < 0.15 || (u.stuck || 0) >= 2);
function count(state, ai, r) {
  const u = (state.usage ||= {})[ai] ||= {}; if (Date.now() - Date.parse(u.at || 0) > 3600e3) u.stuck = 0;
  u.at = new Date().toISOString(); u.stuck = r.text ? 0 : [429, 413, 503, 'timeout'].includes(r.why) ? (u.stuck || 0) + 1 : u.stuck || 0;
  if (r.model in LEFT) u.left = Math.round(LEFT[r.model] * 100) / 100;
}
// 일 여러 개를 동시에 할 때 서로 다른 AI에게 간다: 지금 일하는 AI와 한도가 가까운 AI는 뒤로.
function spreader(state, one = askOne, chainFn = askChain) {
  const busy = new Map();
  return (chain, prompt, _used, no, _ask, wait, dead) => {
    const late = new Set(chain.filter(a => busy.get(a) || near(state.usage?.[a])));
    if (chain.some(a => near(state.usage?.[a]) && !dead?.has(a))) say(`${no}번: 한도가 가까운 AI는 뒤로 미룸`);
    const ask = async ai => {
      busy.set(ai, (busy.get(ai) || 0) + 1);
      try { const r = await one(ai, typeof prompt === 'function' ? prompt(ai) : prompt); count(state, ai, r); return r; } finally { busy.set(ai, busy.get(ai) - 1); }
    };
    return chainFn(chain, prompt, late, no, ask, wait, dead);
  };
}

// 지금 할 수 있는 일. 기본은 넣자마자 시작(이 줄에 든 일은 이 AI들만 하므로 Claude와 안 겹침).
// wait: Claude가 멈췄을 때만. repeat: 다른 일이 다 떨어졌을 때 하는 '늘 있는 일'(남은 횟수). 대기열이 비어 그냥 끝나는 걸 막는다.
const ready = (state, ids, alive = false) => {
  const ok = ids.filter(id => { const j = state.jobs[id] || {}; return !['done', 'taken'].includes(j.status) && (j.tries || 0) < MAX_TRIES && !(alive && (j.wait || j.repeat)); });
  const once = ok.filter(id => !state.jobs[id]?.repeat); return once.length ? once : ok;
};

function parseFiles(text, allowed) {
  const out = {}; const re = /^===FILE ([^\n=]+?)===\s*\n([\s\S]*?)(?:^===END===\s*$|(?=^===(?:FILE |READ===))|(?![\s\S]))/gm; let m;   // 끝 표시를 빼먹어도 받는다
  while ((m = re.exec(text))) if (allowed.includes(m[1].trim())) out[m[1].trim()] = m[2].replace(/^```\w*\n|^```\s*$/gm, '');
  return out;
}
const BANNED = /\bprocess\b|CHECK_OK|globalThis|child_process|require\(\s*['"](?:node:)?(fs|net|http|https|os|vm|worker_threads)['"]|\beval\s*\(|new Function|import\s*\(/;

// 시험이 없는 글: 한국어로 쓰라는데 영어로 쓴 것, 너무 짧은 것은 기계가 먼저 거른다. lang: 'en'이면 한국어 검사는 뺀다.
function checkText(job, out) {
  const t = Object.values(out).join('\n'), ko = (t.match(/[가-힣]/g) || []).length, en = (t.match(/[A-Za-z]/g) || []).length;
  if (t.trim().length < (job.min_chars || 300)) return { ok: false, why: '짧음', log: '너무 짧음' };
  if (/[\u4e00-\u9fff\u3040-\u30ff]/.test(t)) return { ok: false, why: '한자 섞임', log: '한자나 일본 글자가 섞임. 쉬운 한국어로 바꾼다' };
  if (/\(\?\)/.test(t)) return { ok: false, why: '덜 쓴 곳', log: '"(?)"처럼 정하지 않고 넘어간 곳이 있음. 하나로 정해서 쓴다' };
  if (job.lang !== 'en' && ko * 3 < en) return { ok: false, why: '영어가 많음', log: '한국어로 써야 할 칸을 영어로 씀. 영어를 내라고 한 칸만 영어로' };
  return { ok: true, log: '자동 시험 없음(초안)' };
}

// AI가 쓴 코드는 인터넷·키가 없는 상자 안에서만 돌린다.
function check(job, files) {
  const d = fs.mkdtempSync(path.join(os.tmpdir(), 'ho-'));
  for (const [n, c] of Object.entries({ ...files, ...(job.files || {}), ...(job.check_files || {}) })) {
    if (!/^[\w.-]+$/.test(n)) throw new Error('BAD_FILE_NAME'); fs.writeFileSync(path.join(d, n), c);
  }
  fs.chmodSync(d, 0o755);
  const box = E.HANDOFF_NO_DOCKER ? ['timeout', ['60', 'node', job.check], { cwd: d, env: { PATH: E.PATH } }]
    : ['timeout', ['90', 'docker', 'run', '--rm', '--network', 'none', '--memory', '512m', '--cpus', '1', '--pids-limit', '64', '--read-only', '--user', '65534', '-v', d + ':/w:ro', '-w', '/w', 'node:22-alpine', 'node', job.check], { env: { PATH: E.PATH, HOME: os.tmpdir() } }];
  const r = spawnSync(box[0], box[1], { ...box[2], encoding: 'utf8', maxBuffer: 1 << 24 });
  return { ok: r.status === 0 && /CHECK_OK\s*$/.test(r.stdout || ''), log: ((r.stdout || '') + (r.stderr || '')).slice(-2500) };
}

// 판정 줄에 '합격' 두 글자 말고 다른 말이 섞이면 불합격으로 본다. 글은 조건표에 '어김'이 하나라도 있으면 불합격.
const passed = (review, text) => { const l = review.trim().split('\n'); return /^[^가-힣A-Za-z]*합격[^가-힣A-Za-z]*$/.test(text ? l.pop() : l[0]) && !(text && /어김/.test(review)); };

const show = (out, n = 9000) => Object.entries(out).map(([k, s]) => `--- ${k}\n${s}`).join('\n').slice(0, n);
const FMT = outs => `[답 형식] 설명 없이 파일마다 정확히:\n===FILE 이름===\n(파일 전체 내용)\n===END===\n낼 파일: ${outs.join(', ')}`;

// 큰 일 나누기: 먼저 겹치지 않는 몫을 정하고, 몫마다 다른 AI가 동시에 한다. 끝난 몫은 바로 저장해서, 끊기면 다음 AI는 남은 몫만 한다.
async function doParts(job, lib, names, carry, no, ask, save) {
  const N = job.split, file = job.outputs[0], dead = new Set(), P = carry.parts ||= {};
  if (!carry.scopes) {
    const p = await ask(CHAIN.text, ai => `${B.brief(lib, job, [], ai, 'split')}[나눌 일]\n${job.task}\n\n정확히 ${N}몫으로 나눈다. 답은 한 줄에 한 몫씩, 다른 말 없이:\n몫1: 번호 1~5, 맡을 영역과 다룰 것\n몫2: 번호 6~10, 맡을 영역과 다룰 것`, new Set(), no, undefined, 30000, dead);
    if (!p.text) return 'blocked';
    const s = [...p.text.matchAll(/^\W*몫\s*(\d+)\s*[:：]\s*(.{8,})$/gm)].map(m => m[2].trim());
    if (s.length !== N) return null;                       // 못 나누면 한 AI가 통째로
    carry.scopes = s; save();
  }
  say(`${no}번: ${N}몫으로 나눔`);
  await Promise.all(carry.scopes.map(async (scope, i) => {
    if (P[i]) return;
    const a = await ask(chainOf(lib, job), ai => `${B.brief(lib, job, names, ai)}너는 큰 일의 한 몫만 한다. 다른 몫은 다른 AI가 지금 하고 있다. 네 영역 밖은 쓰지 않는다.\n\n[전체 일]\n${job.task}\n\n[네 몫]\n${scope}\n\n[남의 몫 — 겹치면 안 됨]\n${carry.scopes.filter((_, j) => j !== i).join('\n')}\n\n${FMT([file])}\n네 몫의 항목만 쓴다. 머리말과 전체 제목은 쓰지 않는다.${B.PROOF(names)}`, new Set(), no, undefined, 30000, dead);
    const t = a.text && parseFiles(a.text, [file])[file];
    if (t) { P[i] = { ai: a.ai, model: a.model, text: t.trim(), used: lib ? B.proof(lib, names, a.text) : [] }; save(); }
    say(`${no}번: 몫 ${i + 1} ${t ? a.ai + ' 끝' : '남음'}`);
  }));
  const got = carry.scopes.map((_, i) => P[i]);
  return got.every(Boolean) ? got : 'blocked';
}

// 실력 시험: 문제마다 정해진 AI 한 곳에만 묻는다(다음 AI로 안 넘김). 답은 하나씩 바로 저장해서 끊겨도 남은 문제만 한다.
async function doExam(job, lib, carry, no, save, one = askOne, until = Infinity, wait = 65000) {
  const got = carry.answers ||= {}, by = {};
  for (const it of job.exam) (by[it.lane || it.model || it.ai] ||= []).push(it);
  await Promise.all(Object.values(by).map(async items => {
    for (const it of items) { const ai = it.ai, t1 = Date.now();
      if (got[it.id]?.text || (got[it.id]?.miss || 0) >= 2) continue;
      if (it.list) { got[it.id] = { text: (await listModels(ai)).join('\n') || '없음' }; save(); continue; }
      const head = B.brief(lib, job, (it.skills || []).filter(n => Object.hasOwn(lib?.skills || {}, n)), ai, it.role || 'writer', it.lesson || '');
      let r; for (let k = 0; k < 6; k++) { if (Date.now() > until) return; r = await one(ai, (it.bare ? '' : head) + it.prompt, undefined, it.model, it.ms); if (r.text || ![429, 503, 'timeout'].includes(r.why) || (r.why === 'timeout' && k > 0)) break; await new Promise(z => setTimeout(z, wait)); }
      got[it.id] = r.text ? { text: r.text, model: r.model, sec: Math.round((Date.now() - t1) / 1000) } : { why: r.why, miss: (got[it.id]?.miss || 0) + 1 }; save(); say(`${no}번 시험: ${ai} ${r.text ? '답함' : '못 함 (' + r.why + ')'}`);
    }
  }));
  const left = job.exam.filter(it => !got[it.id]?.text && (got[it.id]?.miss || 0) < 2).length;
  return left ? { status: 'blocked' } : { status: 'done', exam: true, files: { 'answers.json': JSON.stringify(got, null, 1) } };
}

async function doJob(job, context, no, ask = askChain, runCheck = check, { lib = null, carry = {}, save = () => {}, until = Infinity } = {}) {
  const files = Object.entries(job.files || {}).map(([n, c]) => `\n\n[파일 ${n}]\n${c}`).join('');
  const makers = new Set(carry.makers || []), dead = new Set(), tried = [];
  let fb = '', last = null, lost = '', names = [], ready = null, chain = chainOf(lib, job);
  if (lib) {                                               // 스킬 고르기: 목록을 먼저 읽고 맞는 것만. 고른 것은 남겨서 다음 AI도 같은 것을 읽는다
    names = (carry.skills || job.skills || []).filter(n => Object.hasOwn(lib.skills, n)).slice(0, 3);   // 그 사이 없어진 스킬은 빼고
    if (!names.length) { const p = await ask(['gptoss', 'geminiflash', 'qwen', 'nvidia'], B.pickPrompt(lib, job), new Set(), no, undefined, 30000, dead); names = p.text ? B.readPick(lib, p.text) : []; if (!names.length) names = B.nearest(lib, job); }
    carry.skills = names;
    save(); say(`${no}번: 지침, 역할 글, 스킬 ${names.length}개를 읽고 시작`);
  }
  // 만들거나 검수할 때마다 바로 남긴다: 언제 끊겨도 다음 AI는 거기서부터. 만든 AI는 모두 적어 두어 나중에도 자기 것을 검수하지 않는다.
  const keepLast = pending => { carry.makers = [...makers]; carry.last = { files: last.files, log: last.log, review: last.review, checked: last.checked, ai: last.ai, model: last.model, used: last.used, ...(pending && { pending: true }) }; save(); };
  const over = r => {
    if (r.status === 'done') { for (const k of ['last', 'parts', 'scopes', 'used']) delete carry[k]; carry.makers = []; } else carry.makers = [...makers];
    const l = carry.last;
    carry.note = { by: [...makers], did: r.status === 'done' ? '끝' : l ? '만들었지만 ' + (l.pending ? '검수할 AI가 막힘' : (l.checked ? '검수' : '시험') + '에서 걸림') : carry.parts ? `${Object.keys(carry.parts).length}/${job.split}몫 끝` : '시작 못 함', next: r.status === 'done' ? 'Claude가 읽고 고르기' : l ? (l.pending ? '검수만 하기' : '걸린 곳만 고치기') : '남은 몫부터' };
    save(); return { ...r, tried, makers: [...makers], read: lib ? { guide: true, role: B.roleOf(job), skills: names, used: r.used || [] } : undefined, note: carry.note }; };
  const base = ai => `${B.brief(lib, job, names, ai)}${context}\n\n너는 멈춘 Claude 대신 아래 일 하나만 이어서 한다. 기획·숫자·범위는 바꾸지 않는다. 더 나은 생각은 맨 끝 "제안:" 한 줄로만.\n\n[할 일]\n${job.task}${files}\n\n${FMT(job.outputs)}${B.PROOF(names)}`;
  // 앞 AI가 하다 만 것이 있으면 처음부터가 아니라 거기서부터
  if (carry.last?.pending) { const l = carry.last; ready = { ai: l.ai, model: l.model, out: l.files, used: l.used, whole: true }; say(`${no}번: 만든 것은 있어서 검수부터`); }
  else if (carry.last) { const l = carry.last; fb = `\n\n[앞의 AI가 여기까지 함. ${l.checked ? '검수' : '시험'}에서 걸린 곳을 고쳐서 파일 전체를 다시]\n${show(l.files, 1e6)}\n[걸린 이유]\n${(l.checked ? l.review : l.log || '').slice(0, 1800)}`; say(`${no}번: 앞 AI가 하던 데서 이어서`); }
  else if (job.split > 1 && job.outputs.length === 1) {
    const g = await doParts(job, lib, names, carry, no, ask, save);
    if (g === 'blocked') return over({ status: 'blocked' });
    if (g) { g.forEach(x => makers.add(x.ai)); carry.used = g.flatMap(x => x.used); ready = { ai: [...new Set(g.map(x => x.ai))].join('+'), model: g.map(x => x.model).join('+'), out: { [job.outputs[0]]: g.map(x => x.text).join('\n\n') + '\n' }, used: carry.used }; }
  }
  if (ready && !ready.whole) {                         // 전체를 봐야 하는 것(추천, 고르기)은 합친 뒤에 만든 AI 하나가 쓴다
    const t = await ask([...makers], ai => `${B.brief(lib, job, [], ai)}아래는 여러 AI가 나눠 만든 것을 합친 글이다. [할 일]이 전체를 놓고 하라고 한 것(추천 하나, 가장 좋은 짝, 이유 같은 것)만 쓴다. 이미 있거나 그런 것이 없으면 "없음"만. 항목을 다시 쓰지 않는다.\n\n[할 일]\n${job.task}\n\n[합친 글]\n${show(ready.out, 12000)}`, new Set(), no, undefined, 30000, dead);
    const end = t.text && (parseFiles(t.text, job.outputs)[job.outputs[0]] || t.text.replace(/^===.*===\s*$/gm, '')).trim();
    if (end && !/^[^가-힣A-Za-z0-9]*없음[^가-힣A-Za-z0-9]*$/.test(end)) { ready.out[job.outputs[0]] += '\n' + end + '\n'; say(`${no}번: 합친 뒤 고르기까지 끝`); }
  }
  for (let round = 1; round <= ROUNDS; round++) {
    // 같은 AI가 두 번 실패하면 그 AI는 빼고 다음 AI가 이어받음
    if (round === 3 && last) chain = chain.filter(a => a !== last.ai);
    if (Date.now() > until) { say(`${no}번: 시간이 다 돼 한 데까지 남김`); return over({ status: 'blocked' }); }
    // 고치는 건 이미 만들어 본 AI가 먼저: 검수할 AI를 남겨 둔다
    if (makers.size) chain = [...chain.filter(a => makers.has(a)), ...chain.filter(a => !makers.has(a))];
    const a = ready || await ask(chain, ai => base(ai) + fb, new Set(), no, undefined, 30000, dead);
    tried.push(...(a.tried || []));
    if (!a.text && !a.out) return over(last || lost ? { status: 'failed', ...last } : { status: 'blocked' });   // 만들어 봤다가 떨어진 건 실패로 센다
    if (!ready) makers.add(a.ai);
    const out = a.out || parseFiles(a.text, job.outputs), miss = job.outputs.filter(n => !out[n]), used = a.used || (lib ? B.proof(lib, names, a.text) : []); ready = null;
    let c = { ok: false, log: '' };
    if (miss.length) c = { ok: false, why: '파일 빠짐', log: '빠진 파일: ' + miss.join(', ') };
    else if (names.length && !used.length && !a.whole) c.why = '스킬 쓴 기록 없음', c.log = '스킬을 읽고 쓴 기록(===READ===)이 없거나, 따옴표 안이 스킬 글에 없는 문장이다. 스킬 글에서 글자 그대로 옮기고, 그 규칙을 결과에 실제로 쓴다.';
    else if (Object.entries(out).some(([n, s]) => /\.(c|m)?js$/.test(n) && BANNED.test(s))) c.log = '금지된 기능(파일·인터넷·프로세스)을 썼음';
    else if (!job.check) c = checkText(job, out);   // 글 초안은 검수만. 확정은 Claude나 민님이
    else c = runCheck(job, out);
    say(`${no}번: ${round}회째 ${a.ai} → 시험 ${c.ok ? (job.check ? '통과' : '없음(초안)') : '실패' + (c.why ? ` (${c.why})` : '')}${names.length ? `, 스킬 쓴 기록 ${used.length}개` : ''}`);
    // 파일이 빠진 답은 앞의 초안을 덮지 않는다
    if (miss.length && (last?.files || carry.last?.files)) { if (!last) last = { ...carry.last }; last.round = round; if (!fb.includes('[바로 앞 답]')) fb += `\n[바로 앞 답] ${c.log}. 답 형식을 꼭 지킨다.`; continue; }
    last = { ai: a.ai, model: a.model, files: out, log: c.log, checked: c.ok, round, used };
    if (!c.ok) { if (!miss.length) keepLast(); fb = `\n\n[직전 답이 시험에서 떨어짐. 고쳐서 파일 전체를 다시]\n${show(out, 1e6)}\n[시험 결과]\n${c.log}`; if (miss.length) last = null, lost = c.log; continue; }
    keepLast(true);
    const rv = await ask(chainOf(lib, job, 'review').filter(x => !makers.has(x) && !(AI[x]?.pref || []).includes(last.model)), ai => `${B.brief(lib, job, names, ai, 'review')}너는 검수만 한다. 새로 만들지 않는다. 아래 결과가 할 일의 조건을 지켰는지 본다. ${job.check ? '자동 시험은 통과했다. 시험을 속이는 코드인지, 할 일과 어긋난 곳이 있는지 본다.' : '글 초안이라 자동 시험이 없다. 할 일의 조건(개수, 칸, 언어, 길이, 금지)을 하나씩 결과와 맞춰 본다. 하나라도 어겼거나, 틀린 사실을 맞다고 썼거나, 서로 비슷한 항목이 있거나, 이야기의 앞뒤가 안 맞거나, 까닭 없이 일어나는 일이나 뜻 모를 문장이 있으면 불합격. 그런 문장을 찾으면 그대로 옮겨 적는다.'} 취향 문제로 떨어뜨리지 않는다.\n${job.check ? '첫 줄에 "합격" 또는 "불합격"만 쓰고, 다음 줄부터 이유를 3줄 안으로.' : '먼저 조건마다 "조건 - 지킴/어김 - 근거"를 한 줄씩 쓰고, 맨 마지막 줄에 "합격" 또는 "불합격"만 쓴다.'}\n\n[할 일]\n${job.task}\n\n[결과]\n${show(out, 1e6)}`, new Set(), no, undefined, 30000, dead);
    last.reviewer = rv.ai || null; last.review = rv.text || '검수할 AI가 모두 막힘';
    const pass = passed(last.review, !job.check);
    last.draft = !job.check;
    say(`${no}번: 검수 ${rv.ai || '없음'} → ${rv.text ? (pass ? '합격' : '불합격') : '못 함'}`);
    if (pass) return over({ status: 'done', ...last });
    if (!rv.text) return over({ status: 'unreviewed', ...last });
    keepLast();
    fb = `\n\n[직전 답은 시험을 통과했지만 검수에서 떨어짐. 고쳐서 파일 전체를 다시]\n${show(out, 1e6)}\n[검수 의견]\n${last.review.slice(0, 1500)}`;
  }
  return over({ status: 'failed', ...(last || { log: lost }) });
}

async function main() {
  const id = L.deriveIdentity(E.LOCK_SEED), me = L.recipientOf(id);
  if (fs.readFileSync(path.join(__dirname, '../game-studio/recipient.txt'), 'utf8').trim() !== me) throw new Error('LOCK_KEY_CHANGED');
  const sf = path.join(D, 'state.json'), state = JSON.parse(fs.readFileSync(sf, 'utf8'));
  const names = d => fs.readdirSync(path.join(D, d)).filter(f => f.endsWith('.age')).map(f => f.slice(0, -4)).sort();
  const input = JSON.parse(fs.readFileSync(E.GITHUB_EVENT_PATH, 'utf8')).inputs || {};
  if (input.reply_to) {                       // Claude가 돌아와 결과를 받아 감: 새 열쇠로 다시 잠가 내보냄
    if (!L.RE_RECIPIENT.test(input.reply_to)) throw new Error('BAD_REPLY_TO');
    const out = {}; for (const n of names('out')) out[n] = JSON.parse(L.unlockFile(path.join(D, 'out', n + '.age'), id));
    const s = L.lock(JSON.stringify(out), input.reply_to); if (!L.isLocked(s)) throw new Error('NOT_LOCKED');
    return say(s.trim());
  }
  if (input.limit_until) { setLimit(state, input.limit_until); fs.writeFileSync(sf, JSON.stringify(state, null, 1) + '\n'); say('한도 표시: ' + (state.limit_until || '풀림')); if (!state.limit_until) return; }
  // 표시는 어떤 실행이든 읽는다: 밀려서 취소된 실행이 있어도 다음 실행이 본다.
  const gf = path.join(D, 'signal.json');
  if (fs.existsSync(gf) && readSignal(state, fs.readFileSync(gf, 'utf8'))) { fs.writeFileSync(sf, JSON.stringify(state, null, 1) + '\n'); say('한도 표시 받음: ' + (state.limit_until || '풀림')); }
  const force = String(input.force) === 'true', chain = Number(input.chain) || 0;
  const alive = !force && claudeAlive(state, E.GIT_BEAT);
  if (!ready(state, names('queue'), alive).length) return say(alive ? 'Claude가 일하는 중이고 맡은 일도 없음' : '남은 할 일 없음');
  say(force ? 'Claude가 직접 넘김' : alive ? '맡은 일 하기' : Date.parse(state.limit_until || 0) > Date.now() ? '한도 표시가 있어 이어받음' : 'Claude가 조용해서 이어받음');
  const context = fs.existsSync(path.join(D, 'context.age')) ? L.unlockFile(path.join(D, 'context.age'), id) : '';
  // 저장 단계의 rebase에서 state.json이 겹치면 두 쪽을 합친다 (그 사이 Claude가 할 일을 더 넣은 경우)
  for (const [k, v] of [['merge.hostate.driver', 'node handoff/merge-state.js %O %A %B'], ['user.name', 'handoff-bot'], ['user.email', 'actions@users.noreply.github.com']]) spawnSync('git', ['-C', path.join(__dirname, '..'), 'config', k, v]);
  const open = f => fs.existsSync(path.join(D, f)) ? JSON.parse(L.unlockFile(path.join(D, f), id)) : null, brain = open('brain.age'), skills = open('skills.age'), school = open('school.age');
  const lib = brain && skills ? { ...brain, ...school, skills } : null;                 // brain: 지침·역할 글·장부(넘길 때마다 새로) / skills: 스킬 글 / school: 배울 것과 맡길 순서
  say(lib ? `인수인계 지침, 역할 글 ${Object.keys(lib.roles).length}개, 장부, 스킬 ${Object.keys(lib.skills).length}개를 준비함` : '읽을 묶음이 없음');
  const write = (f, o) => { const s = L.lock(JSON.stringify(o), me); if (!L.isLocked(s)) throw new Error('NOT_LOCKED'); fs.writeFileSync(path.join(D, 'out', f + '.age'), s); };
  const keep = () => fs.writeFileSync(sf, JSON.stringify(state, null, 1) + '\n');
  const t0 = Date.now(), seen = new Set(), ask = spreader(state); let n = 0, moved = 0;
  const lane = async () => {
    for (;;) {
      const q = ready(state, names('queue').filter(x => !seen.has(x)), alive)[0];
      if (!q || n >= (Number(input.max) || MAX_JOBS) || Date.now() - t0 > BUDGET_MS) return;
      seen.add(q); const no = ++n, s = state.jobs[q] = state.jobs[q] || { tries: 0 }; let r, job, waited, carry = {};
      try {
        job = JSON.parse(L.unlockFile(path.join(D, 'queue', q + '.age'), id));
        const cf = path.join(D, 'out', q + '.carry.age'); if (fs.existsSync(cf)) { const c = JSON.parse(L.unlockFile(cf, id)); if ((c.rev || 0) === (s.rev || 0)) carry = c; }   // 새로 넣은 일이면 옛 초안은 안 봄
        carry.rev = s.rev || 0;
        if (s.repeat) {                         // 되풀이하는 일: 앞에 나온 것과 겹치지 않게 보여 준다
          const old = names('out').filter(x => x.startsWith(q + '.v')).slice(-3).map(x => Object.values(JSON.parse(L.unlockFile(path.join(D, 'out', x + '.age'), id)).files || {}).join('\n')).join('\n').slice(-7000);
          if (old) job.task += `\n\n[이미 나온 것 — 겹치면 불합격. 전혀 다른 것으로]\n${old}`;
        }
        const had = Object.keys(carry.parts || {}).length; waited = carry.last?.pending;
        const opt = { save: () => write(q + '.carry', carry), until: t0 + BUDGET_MS + 6 * 60000 }, answered = Object.keys(carry.answers || {}).length;
        r = job.exam ? await doExam(job, lib, carry, no, opt.save, askOne, opt.until) : await doJob(job, context, no, ask, check, { lib, carry, ...opt });
        if (Object.keys(carry.answers || {}).length > answered) moved++;
        if (r.status === 'unreviewed') {              // 만든 것은 있고 검수할 AI만 막힘: 실패로 안 세고 기다린다. 여섯 번 기다려도 안 되면 Claude가 검수
          s.waits = (s.waits || 0) + 1; if (s.waits >= 6) s.tries = MAX_TRIES; if (!waited || r.round > 1) moved++;
        } else if (r.status !== 'blocked') { s.tries++; moved++; } else if (Object.keys(carry.parts || {}).length > had) moved++;   // 모두 막힌 건 실패로 안 셈
      } catch { s.tries = job ? (s.tries || 0) + 1 : MAX_TRIES; s.status = 'broken'; moved++; keep(); say('망가진 할 일 하나를 건너뜀'); continue; }   // 하나가 망가져도 뒤의 일은 한다
      Object.assign(s, { status: r.status, ai: r.ai || null, reviewer: r.reviewer || null, at: new Date().toISOString() });
      if (r.status === 'blocked') { s.status = s.tries ? 'failed' : 'todo'; keep(); say(`${no}번: 모두 막힘, 한 데까지 남기고 다음에 이어서`); continue; }   // 앞서 만든 결과를 덮지 않음
      if (r.status === 'unreviewed' && waited && r.round === 1) { keep(); say(`${no}번: 아직 검수할 AI가 없음`); continue; }   // 같은 초안을 또 쌓지 않음
      write(`${q}.v${1 + Math.max(0, ...names('out').filter(x => x.startsWith(q + '.v')).map(x => +x.slice(q.length + 2) || 0))}`, { title: job.title, ...r });   // 판마다 따로 남김
      if (r.status === 'done' && s.repeat) { s.repeat--; if (s.repeat) Object.assign(s, { status: 'todo', tries: 0 }); else delete s.repeat; }
      keep(); say(`${no}번: 끝 (${r.status})`);
    }
  };
  await Promise.all(Array.from({ length: LANES }, lane));   // 일 여러 개를 서로 다른 AI가 동시에
  // 남았으면 다음 실행을 스스로 부른다. 모두 막혔으면 10분 쉬고 최대 3번. 그래도 막히면 예약이 다시 본다.
  const left = ready(state, names('queue'), alive).length, next = moved ? 0 : chain + 1;
  if (left && next <= 3 && E.GITHUB_ENV) { fs.appendFileSync(E.GITHUB_ENV, `CHAIN=${next}\nCHAIN_WAIT=${moved ? 0 : 600}\nCHAIN_FORCE=${force}\n`); say(`남은 일 ${left}개: 이어서 계속`); }
}
module.exports = { chainOf, doExam, near, spreader, passed, claudeAlive, setLimit, readSignal, ready, parseFiles, doJob, check, BANNED };
if (require.main === module) main().catch(e => { say('::error::실패 ' + (/^[A-Z_]+$/.test(e.message) ? e.message : e.name)); process.exit(1); });
