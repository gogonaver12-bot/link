// 가짜 AI (인터넷 안 씀). MODE=norev: 검수할 AI가 모두 막힘
const G=require(process.env.SIM + '/gs/game-studio/run');const st=global.setTimeout;global.setTimeout=(f,ms,...a)=>st(f,Math.min(ms,5),...a);
const KO='한국어로 쓴 글입니다. '.repeat(40);
G.askOne=async(ai,p)=>{await new Promise(z=>st(z,3));
 if(p.includes('검수만'))return process.env.MODE==='norev'?{why:429}:{text:'합격',model:'m'};
 if(p.includes('스킬 목록에서'))return{text:'hook-a',model:'m'};
 const o=/낼 파일: (\S+)/.exec(p)?.[1];return{text:'===READ===\nhook-a | "첫 문장은 반드시 사건 한가운데서 시작한다" | x\n===END===\n===FILE '+o+'===\n'+KO+'\n===END===',model:'m'}};
