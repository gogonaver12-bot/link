from blend import *
import re,json,base64,collections,sys
B=Blend('za/Z-Anatomy/Startup.blend');C=collections_(B)
OUT='/home/user/link/reports/anatomy3d/atlas/'
SYSMAP={'1':'bone','3':'joint','4':'muscle','5':'vessel','6':'lymph','7':'nerve','8':'organ'}
CELL={'bone':.0032,'joint':.0028,'muscle':.0036,'artery':.002,'vein':.002,'lymph':.0028,'nerve':.002,'organ':.003}
ROOTS=re.compile(r'^(Nervous system & Sense organs|Muscular system|Skeletal system|Cardiovascular system|Visceral systems|Lymphoid organs|Lymphoid system|Joints|Arthrology)$')
def clean(n):return re.sub(r'\.(g|[lr]|[eo]\d*[lr])$','',n).strip()
def vnorm(pos,tri):
    fn=np.cross(pos[tri[:,1]]-pos[tri[:,0]],pos[tri[:,2]]-pos[tri[:,0]])
    n=np.zeros_like(pos);np.add.at(n,tri[:,0],fn);np.add.at(n,tri[:,1],fn);np.add.at(n,tri[:,2],fn)
    return n/(np.linalg.norm(n,axis=1,keepdims=True)+1e-12)
def simp(pos,tri,cell):
    n=vnorm(pos,tri);ax=np.abs(n).argmax(1);bn=ax*2+(n[np.arange(len(n)),ax]>0)
    q=np.concatenate([np.floor(pos/cell).astype(np.int64),bn[:,None]],1)
    _,inv,cnt=np.unique(q,axis=0,return_inverse=True,return_counts=True);inv=inv.ravel()
    npos=np.zeros((len(cnt),3));np.add.at(npos,inv,pos);npos/=cnt[:,None]
    t=inv[tri];ok=(t[:,0]!=t[:,1])&(t[:,1]!=t[:,2])&(t[:,0]!=t[:,2]);t=t[ok]
    if len(t)==0:return None
    t=np.unique(np.sort(t,1),axis=0,return_index=True)[1];t=inv[tri][ok][np.sort(t)]
    used=np.unique(t);rm=-np.ones(len(npos),np.int64);rm[used]=np.arange(len(used));return npos[used],rm[t]
def region(c,chain,name):
    x,y,z=c;ax=abs(x);s=' '.join(chain+[name]).lower()
    up='upper limb' in s or re.search(r'\b(arm|forearm|hand|finger|thumb|carp|humer|radi(al|us)|ulna|brachi|axill|cubital|palm|digit\w* of hand|pollic)',s)
    lo='lower limb' in s or re.search(r'\b(thigh|leg|knee|foot|toe|hallu|femor|tibi|fibul|plant|popl|calcan|tars|glute|sciatic|saphen|crur)',s)
    if (up and not lo) or (ax>.17 and y>.62 and not lo):return 'ua' if y>1.08 else 'fa'
    if lo or y<.78:return 'th' if y>.47 else 'lg'
    if y>1.50:return 'hd'
    if y>1.38 and ax<.11:return 'nk'
    if y>1.04:return 'bk' if (z<-0.035 or re.search(r'dorsal|back|epaxial|vertebr|spinal|scapul|trapez|rhomb|latissim',s)) and not re.search(r'thorac\w* (cavity|organ)|heart|lung|pectoral|sternum|costal cartil',s) else 'ch'
    return 'ab'
G={};GL=[]
def gid(chain):
    k=tuple(chain)
    if k not in G:G[k]=len(GL);GL.append(list(k))
    return G[k]
data=collections.defaultdict(list)
RM={'Skeletal system':'bone','Muscular system':'muscle','Fasciae':'joint','Joints':'joint','Nervous system & Sense organs':'nerve','Arterial system':'artery','Venous system':'vein','Lymphoid organs':'lymph','Visceral systems':'organ'}
ROOTS=re.compile(r'^('+'|'.join(map(re.escape,RM))+')$')
for b in B.blocks:
    if b[0]!=b'OB\x00\x00':continue
    if True:
        i=obinfo(B,b[2]);n=i['name']
        if i['type'] not in(1,2) or re.search(r'\.(t|st|g|[eo]\d*[lr])$',n):continue
        pp=B.get(i['base'],'Object','parent');root=None
        while pp and B.find(pp,'Object'):
            pb=B.find(pp,'Object');root=clean(idname(B,pb,'Object'));pp=B.get(pb[5],'Object','parent')
        if root not in RM:continue
        sysid=RM[root]
        try:g=mesh_geo(B,i['data']) if i['type']==1 else curve_geo(B,i['data'],sides=5,res=3)
        except Exception as e:g=None
        if g is None:continue
        pos,tri=g
        if not np.isfinite(pos).all():continue
        M=obmat(B,i['base']);w=pos@M[:3,:3]+M[3,:3];w=np.stack([w[:,0],w[:,2],-w[:,1]],1)
        if 5 in [m[0] for m in i['mods']]:  # mirror about object X
            loc=pos.copy();loc[:,0]*=-1;w2=loc@M[:3,:3]+M[3,:3];w2=np.stack([w2[:,0],w2[:,2],-w2[:,1]],1)
            w=np.concatenate([w,w2]);tri=np.concatenate([tri,tri[:,::-1]+len(pos)])
        chain=[];pp=B.get(i['base'],'Object','parent')
        while pp and B.find(pp,'Object'):
            pb=B.find(pp,'Object');chain.append(clean(idname(B,pb,'Object')));pp=B.get(pb[5],'Object','parent')
        chain=[c for c in chain[::-1] if not ROOTS.match(c)]
        L=sysid
        cell=CELL[L] if i['type']==1 else 0
        if cell:
            r=simp(w,tri,cell)
            if r is None:continue
            w,tri=r
        if len(w)>65535:
            r=simp(w,tri,CELL[L]*1.6);w,tri=r
        side='r' if re.search(r'\.r$',n) else 'l' if re.search(r'\.l$',n) else ''
        c=(w.min(0)+w.max(0))/2
        data[L].append([clean(n),side,gid(chain),region(c,chain,n),w,tri])
for L,items in data.items():
    allp=np.concatenate([it[4] for it in items]);lo=allp.min(0);hi=allp.max(0)
    q=np.round((allp-lo)/(hi-lo)*65535).astype(np.uint16)
    raw=q.tobytes()+np.concatenate([it[5].astype(np.uint16) for it in items]).tobytes()
    open(OUT+L+'.b64.txt','w').write(base64.b64encode(raw).decode())
    meta={'lo':lo.tolist(),'hi':hi.tolist(),'nv':len(allp),'nt':int(sum(len(it[5]) for it in items)),'parts':[[it[0],it[1],it[2],it[3],len(it[4]),len(it[5])] for it in items]}
    json.dump(meta,open(OUT+L+'.json','w'),separators=(',',':'),ensure_ascii=False)
    print(L,len(items),len(allp),meta['nt'],round(len(raw)/1e6,2),'MB',collections.Counter(it[3] for it in items))
json.dump(GL,open(OUT+'groups.json','w'),separators=(',',':'),ensure_ascii=False)
print('groups',len(GL),len(set(c for g in GL for c in g)))
