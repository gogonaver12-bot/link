const test=require("node:test"),assert=require("node:assert/strict"),B=require("../app/agent-bridge.js");
function mock(privateRepo=true) {
  const files=new Map(); let calls=[], count=0;
  async function request(path,opt={}) {
    calls.push([path,opt.method||"GET"]);
    if(path==="/repos/owner/private") return {private:privateRepo,visibility:privateRepo?"private":"public",default_branch:"main",permissions:{push:true}};
    if(path.includes("/contents/")&&!opt.method) {
      const name=path.split("/contents/")[1].split("?")[0];
      if(name===B.DIR) {if(!files.size)throw Error("404 not found");return [...files.keys()].map(name=>({type:"file",name:name.split("/").pop()}));}
      if(!files.has(name))throw Error("404 not found");return files.get(name);
    }
    if(opt.method==="PUT") {
      const name=path.split("/contents/")[1], j=JSON.parse(opt.body);
      if(files.has(name)&&files.get(name).sha!==j.sha)throw Error("409 conflict");
      files.set(name,{sha:"s"+(++count),encoding:"base64",content:j.content});return {};
    }
    throw Error("unexpected request "+path);
  }
  return {request,calls,files};
}
test("queue → claim → report, Hangul, no second claim",async()=>{
 const m=mock(), c=B.client(m.request,"owner/private");
 assert.deepEqual(await c.list(),[]);
 const j=await c.enqueue({agent:"muse",channel:"beatmachine",task:"지퍼 원리 구독 개선 조사"});
 assert.equal((await c.list())[0].task,j.task);
 await assert.rejects(c.claim(j.id,"codex","w1"),/배정/);
 await c.claim(j.id,"muse","w1");
 await assert.rejects(c.claim(j.id,"muse","w2"),/배정/);
 await assert.rejects(c.report(j.id,"w2","done","결과"),/담당/);
 assert.equal((await c.report(j.id,"w1","done","검증 완료")).status,"done");
 assert.equal((await c.list())[0].result,"검증 완료");
});
test("public queue is rejected before writing",async()=>{
 const m=mock(false),c=B.client(m.request,"owner/private");
 await assert.rejects(c.enqueue({agent:"muse",channel:"general",task:"test"}),/비공개/);
 assert.equal(m.calls.filter(x=>x[1]==="PUT").length,0);
});
test("bad input, secret pattern and unsupported AI blocked",async()=>{
 const m=mock(),c=B.client(m.request,"owner/private");
 assert.throws(()=>B.repoName("../no/../x"));
 await assert.rejects(c.enqueue({agent:"unknown",channel:"general",task:"test"}),/선택/);
 await assert.rejects(c.enqueue({agent:"muse",channel:"general",task:"ghp_abcdefghijklmnop"}),/인증정보/);
 assert.equal(m.calls.length,0);
});
