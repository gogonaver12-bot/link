const fs=require('fs'), vm=require('vm'), assert=require('assert'), path=require('path');
const root=path.resolve(__dirname,'../..');
const html=fs.readFileSync(path.join(root,'app/index.html'),'utf8');
const source=fs.readFileSync(path.join(root,'app/app.js'),'utf8');
const ids=new Map(), handlers=new Map();
function el(id='') {return {id,hidden:false,innerHTML:'',textContent:'',style:{},className:'',dataset:{},classList:{toggle(){},add(){},remove(){}},setAttribute(){},removeAttribute(){},querySelector(){return null},querySelectorAll(){return []},focus(){},appendChild(){},remove(){},scrollTop:0};}
const storage=new Map(), doc={querySelector(s){if(!ids.has(s))ids.set(s,el(s));return ids.get(s)},querySelectorAll(s){return s==='.tabs a'?['home','video','biz','work','more'].map(tab=>({...el(tab),dataset:{tab}})):[]},addEventListener(n,fn){handlers.set(n,fn)},body:el('body'),documentElement:el('root'),hidden:false,title:''};
let failQueue=false, writes=0, reads=0;
const fixtureQueue={items:[
 {id:'fixture-metadata',title:'Metadata test',description:'hello -> world',status:'failed',source:'body',error:'invalidDescription'},
 {id:'fixture-quota',title:'Quota test',description:'ready',status:'failed',source:'whatif_en',error:'uploadLimitExceeded'},
 {id:'fixture-ready',title:'Ready test',description:'fine',status:'ready',source:'body'}]};
const fixtureState={beat:'2026-12-24T20:19:41Z',jobs:{'fixture-done':{status:'done',tries:1,ai:'gemini'},'fixture-failed':{status:'failed',tries:1,ai:'qwen'}}};

const context={console,document:doc,location:{hostname:'gogonaver12-bot.github.io',pathname:'/link/app/',hash:'#home',protocol:'http:',replace(){}},history:{replaceState(){}},navigator:{},localStorage:{getItem(k){return storage.get(k)||null},setItem(k,v){storage.set(k,v)},removeItem(k){storage.delete(k)}},sessionStorage:{getItem(){return null},setItem(){}},window:{addEventListener(){},scrollTo(){}},setInterval(){},setTimeout(){},clearTimeout(){},TextEncoder,AbortSignal,URL,Date,Promise,fetch:async (url,opts)=>{if(opts?.method && opts.method!=='GET'){writes++;throw Error('write blocked')};reads++;let f=url.includes('/handoff/handoff/state.json')?'data/handoff_fixture.json':url.replace(/^.*\/main\//,'').replace(/^\.\.\//,'').split('?')[0];if(failQueue&&f==='data/upload_queue.json')return {ok:false,status:503};let data; if(f==='data/upload_queue.json')data=JSON.stringify(fixtureQueue); else if(f==='data/handoff_fixture.json') data=JSON.stringify(fixtureState); else if(f==='jarvis/pc_tasks.json')data=JSON.stringify({seen:null,tasks:[]}); if(data!==undefined)return {ok:true,text:async()=>data,json:async()=>JSON.parse(data)};try{data=fs.readFileSync(path.join(root,f),'utf8')}catch{return {ok:false,status:404}};return {ok:true,text:async()=>data,json:async()=>JSON.parse(data)}}};
vm.createContext(context);vm.runInContext(source,context,{filename:'app.js'});
const run=s=>vm.runInContext(s,context);
const check=(cond,msg)=>{assert(cond,msg);console.log('PASS',msg)};
(async()=>{
 await run('load(true)');
 check(run('REFRESH_ERRORS.length===0'),'successful independent refresh');
 check(ids.get('#view').innerHTML.includes('영상 업로드 오류 2건'),'home exposes existing errors');
 check((html.match(/data-tab=/g)||[]).length===5,'five bottom navigation tabs');
 const routes=run('Object.keys(PAGE)');
 for(let r of routes){context.location.hash='#'+r;run('render()');check(ids.get('#view').innerHTML.includes('page-'+r),'all route renders: '+r);check(ids.get('#view').innerHTML.includes('<h1'),'heading '+r);}
 context.location.hash='#handoff';run('render()');check(ids.get('#view').innerHTML.includes('fixture-failed')&&ids.get('#view').innerHTML.includes('검수 완료'),'handoff state with safe job labels');
 context.location.hash='#upload';run('render()');
 check(ids.get('#view').innerHTML.includes('먼저 확인할 실패 2편'),'queue status separated');
 check(ids.get('#view').innerHTML.includes('채널 업로드 한도')&&ids.get('#view').innerHTML.includes('설명란 형식'),'real error categories exposed');
 check(run('upSheet("fixture-metadata").includes("유튜브 제한")'),'corrected description preview');
 const testStrings=['a -> b < c > d','a <- b','한'.repeat(2000),'😀'.repeat(1800),'no changes\n'];
 for(const str of testStrings){context._input=str;const out=run('cleanUploadDesc(_input)');check(Buffer.byteLength(out)<=5000&&!/[<>]/.test(out),'safe metadata '+str.slice(0,12));}
 const data=fixtureQueue.items;
 let violations=0;for(const it of data){context._input=it.description;const out=run('cleanUploadDesc(_input)');assert(Buffer.byteLength(out)<=5000&&!/[<>]/.test(out));if(out!==it.description)violations++;}
 console.log('Validated all '+data.length+' descriptions; corrected '+violations);
 failQueue=true;await run('load(false)');check(ids.get('#view').innerHTML.includes('일부 데이터 갱신 실패')&&ids.get('#view').innerHTML.includes('먼저 확인할 실패 2편'),'refresh failure preserves queue and exposes stale state');
 check(writes===0,'no network writes or upload dispatches');
 context.location.hash='#home';run('render()');check(ids.get('#view').innerHTML.includes('마지막 정상 데이터'), 'refresh warning visible on home');
 console.log('All VM app checks passed, reads:',reads);
})().catch(e=>{console.error(e);process.exitCode=1});
