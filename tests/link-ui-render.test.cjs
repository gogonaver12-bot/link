// Offline render regression test. No API calls or browser installation needed.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const nodes=new Map(),events={};const stub=()=>({hidden:true,style:{},dataset:{},classList:{toggle(){},add(){},remove(){}},setAttribute(){},removeAttribute(){},focus(){}});
const document={querySelector(sel){if(!nodes.has(sel))nodes.set(sel,stub());return nodes.get(sel)},querySelectorAll(){return []},addEventListener(k,fn){(events[k]??=[]).push(fn)},documentElement:stub(),body:stub()};
const context=vm.createContext({console,document,window:{addEventListener(){}},location:{hash:'#home',hostname:'localhost',protocol:'http:',pathname:'/app/'},localStorage:{getItem(){return null},setItem(){},removeItem(){}},setInterval(){},setTimeout(){},TextEncoder,AbortSignal});
const source=fs.readFileSync('app/app.js','utf8').split('\napplyTheme();')[0];
const init=`D={company:'LINK',updated:new Date().toISOString(),errors:[],providers:[{connected:true}],budget:{today:0,daily:0},money:{revenue:8,profit:5},ideas:[{status:'active'}],team:[{avg:8}],reports:[{file:'reports/test.md',title:'결과 보고서'}],runs:[],videos:[],previews:[]};
HANDOFF={beat:new Date().toISOString(),jobs:{ok:{status:'done',ai:'Codex'},bad:{status:'failed',ai:'Claude'},todo:{status:'todo'},taken:{status:'taken'}}};
UPCH=[{key:'beatmachine',name:'비트머신',sources:['dot']},{key:'blocksull',name:'블록sull',sources:['blocksull']}];
UPQ={items:[{id:'one',status:'failed',channel:'beatmachine',title:'실패',source:'dot',description:'x',error:'uploadLimit'},{id:'two',status:'ready',channel:'blocksull',title:'대기',source:'blocksull',description:'x'},{id:'three',status:'uploading',channel:'beatmachine',title:'전송',source:'dot'},{id:'four',status:'uploaded',channel:'blocksull',title:'완료',source:'blocksull',stats:{at:'2026-12-28',views:100,likes:10,comments:1}}]};`;
vm.runInContext(source+'\n'+init,context);const run=code=>vm.runInContext(code,context);
const home=run('viewHome()');assert.match(home,/home-layout/);assert.equal((home.match(/class="bigbtn"/g)||[]).length,8);assert.match(home,/class="todo tap"/);assert.match(home,/영상 업로드 오류 1건/);assert.match(home,/<a class="row tap report-row"/);assert.match(home,/AI 인계 실패·차단 1건/);run('paintStatus()');assert.match(nodes.get('#statusbar').innerHTML,/업로드 오류 1건/);assert.doesNotMatch(nodes.get('#statusbar').innerHTML,/기록상 오류 없음/);console.log('PASS home dashboard actions, priority and statusbar consistency');
const handoff=run('viewHandoff()');assert.equal((handoff.match(/class="row task-row"/g)||[]).length,4);assert.ok(handoff.indexOf('>bad<')<handoff.indexOf('>ok<'));assert.match(handoff,/Meta Muse/);const only=run('handoffFilter="done"; viewHandoff()');assert.equal((only.match(/class="row task-row"/g)||[]).length,1);assert.match(only,/>ok</);assert.match(run('handoffFilter="blocked"; viewHandoff()'),/선택한 상태의 작업이 없어요/);assert.match(run('HANDOFF=null; viewHandoff()'),/확인하지 못했어요/);console.log('PASS handoff status sorting, filtering, unavailable state');
const up=run('upQueueBlock()');assert.match(up,/3 \/ 3편 표시/);assert.match(up,/up-fail-beatmachine/);assert.match(up,/up-ready-blocksull/);assert.match(up,/disabled>결과 대기/);const ready=run('uploadFilter="ready";upQueueBlock()');assert.match(ready,/1 \/ 3편 표시/);assert.doesNotMatch(ready,/up-fail-beatmachine/);const none=run('uploadChannel="beatmachine";upQueueBlock()');assert.match(none,/0 \/ 3편 표시/);assert.match(none,/선택한 조건/);assert.match(run('uploadFilter="all";uploadChannel="all";viewVideos()'),/<button class="vcard tap"/);console.log('PASS upload status + channel filtering, duplicate guard and keyboard preview');
const html=fs.readFileSync('app/index.html','utf8'),sw=fs.readFileSync('app/sw.js','utf8');for(const asset of html.match(/(?:style\.css|app\.js|agent-bridge\.js)\?v=\d+/g))assert.ok(sw.includes(asset),`offline cache misses ${asset}`);assert.match(html,/id="statusbar"/);assert.match(sw,/jarvis-v48/);console.log('PASS versioned offline assets and statusbar');

