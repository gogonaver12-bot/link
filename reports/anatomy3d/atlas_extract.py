import json,gzip,numpy as np,re,base64,sys
ROOT='/home/user/ashemag/human-atlas/public/models/'
OUT='/home/user/link/reports/anatomy3d/atlas/'
P=json.load(open(ROOT+'atlas.json'))['parts']
ch={}
def buf(i):
    if i not in ch: ch[i]=gzip.open(ROOT+f'body-{i}.bin.gz').read()
    return ch[i]
def load(p):
    b=buf(p['chunk']);n=p['vertexCount']
    return np.frombuffer(b,np.float32,n*3,p['positions']).reshape(-1,3),np.frombuffer(b,np.uint32,p['indexCount'],p['indices']).reshape(-1,3)
def simp(pos,tri,cell):
    if cell<=0:return pos,tri
    q=np.floor(pos/cell).astype(np.int64);_,inv,cnt=np.unique(q,axis=0,return_inverse=True,return_counts=True);inv=inv.ravel()
    npos=np.zeros((len(cnt),3));np.add.at(npos,inv,pos);npos/=cnt[:,None]
    t=inv[tri];ok=(t[:,0]!=t[:,1])&(t[:,1]!=t[:,2])&(t[:,0]!=t[:,2]);t=t[ok]
    if len(t)==0:return pos,tri
    used=np.unique(t);rm=-np.ones(len(npos),np.int64);rm[used]=np.arange(len(used))
    return npos[used],rm[t]
LAY={'bone':(['skeletal'],.004),'muscle':(['muscular','connective'],.0045),'nerve':(['nervous'],.0025),'artery':(['arterial'],.002),'vein':(['venous'],.002),'organ':(['cardiac','digestive','respiratory','urinary','endocrine','reproductive','lymphatic','sensory'],.004)}
def region(c,n):
    x,y,z=c;ax=abs(x)
    if y>1.44:return 'hn'
    if ax>.165 and y>.62:return 'ar'
    if y<.80 or (y<.88 and ax>.06 and re.search(r'femor|thigh|knee|leg|tib|fibul|foot|toe|hallu|plant|gastro|soleus|vastus|sartor|gracil|adductor (long|brev|mag|mini)|semimem|semiten|biceps femoris|popl|saphen|genicul',n,re.I)):return 'lg'
    if y>1.06:return 'th'
    return 'ab'
for L,(systems,cell) in LAY.items():
    parts=[p for p in P if p['system'] in systems and p['vertexCount']>0]
    POS=[];IDX=[];meta=[];off=0;tri=0
    for p in parts:
        pos,t=load(p);pos,t=simp(pos.astype(np.float64),t.astype(np.int64),cell)
        if len(t)==0 or len(pos)>65535:continue
        c=(np.array(p['bounds'][0])+np.array(p['bounds'][1]))/2
        meta.append([p['name'],p['system'][:3],region(c,p['name']),len(pos),len(t)]);POS.append(pos);IDX.append(t.astype(np.uint16));tri+=len(t)
    allp=np.concatenate(POS);lo=allp.min(0);hi=allp.max(0)
    q=np.round((allp-lo)/(hi-lo)*65535).astype(np.uint16)
    raw=q.tobytes()+np.concatenate(IDX).tobytes()
    open(OUT+L+'.b64.txt','w').write(base64.b64encode(raw).decode())
    json.dump({'lo':lo.tolist(),'hi':hi.tolist(),'nv':len(allp),'nt':tri,'parts':meta},open(OUT+L+'.json','w'),separators=(',',':'),ensure_ascii=False)
    print(L,len(meta),'/',len(parts),len(allp),tri,round(len(raw)/1e6,2),'MB')
