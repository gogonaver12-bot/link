// 깃허브 AI가 일을 시작할 때 읽는 것: 인수인계 지침, 역할 글, 장부, 맞는 스킬. 원본은 비공개 저장소에 있고 여기엔 잠근 묶음(library.age)만 온다.
const BIG = ['gemini', 'geminiflash', 'nvidia', 'chatgpt'];   // 한 번에 많이 읽을 수 있는 AI. 나머지(Groq 무료)는 1분에 읽는 양이 작아 줄인 판을 준다
const flat = s => String(s).replace(/[^가-힣A-Za-z0-9]/g, '');
const roleOf = job => job.role === 'text' ? 'writer' : 'coder';
const cut = (s, n) => s.length <= n ? s : s.slice(0, n).replace(/\n[^\n]*$/, '') + '\n(뒤는 줄임)';

const skillList = lib => Object.entries(lib.skills).map(([n, s]) => `- ${n}: ${s.desc.slice(0, 90)}`).join('\n');
const pickPrompt = (lib, job) => `스킬 목록에서 아래 일을 잘하는 데 꼭 필요한 스킬만 고른다. 많아야 3개. 상관없는 것을 억지로 고르지 않는다. 맞는 것이 없으면 "없음"만.\n답은 스킬 이름만 한 줄에 하나씩.\n\n[할 일]\n${job.title}\n${job.task.slice(0, 1500)}\n\n[스킬 목록]\n${skillList(lib)}`;
const readPick = (lib, text) => [...new Set(text.split('\n').map(l => l.replace(/^[\s\-*\d.)`]+|[`*:].*$/g, '').trim()).filter(n => Object.hasOwn(lib.skills, n)))].slice(0, 3);

function brief(lib, job, names, ai, role = roleOf(job)) {
  if (!lib) return '';
  const big = BIG.includes(ai), each = big ? 9000 : Math.floor(2400 / Math.max(1, names.length));
  return `[인수인계 지침]\n${big ? lib.guide : lib.rules}\n\n[네 역할]\n${lib.roles[role]}\n`
    + (big && role !== 'review' ? `\n[AI끼리 나눈 역할]\n${lib.ai_roles}\n\n[장부: 지금 상태. 다른 일은 건드리지 않는다]\n${cut(lib.now, 7000)}\n` : '')
    + names.map(n => `\n[스킬 ${n}: 읽고 규칙을 실제로 쓴다]\n${cut(lib.skills[n].body, each)}\n`).join('') + '\n';
}
const PROOF = names => names.length ? `\n그리고 맨 앞에 스킬을 읽고 썼다는 기록을 붙인다. 스킬마다 한 줄, 따옴표 안은 스킬 글에서 글자 그대로 옮긴 규칙 한 문장:\n===READ===\n스킬이름 | "스킬 글에서 그대로 옮긴 규칙" | 결과 어디에 어떻게 썼는지\n===END===` : '';

// 옮긴 문장이 진짜 스킬 글에 있는지 본다. 안 읽고 읽었다고 하면 여기서 걸린다.
function proof(lib, names, text) {
  const m = /^\W*===READ===\s*\n([\s\S]*?)^===END===/m.exec(text), out = [];
  for (const l of (m?.[1] || '').split('\n')) {
    const n = names.find(x => l.includes(x)), q = /["“”]([^"“”]{6,})["“”]/.exec(l)?.[1];
    if (n && q && flat(q).length >= 8 && flat(lib.skills[n].body).includes(flat(q))) out.push({ skill: n, quote: q, how: l.split('|').pop().trim().slice(0, 300) });
  }
  return out;
}
module.exports = { brief, pickPrompt, readPick, proof, PROOF, roleOf, BIG };
