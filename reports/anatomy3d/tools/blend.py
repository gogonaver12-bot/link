import struct,sys,re
class Blend:
    def __init__(s,path):
        d=open(path,'rb').read();s.d=d
        assert d[:7]==b'BLENDER';s.ps=8 if d[7:8]==b'-' else 4;s.le=d[8:9]==b'v';E='<' if s.le else '>';s.E=E
        o=12;s.blocks=[];s.byptr={};s.multi={}
        hs=16+s.ps
        while o<len(d):
            code=d[o:o+4];size,=struct.unpack(E+'i',d[o+4:o+8]);ptr,=struct.unpack(E+('Q' if s.ps==8 else 'I'),d[o+8:o+8+s.ps]);sdna,cnt=struct.unpack(E+'ii',d[o+8+s.ps:o+hs])
            b=(code,size,ptr,sdna,cnt,o+hs);s.blocks.append(b)
            if ptr:
                s.multi.setdefault(ptr,[]).append(b)
                if ptr not in s.byptr:s.byptr[ptr]=b
            if code==b'ENDB':break
            if code==b'DNA1':s._dna(o+hs)
            o+=hs+size
    def _dna(s,o):
        d=s.d;E=s.E
        st=o
        def al(o):return st+((o-st+3)&~3)
        assert d[o:o+4]==b'SDNA';o+=4
        assert d[o:o+4]==b'NAME';o+=4;n,=struct.unpack(E+'i',d[o:o+4]);o+=4
        names=[];
        for _ in range(n):e=d.index(b'\0',o);names.append(d[o:e].decode());o=e+1
        o=al(o);assert d[o:o+4]==b'TYPE';o+=4;n,=struct.unpack(E+'i',d[o:o+4]);o+=4
        types=[]
        for _ in range(n):e=d.index(b'\0',o);types.append(d[o:e].decode());o=e+1
        o=al(o);assert d[o:o+4]==b'TLEN';o+=4;tl=struct.unpack(E+'%dh'%n,d[o:o+2*n]);o=al(o+2*n)
        assert d[o:o+4]==b'STRC';o+=4;n,=struct.unpack(E+'i',d[o:o+4]);o+=4
        structs=[]
        for _ in range(n):
            t,nf=struct.unpack(E+'hh',d[o:o+4]);o+=4;f=[]
            for _ in range(nf):ft,fn=struct.unpack(E+'hh',d[o:o+4]);o+=4;f.append((ft,fn))
            structs.append((t,f))
        s.names,s.types,s.tl,s.structs=names,types,tl,structs
        s.sidx={types[t]:i for i,(t,f) in enumerate(structs)}
        s.layout={}
    def fields(s,sname):
        if sname in s.layout:return s.layout[sname]
        t,f=s.structs[s.sidx[sname]];off=0;L={}
        for ft,fn in f:
            nm=s.names[fn];tn=s.types[ft]
            arr=1
            for m in re.findall(r'\[(\d+)\]',nm):arr*=int(m)
            ptr=nm.startswith('*') or nm.startswith('(*')
            sz=(s.ps if ptr else s.tl[ft])*arr
            key=re.sub(r'[\*\(\)]|\[.*','',nm)
            L[key]=(off,tn,ptr,arr,sz);off+=sz
        s.layout[sname]=L;return L
    def get(s,base,sname,field):
        off,tn,ptr,arr,sz=s.fields(sname)[field];o=base+off;E=s.E
        if ptr:return struct.unpack(E+('Q' if s.ps==8 else 'I'),s.d[o:o+s.ps])[0]
        fmt={'int':'i','short':'h','char':'b','float':'f','double':'d','uint':'I','ushort':'H','uchar':'B','int64_t':'q','uint64_t':'Q','int8_t':'b'}.get(tn)
        if tn=='char' and arr>1:return s.d[o:o+arr].split(b'\0')[0].decode('utf8','replace')
        if fmt is None:return o  # struct: return offset
        n=sz//struct.calcsize(fmt);v=struct.unpack(E+fmt*n,s.d[o:o+sz]);return v[0] if n==1 else v
    def find(s,ptr,sn=None,cnt=None):
        L=s.multi.get(ptr,[])
        for b in L:
            if (sn is None or s.sname(b)==sn) and (cnt is None or b[4]==cnt):return b
        for b in L:
            if sn is None or s.sname(b)==sn:return b
        return None
    def sname(s,b):return s.types[s.structs[b[3]][0]]
