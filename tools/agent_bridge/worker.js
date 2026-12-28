#!/usr/bin/env node
"use strict";
const fs=require("node:fs"), B=require("../../app/agent-bridge.js");
async function main(){
  const argv=process.argv.slice(2),cmd=argv.shift();
  const opt={};
  for(let i=0;i<argv.length;i+=2){
    if(!/^--(?:repo|agent|worker|id|status|result-file)$/.test(argv[i])||argv[i+1]===undefined)throw Error("잘못된 옵션");
    opt[argv[i].slice(2)]=argv[i+1];
  }
  const token=process.env.JARVIS_BRIDGE_GITHUB_TOKEN;
  if(!token)throw Error("전용 비공개 저장소에 대한 제한된 GitHub 인증을 안전한 환경 변수로 설정하세요.");
  async function request(path,options={}){
    const r=await fetch("https://api.github.com"+path,{...options,redirect:"error",headers:{Accept:"application/vnd.github+json",Authorization:"Bearer "+token,"X-GitHub-Api-Version":"2022-11-28",...(options.body?{"Content-Type":"application/json"}:{})}});
    if(!r.ok)throw Error(String(r.status)+" GitHub 요청 실패");
    return r.status===204?null:r.json();
  }
  const c=B.client(request,opt.repo);
  let result;
  if(cmd==="list")result=(await c.list()).filter(j=>!opt.agent||j.agent===opt.agent);
  else if(cmd==="claim")result=await c.claim(opt.id,opt.agent,opt.worker);
  else if(cmd==="report")result=await c.report(opt.id,opt.worker,opt.status,fs.readFileSync(opt["result-file"],"utf8"));
  else throw Error("list / claim / report 명령만 지원합니다. 자동 명령 실행 기능은 없습니다.");
  process.stdout.write(JSON.stringify(result,null,2)+"\n");
}
main().catch(e=>{process.stderr.write(String(e.message).slice(0,200)+"\n");process.exitCode=1;});
