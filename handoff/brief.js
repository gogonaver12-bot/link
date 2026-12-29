// 깃허브 AI가 일을 시작할 때 읽는 것: 인수인계 지침, 역할 글, 장부, 맞는 스킬. 원본은 비공개 저장소에 있고 여기엔 잠근 묶음(library.age)만 온다.
const BIG = ['gemini', 'geminiflash', 'nvidia', 'chatgpt'];   // 한 번에 많이 읽을 수 있는 AI. 나머지(Groq 무료)는 1분에 읽는 양이 작아 줄인 판을 준다
const flat = s => String(s).replace(/[^가-힣A-Za-z0-9]/g, '');
const roleOf = job => job.role === 'text' ? 'writer' : 'coder';
const cut = (s, n) => s.length <= n ? s : s.slice(0, n).replace(/\n[^\n]*$/, '') + '\n(뒤는 줄임)';

const skillList = lib => Object.entries(lib.skills).map(([n, s]) => `- ${n}: ${s.desc.slice(0, 90)}`).join('\n');
const pickPrompt = (lib, job) => `스킬 목록에서 아래 일의 질을 가장 올려 줄 스킬을 고른다. 하나는 반드시 고르고(딱 맞지 않으면 방법을 옮겨 쓸 수 있는 것), 둘째와 셋째는 정말 도움이 될 때만 더한다. 숫자를 채우려고 상관없는 것을 고르지 않는다.\n답은 스킬 이름만 한 줄에 하나씩.\n\n[할 일]\n${job.title}\n${job.task.slice(0, 1500)}\n\n[스킬 목록]\n${skillList(lib)}`;
// AI가 못 고르면 할 일의 낱말이 가장 많이 겹치는 스킬 하나. 스킬 없이는 시작하지 않는다.
function nearest(lib, job) {
  const words = [...new Set((job.title + ' ' + job.task).match(/[가-힣]{2,}|[A-Za-z]{4,}/g) || [])].map(w => w.toLowerCase().slice(0, /[가-힣]/.test(w) ? 2 : 9));
  const score = ([n, s]) => { const d = (n + ' ' + s.desc).toLowerCase(); return new Set(words.filter(w => d.includes(w))).size; };
  return Object.entries(lib.skills).sort((a, b) => score(b) - score(a)).slice(0, 1).map(x => x[0]);
}
const readPick = (lib, text) => [...new Set(text.split('\n').map(l => l.replace(/^[\s\-*\d.)`]+|[`*:].*$/g, '').trim()).filter(n => Object.hasOwn(lib.skills, n)))].slice(0, 3);

function brief(lib, job, names, ai, role = roleOf(job)) {
  if (!lib) return '';
  const big = BIG.includes(ai), mid = ai === 'nvidia', each = mid ? 3000 : big ? 9000 : Math.floor(2400 / Math.max(1, names.length));   // nvidia는 길면 200초를 넘겨 끊긴다
  return `[인수인계 지침]\n${big ? lib.guide : lib.rules}\n\n[네 역할]\n${lib.roles[role]}\n`
    + (big && role !== 'review' ? `\n[AI끼리 나눈 역할]\n${lib.ai_roles}\n\n[장부: 지금 상태. 다른 일은 건드리지 않는다]\n${cut(lib.now, mid ? 2500 : 7000)}\n` : '')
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
module.exports = { nearest, brief, pickPrompt, readPick, proof, PROOF, roleOf, BIG };
