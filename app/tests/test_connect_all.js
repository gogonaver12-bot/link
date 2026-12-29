// '채널 한 번에 연결' 전체 흐름을 가짜 구글로 끝까지 눌러 본다: node app/tests/test_connect_all.js
const fs=require('fs'), vm=require('vm'), assert=require('assert'), path=require('path');
const root=path.resolve(__dirname,'../..'), ids=new Map(), H={click:[],input:[]}, storage=new Map([['gh_token','t']]);
const el=(id='')=>({id,hidden:false,innerHTML:'',textContent:'',value:'',style:{},dataset:{},classList:{toggle(){},add(){},remove(){}},setAttribute(){},removeAttribute(){},querySelector(){return null},querySelectorAll(){return []},focus(){},appendChild(){},remove(){},scrollTop:0});
const doc={querySelector(s){if(!ids.has(s))ids.set(s,el(s));return ids.get(s)},querySelectorAll(){return []},createElement:()=>el(),addEventListener(n,f){(H[n]=H[n]||[]).push(f)},body:el(),documentElement:el(),hidden:false,title:''};
const C={console,document:doc,btoa,atob,location:{hostname:'x',pathname:'/link/app/',hash:'#home',protocol:'http:',replace(){}},history:{replaceState(){}},navigator:{},localStorage:{getItem:k=>storage.get(k)||null,setItem:(k,v)=>storage.set(k,v),removeItem:k=>storage.delete(k)},sessionStorage:{getItem(){return null},setItem(){}},window:{addEventListener(){},scrollTo(){}},setInterval(){},setTimeout(){},clearTimeout(){},TextEncoder,AbortSignal,URL,Date,Promise,
 nacl:{box:{keyPair:()=>({publicKey:new Uint8Array(32),secretKey:new Uint8Array(32)})}},
 fetch:async u=>{const f=u.replace(/^.*\/main\//,'').replace(/^\.\.\//,'').split('?')[0];try{const d=fs.readFileSync(path.join(root,f),'utf8');return{ok:true,text:async()=>d,json:async()=>JSON.parse(d)}}catch{return{ok:false,status:404}}}};
vm.createContext(C); vm.runInContext(fs.readFileSync(path.join(root,'app/app.js'),'utf8'),C);
const run=s=>vm.runInContext(s,C), log=[], secrets={}; C.log=log; C.secrets=secrets; C.who=null;
const flush=async()=>{for(let i=0;i<50;i++)await new Promise(r=>setImmediate(r))};
(async()=>{
 await run('load(true)');
 run(`gh=async(u,o)=>{log.push(JSON.parse(o.body).inputs.action);return{}}; refreshSecrets=async()=>{SECRETS={}}; putSecret=async(n,v)=>{secrets[n]=v};
  sealOpen=(s)=>s; openSheet=(h)=>{last=h}; toast=(t)=>{log.push('toast '+t)};
  ytcRun=async(step,P,code)=>{log.push(step+' '+P.ch); return step==='start'?{ok:true,sealed:{url:'https://accounts.google.com/o/oauth2/v2/auth?client_id=c&state='+P.req}}:who.bad?{ok:false,error:who.bad}:{ok:true,sealed:{refresh_token:'rt-'+P.ch,channel_title:who.title,channel_id:who.id}}}; var last='';`);
 assert(run('connectCard(true)').includes('채널 한 번에 연결')); assert(run('viewUpload()').includes('data-callopen')); assert(run('viewHome()').includes('data-callopen'));
 await run('callOpen()'); assert(/앱 게시/.test(run('last')) && /auth\/audience/.test(run('last')));
 const order=run('callList()'); assert.strictEqual(order.length,8); assert.strictEqual(order[0],'kstory');
 const paste=async(who)=>{C.who=who;const P=JSON.parse(storage.get('ytconnect'));ids.get('#callCode')||doc.querySelector('#callCode');ids.get('#callCode').value='http://localhost/?state='+P.req+'&code=4/0abcDEF&scope=x';await run('callFinish()');await flush();};
 await run('callStep()'); assert(/1\/8/.test(run('last')) && /스위치극장/.test(run('last')));
 const st=new URL(JSON.parse(storage.get('ytconnect')).url).searchParams.get('state'); assert.strictEqual(st,JSON.parse(storage.get('ytconnect')).req);
 await run('callStep()'); assert.strictEqual(new URL(JSON.parse(storage.get('ytconnect')).url).searchParams.get('state'),st,'앱에 돌아와도 같은 주소');
 await paste({bad:"고른 채널이 'Bit science'이에요. '스위치극장' 채널이 아니라서 저장하지 않았어요"}); assert(/저장하지 않았어요/.test(run('last')) && /1\/8/.test(run('last')) && !secrets.YT_REFRESH_KSTORY);
 ids.get('#callCode').value='http://localhost/?state=old&code=4/0abcDEF'; await run('callFinish()'); assert(!secrets.YT_REFRESH_KSTORY,'앞 채널 주소는 안 받음');
 for(let i=0;i<order.length;i++){ assert(run('last').includes((i+1)+'/8'),'차례 '+order[i]);
  if(order[i]==='horror'){await paste({title:'롱폼',id:'UC-longform'});assert(/방금/.test(run('last'))&&!secrets.YT_REFRESH_HORROR,'겹친 채널 거절');}
  if(order[i]==='bodyscience'){run('(()=>{const A=callGet();A.skip.push("bodyscience");callSet(A);ytcSet(null)})()');await run('callStep()');continue;}
  await paste({title:'이름 '+order[i],id:'UC-'+order[i]}); assert.strictEqual(secrets['YT_REFRESH_'+order[i].toUpperCase()],'rt-'+order[i]); }
 assert(/7개 채널을 연결했어요/.test(run('last')));
 assert.strictEqual(log.filter(x=>x.startsWith('start')).length,1,'구글 주소 만들기는 한 번만');
 assert(!log.includes('upload')&&log.filter(x=>x==='check').length===7,'올리기는 부르지 않고 확인만');
 assert(![...storage.values()].some(v=>/rt-/.test(v)),'연결 키는 폰에 안 남음');
 console.log('connect-all OK',Object.keys(secrets).length);
})().catch(e=>{console.error(e);process.exitCode=1});
