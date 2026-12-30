// 올리기 화면: 연결된 채널만 고르고, 방금 이은 채널도 바로 나오고, 아동용 고르기가 되는지: node app/tests/test_upload_sheet.js
const fs=require('fs'), vm=require('vm'), assert=require('assert'), path=require('path');
const ids=new Map(), store=new Map([['gh_token','t']]);
const el=()=>({hidden:false,innerHTML:'',textContent:'',value:'',style:{},dataset:{},classList:{toggle(){},add(){},remove(){}},setAttribute(){},removeAttribute(){},querySelector(){return null},querySelectorAll(){return []},focus(){},appendChild(){},remove(){}});
const doc={querySelector(s){return ids.has(s)?ids.get(s):s.includes(' ')?null:(ids.set(s,el()),ids.get(s))},querySelectorAll(){return []},createElement:()=>el(),addEventListener(){},body:el(),documentElement:el(),hidden:false,title:''};
const C={console,document:doc,btoa,atob,URL,location:{hostname:'x',pathname:'/link/app/',hash:'#home',protocol:'http:',replace(){}},history:{replaceState(){}},navigator:{},localStorage:{getItem:k=>store.get(k)||null,setItem:(k,v)=>store.set(k,v),removeItem:k=>store.delete(k)},sessionStorage:{getItem(){return null},setItem(){}},window:{addEventListener(){},scrollTo(){}},setInterval(){},setTimeout(){},clearTimeout(){},fetch:async()=>({ok:false,status:404}),TextEncoder};
vm.createContext(C); vm.runInContext(fs.readFileSync(path.join(__dirname,'../app.js'),'utf8'),C);
const run=s=>vm.runInContext(s,C); C.sent=[]; C.toasts=[];
run(`UPCH=${JSON.stringify(JSON.parse(fs.readFileSync(path.join(__dirname,'../../data/upload_channels.json'),'utf8')).channels)};
 UPORDER=['kstory','beatmachine','blocksull','beatscience','bodyscience','longform','horror','clouder']; SECRETS={};
 UPCHSTATUS={kstory:{connected:true,can_upload:true,checked_at:'2026-12-30T03:00:00Z'},blocksull:{connected:false,checked_at:'2026-12-30T03:00:00Z'},longform:{connected:false,checked_at:'2026-12-30T03:00:00Z'}};
 UPQ={items:[{id:'a',source:'kstory',title:'가',status:'ready',video_url:'v',kind:'long',ask_kids:true},{id:'b',source:'blocksull',title:'나',status:'ready',video_url:'v'}]};
 gh=async(u,o)=>{sent.push(JSON.parse(o.body).inputs);return{}}; toast=t=>toasts.push(t); closeSheet=()=>{}; render=()=>{};`);
(async()=>{
 const a=run("upSheet('a')"), b=run("upSheet('b')");
 assert(/pill accent" data-upch="kstory"/.test(a)); assert(a.includes('data-upkids="no"') && a.includes('롱폼'));
 assert(!/data-upch="blocksull"/.test(b) && /data-ytc="blocksull"/.test(b) && /data-upch="kstory"/.test(b) && !/pill accent/.test(b),'끊긴 채널은 연결 단추로'); assert(!b.includes('data-upkids'));
 assert(/data-ytc="longform"/.test(a) && /data-ytc="horror"/.test(a) && !/data-upch="horror"/.test(a),'한 번도 안 이은 채널은 고를 수 없음'); assert(!/dot_ja/.test(a));
 run("callSet({url:'',done:{longform:{title:'x',id:'y',at:Date.now()}},skip:[]})"); assert(/data-upch="longform"/.test(run("upSheet('a')")),'방금 이은 채널은 바로 고를 수 있음');
 run("UPCHSTATUS.longform={connected:false,checked_at:new Date(Date.now()+9e4).toISOString()}"); assert(/data-ytc="longform"/.test(run("upSheet('a')")),'나중 확인 결과가 우선');
 ids.set('#upTitle',{value:'가'}); ids.set('#upGo',el());
 await run("upGo('a')"); assert.strictEqual(C.sent.length,0); 
 ids.set('#upChSeg .accent',{dataset:{upch:'kstory'}}); await run("upGo('a')"); assert.strictEqual(C.sent.length,0); assert(/아동용/.test(C.toasts.at(-1)));
 ids.set('#upKidsSeg .accent',{dataset:{upkids:'no'}}); await run("upGo('a')"); assert.deepStrictEqual({...C.sent[0]},{action:'upload',item:'a',channel:'kstory',kids:'no'});
 console.log('upload-sheet OK');
})().catch(e=>{console.error(e);process.exitCode=1});