def idname(B,b,st):return B.get(B.get(b[5],st,'id'),'ID','name')[2:]
def lb(B,base,st,field,item=None):
    o=B.get(base,st,field);first=B.get(o,'ListBase','first');out=[];p=first
    while p and p in B.byptr:
        bb=B.find(p,item) if item else B.byptr[p]
        if bb is None:break
        out.append(bb);p=B.get(bb[5],item or B.sname(bb),'next')
    return out
def collections_(B):
    C={}
    for b in B.blocks:
        if b[0]==b'GR\x00\x00':
            nm=idname(B,b,'Collection')
            obs=[B.get(x[5],'CollectionObject','ob') for x in lb(B,b[5],'Collection','gobject')]
            ch=[B.get(x[5],'CollectionChild','collection') for x in lb(B,b[5],'Collection','children')]
            C[b[2]]=(nm,obs,ch)
    return C
def walk(B,C,p,path=()):
    nm,obs,ch=C[p];path=path+(nm,)
    for o in obs:yield o,path
    for c in ch:
        if c in C:yield from walk(B,C,c,path)
def obinfo(B,op):
    b=B.find(op,'Object');base=b[5];nm=B.get(B.get(base,'Object','id'),'ID','name')[2:]
    typ=B.get(base,'Object','type');data=B.get(base,'Object','data')
    if typ==1 and B.find(data,'Mesh') is None:typ=-1
    if typ==2 and B.find(data,'Curve') is None:typ=-2
    mods=[]
    for m in lb(B,base,'Object','modifiers','ModifierData'):mods.append((B.get(m[5],'ModifierData','type'),B.get(m[5],'ModifierData','name')))
    return dict(name=nm,type=typ,data=data,mods=mods,base=base)
import numpy as np
def arr(B,ptr,dtype,n):
    b=B.byptr[ptr];return np.frombuffer(B.d,dtype,n,b[5])
def mesh_geo(B,mp):
    mb=B.find(mp,'Mesh')[5];nv=B.get(mb,'Mesh','totvert');npoly=B.get(mb,'Mesh','totpoly');nl=B.get(mb,'Mesh','totloop')
    if nv==0 or npoly==0:return None
    pos=None
    mv=B.get(mb,'Mesh','mvert')
    bm=B.find(mv,'MVert',nv) if mv else None
    if bm is not None and bm[4]==nv:
        sz=bm[1]//nv;raw=np.frombuffer(B.d,np.uint8,nv*sz,bm[5]).reshape(nv,sz);pos=raw[:,:12].copy().view(np.float32).reshape(nv,3)
    cd=B.get(mb,'Mesh','vdata');lp=B.get(cd,'CustomData','layers');tl=B.get(cd,'CustomData','totlayer')
    if pos is None and lp:
        lb_=B.find(lp,'CustomDataLayer');ls=B.fields('CustomDataLayer');sz=sum(v[4] for v in ls.values())
        for k in range(tl):
            base=lb_[5]+k*sz
            if B.get(base,'CustomDataLayer','name')=='position':pos=arr(B,B.get(base,'CustomDataLayer','data'),np.float32,nv*3).reshape(nv,3);break
    if pos is None:return None
    mpp=B.get(mb,'Mesh','mpoly');mlp=B.get(mb,'Mesh','mloop')
    if not mpp:
        return None
    bp_=B.find(mpp,'MPoly',npoly);bl_=B.find(mlp,'MLoop',nl)
    if bp_ is None or bl_ is None or bp_[4]!=npoly or bl_[4]!=nl:return None
    psz=bp_[1]//npoly;P=np.frombuffer(B.d,np.uint8,npoly*psz,bp_[5]).reshape(npoly,psz)
    ls=B.get(0,'MPoly','loopstart') if False else None
    fo=B.fields('MPoly');ls=P[:,fo['loopstart'][0]:fo['loopstart'][0]+4].copy().view(np.int32).ravel();tlp=P[:,fo['totloop'][0]:fo['totloop'][0]+4].copy().view(np.int32).ravel()
    lsz=bl_[1]//nl;L=np.frombuffer(B.d,np.uint8,nl*lsz,bl_[5]).reshape(nl,lsz)[:,:4].copy().view(np.uint32).ravel()
    tris=[]
    for k in range(3,int(tlp.max())+1):
        sel=np.where(tlp==k)[0]
        if len(sel)==0:continue
        st=ls[sel]
        for j in range(1,k-1):tris.append(np.stack([L[st],L[st+j],L[st+j+1]],1))
    return pos.astype(np.float64),np.concatenate(tris)
