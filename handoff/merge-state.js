// git merge driver: state.json을 할 일 단위로 합친다. %O 공통, %A 위에 올라간 것(여기에 씀), %B 이번 실행 것
const fs = require('fs'), [O, A, B] = process.argv.slice(2, 5).map(f => { try { return JSON.parse(fs.readFileSync(f, 'utf8')); } catch { return {}; } });
const same = (x, y) => JSON.stringify(x) === JSON.stringify(y), pick = (o, a, b) => same(o, b) ? a : b;   // 이번 실행이 바꾼 것만 덮음. rev: 도는 사이에 같은 이름으로 새 일이 들어왔으면 새 일이 이김
const out = {}, jobs = {};
for (const k of new Set([...Object.keys(A), ...Object.keys(B)])) if (k !== 'jobs') { const v = pick(O[k], A[k], B[k]); if (v !== undefined) out[k] = v; }
if (A.beat || B.beat) out.beat = [A.beat, B.beat].filter(Boolean).sort().pop();
for (const k of new Set([...Object.keys(A.jobs || {}), ...Object.keys(B.jobs || {})])) {
  const [o, a, b] = [O, A, B].map(x => x.jobs?.[k]), v = a?.status === 'taken' || (a?.rev || 0) > (b?.rev || 0) ? a : pick(o, a, b); if (v !== undefined) jobs[k] = v;
}
fs.writeFileSync(process.argv[3], JSON.stringify({ ...out, jobs }, null, 1) + '\n');
