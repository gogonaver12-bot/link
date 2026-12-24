// 잠긴 게임 묶음을 풀어 크롬에서 직접 해 보고, 결과도 잠가서만 내보낸다. 평문·키는 찍지 않는다.
const fs=require('fs'),path=require('path'),os=require('os');const {spawnSync}=require('child_process');const L=require('../game-studio/lib');
const T=fs.mkdtempSync(path.join(os.tmpdir(),'g-')),id=L.deriveIdentity(process.env.LOCK_SEED);
const env={...process.env};delete env.LOCK_SEED;
fs.writeFileSync(path.join(T,'p.tgz'),L.run('age',['-d','-i','-',path.join(__dirname,'locked','pack.age')],id+'\n'));
L.run('tar',['xzf',path.join(T,'p.tgz'),'-C',T]);const out=path.join(T,'out');
const r=spawnSync('node',[path.join(T,'pack','play.js'),out],{env:{...env,NODE_PATH:path.join(__dirname,'node_modules')},timeout:32*60000,maxBuffer:1<<26});
fs.mkdirSync(out,{recursive:true});fs.writeFileSync(path.join(out,'run.txt'),`status ${r.status}\n${r.stdout||''}\n${r.stderr||''}`);
const rv=path.join(T,'pack','review.js');if(fs.existsSync(rv)){const q=spawnSync('node',[rv,out],{env,timeout:6*60000,maxBuffer:1<<26});fs.appendFileSync(path.join(out,'run.txt'),`\nreview ${q.status}\n${q.stderr||''}`);}
const tgz=spawnSync('tar',['czf','-','-C',T,'out'],{maxBuffer:1<<28}).stdout;
const enc=L.lock(tgz,fs.readFileSync(path.join(__dirname,'locked','reply.txt'),'utf8').trim());if(!L.isLocked(enc))throw new Error('NOT_LOCKED');
fs.writeFileSync(path.join(__dirname,'locked','out.age'),enc);console.log('끝: 상태',r.status);