def obmat(B,base):return np.array(B.get(base,'Object','obmat')).reshape(4,4)
def bez(p0,h0,h1,p1,n):
    t=np.linspace(0,1,n,endpoint=False)[:,None];u=1-t
    return u**3*p0+3*u*u*t*h0+3*u*t*t*h1+t**3*p1
def curve_geo(B,cp,sides=6,res=4):
    cb=B.find(cp,'Curve')[5];r0=B.get(cb,'Curve','ext2');V=[];T=[];off=0
    if r0<=0:return None
    bsz=sum(v[4] for v in B.fields('BezTriple').values());psz=sum(v[4] for v in B.fields('BPoint').values())
    for nu in lb(B,cb,'Curve','nurb'):
        nb=nu[5];n=B.get(nb,'Nurb','pntsu');typ=B.get(nb,'Nurb','type');cyc=B.get(nb,'Nurb','flagu')&1
        pts=[];rad=[]
        if typ==1:
            bb_=B.find(B.get(nb,'Nurb','bezt'),'BezTriple',n)
            if bb_ is None:continue
            bp=bb_[5];bt=[]
            for k in range(n):
                o=bp+k*bsz;vec=np.array(B.get(o,'BezTriple','vec')).reshape(3,3);bt.append((vec,B.get(o,'BezTriple','radius')))
            segs=list(range(n-1))+([n-1] if cyc else [])
            for k in segs:
                a,b=bt[k],bt[(k+1)%n];q=bez(a[0][1],a[0][2],b[0][0],b[0][1],res);pts.append(q);rad.append(np.linspace(a[1],b[1],res,endpoint=False))
            if not cyc:pts.append(bt[-1][0][1][None]);rad.append(np.array([bt[-1][1]]))
        else:
            bb_=B.find(B.get(nb,'Nurb','bp'),'BPoint',n)
            if bb_ is None:continue
            bp=bb_[5]
            for k in range(n):
                o=bp+k*psz;pts.append(np.array(B.get(o,'BPoint','vec'))[None,:3]);rad.append(np.array([B.get(o,'BPoint','radius')]))
        if not pts:continue
        P=np.concatenate(pts);R=np.maximum(np.concatenate(rad)*r0,.0008)
        if len(P)<2:continue
        tg=np.gradient(P,axis=0);tg/=np.linalg.norm(tg,axis=1,keepdims=True)+1e-12
        up=np.array([0,0,1.]);nrm=[]
        n0=np.cross(tg[0],up)
        if np.linalg.norm(n0)<1e-6:n0=np.cross(tg[0],[1,0,0])
        n0/=np.linalg.norm(n0)
        for k in range(len(P)):
            n0=n0-tg[k]*np.dot(n0,tg[k]);n0/=np.linalg.norm(n0)+1e-12;nrm.append(n0.copy())
        nrm=np.array(nrm);bn=np.cross(tg,nrm)
        ang=np.linspace(0,2*np.pi,sides,endpoint=False)
        ring=P[:,None,:]+R[:,None,None]*(np.cos(ang)[None,:,None]*nrm[:,None,:]+np.sin(ang)[None,:,None]*bn[:,None,:])
        V.append(ring.reshape(-1,3));m=len(P)
        for k in range(m-1):
            for j in range(sides):
                a=off+k*sides+j;b=off+k*sides+(j+1)%sides;c=a+sides;d=b+sides;T+= [[a,c,b],[b,c,d]]
        off+=m*sides
    if not V:return None
    return np.concatenate(V),np.array(T,np.int64)