// 채널 관리 화면
run(`UPCH=[{key:'beatmachine',name:'비트머신',sources:['dot'],publish:{tz:'Asia/Seoul',slots:['19:30','21:00']}},{key:'blocksull',name:'블록sull',sources:['blocksull'],publish:{tz:'Asia/Seoul',slots:['19:30']}},{key:'newch',name:'새 채널',sources:['newch']},{key:'dot_ja',name:'준비 중',sources:['dot_ja'],pending:true}];
UPCHSTATUS={beatmachine:{connected:true,can_upload:true},blocksull:{connected:true,can_upload:true},newch:{connected:false}};
UPQ={items:[{id:'p1',status:'ready',title:'<b>첫 영상</b>',source:'dot',description:'x',video_url:'https://x/v.mp4'},{id:'p2',status:'ready',title:'둘째',source:'dot',description:'x',thumb_url:'https://x/t.jpg'},{id:'d1',status:'uploaded',title:'오늘 것',source:'blocksull',uploaded_at:new Date().toISOString(),youtube_id:'abc'},{id:'d2',status:'ready',title:'다음 것',source:'blocksull',description:'x'}]};
CPLAN={updated:new Date().toISOString(),channels:{beatmachine:{subs:12,subs_week:3,median:700,compared:10,spread:7,best:{title:'지퍼',views:1196},picks:[{id:'p2',reason:'이유'},{id:'p1',reason:''}],lessons:[{text:'고칠 점 <i>',why:'근거'}]}}};
VCOMMENTS=[{cid:'c1',video_id:'v',channel:'beatmachine',title:'t',draft:'<script>x</script>'}];`);
let hub=run('viewChannels()');
assert.match(hub,/오늘 확인할 영상 1편/);assert.match(hub,/둘째/);assert.match(hub,/오늘 올렸어요/);assert.match(hub,/data-ytc="newch"/);assert.doesNotMatch(hub,/준비 중/);
assert.doesNotMatch(hub,/<script>x|<b>첫|점 <i>/);assert.match(hub,/7<small>\/10편/);assert.match(hub,/\+3/);
assert.match(run(`VNOTES={p2:{note:'느리게'}};viewChannels()`),/첫 영상/);assert.match(run(`noteSheet('p2')`),/느리게/);
assert.match(run(`hubMore.add('blocksull');viewChannels()`),/다음 것/);
const at=(iso)=>`Date.parse('${iso}')`;
assert.equal(run(`new Date(nextSlot('beatmachine',${at('2026-12-29T05:00:00Z')})).toISOString()`),'2026-12-29T10:30:00.000Z');
assert.equal(run(`UPQ.items.push({id:'z',status:'uploaded',source:'dot',publish_at:'2026-12-29T10:30:00Z',uploaded_at:'2026-12-29T01:00:00Z'});new Date(nextSlot('beatmachine',${at('2026-12-29T05:00:00Z')})).toISOString()`),'2026-12-29T12:00:00.000Z');
assert.equal(run(`new Date(slotTime({y:2026,m:12,d:29},'19:00','America/New_York')).toISOString()`),'2026-12-30T00:00:00.000Z');
assert.equal(run(`new Date(slotTime({y:2027,m:7,d:1},'19:00','America/New_York')).toISOString()`),'2027-07-01T23:00:00.000Z');
assert.equal(run(`nextSlot('newch')`),0);
const sheet=run(`upSheet('p1')`);assert.match(sheet,/id="upBook"/);assert.match(sheet,/에 공개로 올리기/);assert.match(sheet,/고쳐 주세요/);assert.doesNotMatch(run(`upSheet('d1')`),/id="upBook"/);
assert.match(run(`CPLAN=null;VCOMMENTS=[];viewChannels()`),/성적은 다음 새로고침/);
// 예약 버튼: 적힌 시각과 보낸 시각이 늘 같고, 시각이 지나면 보내지 않고 새 시각을 보여 준다
nodes.set('#upBook',{dataset:{},classList:{toggle(){}},hidden:false,textContent:''});nodes.set('#upTitle',{value:'첫 영상'});nodes.set('#upChSeg .accent',{dataset:{upch:'beatmachine'}});
(async()=>{
 run(`UPQ.items=[{id:'p1',status:'ready',title:'첫 영상',source:'dot',description:'x'}];UP_PENDING.clear();var sent=[];gh=async(p,o)=>{sent.push(JSON.parse(o.body).inputs);return null};store.get=(k)=>k==='gh_token'?'t':'';closeSheet=()=>{};render=()=>{};toast=()=>{};`);
 const shown=run(`paintBook('beatmachine')`);await run(`upGo('p1',true)`);
 assert.equal(run('sent.length'),1);assert.equal(Date.parse(run('sent[0].publish_at')),shown);
 await run(`upGo('p1',true)`);assert.equal(run('sent.length'),1);
 run(`UPQ.items=[{id:'p2',status:'ready',title:'첫 영상',source:'dot',description:'x'}]`);
 assert.notEqual(run(`paintBook('beatmachine')`),shown);            // 보낸 시각은 다른 영상에 안 줌
 nodes.get('#upBook').dataset.slot=String(shown);await run(`upGo('p2',true)`);
 assert.equal(run('sent.length'),1);assert.notEqual(Number(nodes.get('#upBook').dataset.slot),shown);
 console.log('PASS booked time equals shown time, no double send');
})().catch(e=>{console.error(e);process.exitCode=1});
console.log('PASS channel hub: picks, notes, slots, schedule button, escaping, empty state');
