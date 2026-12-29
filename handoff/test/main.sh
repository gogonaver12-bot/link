#!/usr/bin/env bash
# run.js의 main()을 가짜 AI로 처음부터 끝까지: 검수할 AI가 막혔다가 풀리면 만들어 둔 초안이 합격까지 가는가. (age, node 필요)
set -euo pipefail
export SIM=$(mktemp -d) LOCK_SEED=testseedtestseedtestseedtestseedtestseed; S=$SIM/gs D=$SIM/d; mkdir -p "$S" "$D/queue" "$D/out"
R=$(cd "$(dirname "$0")/../.." && pwd); cp -r "$R/game-studio" "$R/handoff" "$S/"; git init -q "$S"
S=$S D=$D node -e "
const {S,D}=process.env,L=require(S+'/game-studio/lib'),fs=require('fs'),me=L.recipientOf(L.deriveIdentity(process.env.LOCK_SEED)),w=(f,o)=>fs.writeFileSync(D+'/'+f,L.lock(JSON.stringify(o),me));
fs.writeFileSync(S+'/game-studio/recipient.txt',me+'\n');
w('brain.age',{guide:'g',rules:'r',now:'n',ai_roles:'x',roles:{writer:'w',coder:'c',review:'v',split:'s'}});w('skills.age',{'hook-a':{desc:'d',body:'첫 문장은 반드시 사건 한가운데서 시작한다.'}});
w('queue/j1.age',{title:'t',role:'text',task:'x',outputs:['j1.md']});fs.writeFileSync(D+'/state.json',JSON.stringify({jobs:{j1:{tries:0,status:'todo',rev:5}}}));"
echo '{}' > "$SIM/ev.json"
run() { : > "$SIM/env"; HANDOFF_DIR=$D GITHUB_EVENT_PATH=$SIM/ev.json GITHUB_ENV=$SIM/env GIT_BEAT=0 node -r "$S/handoff/test/stub.js" "$S/handoff/run.js" > "$SIM/log" || { cat "$SIM/log"; exit 1; }; }
is() { node -e "const j=JSON.parse(require('fs').readFileSync('$D/state.json')).jobs.j1; if(!($1)){console.error('다름:',process.argv[1],j);process.exit(1)}" "$2"; }
export MODE=norev; run; is "j.status==='unreviewed'&&j.tries===0" "검수를 못 받은 건 실패로 안 셈"; run; run
grep -q CHAIN_WAIT=600 "$SIM/env"; [ "$(ls "$D/out" | grep -c '\.v')" = 1 ]          # 쉬었다 다시 부르고, 같은 초안을 쌓지 않음
export MODE=; run; is "j.status==='done'&&j.ai!==j.reviewer" "검수할 AI가 돌아오면 합격까지"
! grep -rl "한국어로 쓴 글" "$D" "$SIM/log"; echo "모두 통과"
