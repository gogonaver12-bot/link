import json,gzip,numpy as np,re,sys
ROOT='/home/user/ashemag/human-atlas/public/models/'
A=json.load(open(ROOT+'atlas.json'));PARTS=A['parts']
chunks={}
def buf(i):
    if i not in chunks: chunks[i]=gzip.open(ROOT+f'body-{i}.bin.gz').read()
    return chunks[i]
def load(p):
    b=buf(p['chunk']);n=p['vertexCount']
    pos=np.frombuffer(b,np.float32,n*3,p['positions']).reshape(-1,3).copy()
    nor=np.frombuffer(b,np.int16,n*3,p['normals']).reshape(-1,3).copy()
    idx=np.frombuffer(b,np.uint32,p['indexCount'],p['indices']).copy()
    return pos,nor,idx
BONE=re.compile(r'\b(humerus|radius|ulna|scapula|clavicle|rib|sternum|vertebra|sacrum|coccyx|hip bone|femur|tibia|fibula|patella|talus|calcaneus|navicular|cuboid|cuneiform|metatarsal bone|metacarpal bone|phalanx|scaphoid|lunate|triquetrum|pisiform|trapezium|trapezoid|capitate|hamate|manubrium|xiphoid process|sesamoid bone|atlas|axis)\b',re.I)
TEND=re.compile(r'tendon|tract|ligament|aponeurosis|retinacul|fascia|membrane|bursa|disc|cartilage|meniscus|capsule',re.I)
def kind(n):
    if TEND.search(n): return 't'
    if BONE.search(n) and not re.search(r'muscle|ligament',n,re.I): return 'b'
    if TEND.search(n): return 't'
    return 'm'
def ss(a,b,x):
    t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def cent(pos,mask):return pos[mask].mean(0)
def pick(sel):
    out=[]
    for p in PARTS:
        if p['system'] not in ('muscular','skeletal','connective'):continue
        n=p['name'];lo,hi=np.array(p['bounds'][0]),np.array(p['bounds'][1])
        if re.search(r'\bleft\b',n,re.I) or n.endswith('M'):continue
        if re.search(r'teeth|tooth|gingiv|tongue|laryn|eye|ear|nasal|hyoid|skull|mandible|maxilla|cranial|ossicle|tympan|palat|pharyn|orbit|facial|frontal bone|occipital bone|parietal|temporal bone|sphenoid|ethmoid|zygomatic|vomer|lacrimal|incus|malleus|stapes',n,re.I):continue
        if re.search(r'intercostal|diaphragm|rotator|intervertebral|transversus|aryepi|arytenoid|thyro|crico|conus|levatores|serratus posterior|platysma|semispinalis|multifid|interspinal|intertransvers|longissimus|iliocostalis|spinalis|pectoralis minor|subcostal|quadratus lumborum|psoas minor|vocal|epiglott|constrictor|scalen|longus colli|longus capitis|rectus capitis|obliquus capitis|splenius|levator scapulae|stylo|digastric|mylohy|genio|omohyoid|sternohyoid|sternothyroid|thyrohyoid|disk',n,re.I):continue
        if sel(n,lo,hi):out.append(p)
    return out
def build(name,parts,joints,groups):
    P=[];V=[];N=[];I=[];off=0
    data={p['name']:load(p) for p in parts}
    allpos={k:v[0] for k,v in data.items()}
    # joints: list of dict(name,pivot,axis,weight=function(partname,pos)->w)
    WK={};[WK.setdefault(j.get('wk',j['id']),j) for j in joints];W={k:[] for k in WK};AB=[];AU=[]
    for p in parts:
        pos,nor,idx=data[p['name']];k=kind(p['name'])
        for wk,j in WK.items(): W[wk].append(np.clip(j['w'](p['name'],k,pos),0,1))
        # belly profile + fibre coordinate via PCA
        c=pos.mean(0);u,s,vt=np.linalg.svd(pos-c,full_matrices=False);ax=vt[0];t=(pos-c)@ax;t=(t-t.min())/max(t.max()-t.min(),1e-6)
        AB.append(np.clip(np.sin(np.pi*t),0,1)**1.5 if k=='m' else np.zeros(len(pos)))
        ang=np.arctan2((pos-c)@vt[2],(pos-c)@vt[1]);AU.append(ang/np.pi)
        P.append({'n':p['name'],'k':k,'v0':off,'vc':len(pos),'i0':len(I) and sum(len(x) for x in I),'ic':len(idx)})
        V.append(pos);N.append(nor);I.append(idx+off);off+=len(pos)
    V=np.concatenate(V).astype(np.float32);N=np.concatenate(N).astype(np.int16);I=np.concatenate(I).astype(np.uint32)
    lo=V.min(0);hi=V.max(0);Q=np.round((V-lo)/(hi-lo)*65535).astype(np.uint16)
    out=bytearray();meta={'parts':P,'lo':lo.tolist(),'hi':hi.tolist(),'vc':int(len(V)),'ic':int(len(I)),'joints':[],'groups':groups}
    def addarr(key,arr):
        nonlocal out
        while len(out)%4:out+=b'\0'
        meta[key]=[len(out),arr.dtype.str,int(arr.size)];out+=arr.tobytes()
    addarr('pos',Q);addarr('nor',N);addarr('idx',I)
    addarr('ab',np.round(np.concatenate(AB)*255).astype(np.uint8));addarr('au',np.round((np.concatenate(AU)*.5+.5)*255).astype(np.uint8))
    for wk in WK:addarr('w_'+wk,np.round(np.concatenate(W[wk])*255).astype(np.uint8))
    for j in joints:
        meta['joints'].append({'id':j['id'],'w':j.get('wk',j['id']),'pivot':[float(x) for x in j['pivot']],'axis':[float(x) for x in j['axis']]})
    open(f'/tmp/claude-0/s/871728026812/scratchpad/{name}.bin','wb').write(out)
    json.dump(meta,open(f'/home/user/link/reports/anatomy3d/data/{name}.json','w'),ensure_ascii=False)
    print(name,len(parts),'parts',len(V),'verts',len(I)//3,'tris',len(out)//1024,'KB')
Pd={p['name']:p for p in PARTS}
def bonepos(n):return load(Pd[n])[0]
# ---------- upper ----------
hum=bonepos('Right humerus');S=hum[hum[:,1]>hum[:,1].max()-.035].mean(0);E=hum[hum[:,1]<hum[:,1].min()+.025].mean(0)
S=S+np.array([.012,0,0]) # head centre a bit medial of top cap
ud=(E-S)/np.linalg.norm(E-S)
ARM=re.compile(r'humerus|radius|ulna|scaphoid|lunate|triquetr|pisiform|trapezium|trapezoid|capitate|hamate|metacarpal|phalanx of right (thumb|index|middle|ring|little)|finger|thumb|pollicis|indicis|digit|carpi|brachialis|brachioradialis|pronator|supinator|anconeus|palmaris|lumbrical|interosse|hypothenar|thenar|digiti minimi|opponens',re.I)
_ARM=ARM
class _A:
    def search(self,n):
        if re.search(r'\bleg\b|toe|foot|hallucis|pedis|plantar|fibular|tibial|peroneus|soleus|gastro|digitorum longus|digitorum brevis|quadratus plantae|abductor digiti minimi of foot',n,re.I):return None
        return _ARM.search(n)
ARM=_A()
CROSSA=re.compile(r'deltoid|supraspinatus|infraspinatus|teres minor|subscapularis|coracobrachialis|biceps brachii|triceps',re.I)
CROSSB=re.compile(r'pectoralis major|latissimus|teres major',re.I)
FORE=re.compile(r'\bradius\b|\bulna\b|scaphoid|lunate|triquetr|pisiform|trapezium|trapezoid|capitate|hamate|metacarpal|phalanx',re.I)
def up_sel(n,lo,hi):
    c=(lo+hi)/2
    if re.search(r'superior oblique|inferior oblique|rectus$|trochlea|palpebrae|check ligament|alar cartilage|pterygomandibular|uvula|glossus|intermediate tendon|cuneiform cartilage|corniculate|arytenoid|thyroid cartilage|cricoid|epiglott|pharyn|laryn|tongue|palat|hyoid',n,re.I):return False
    if c[0]>0.004:return False
    if hi[1]<0.86 and not ARM.search(n):return False
    return c[1]>0.9 or ARM.search(n)
def w_sh(n,k,pos):
    if k=='b' and not ARM.search(n):return np.zeros(len(pos))
    if CROSSB.search(n):return ss(-.150,-.19,pos[:,0]) # lateral
    if CROSSA.search(n):return ss(-.01,.05,(pos-S)@ud)
    if ARM.search(n):return np.ones(len(pos))
    return np.zeros(len(pos))
def w_el(n,k,pos):
    if FORE.search(n):return np.ones(len(pos))
    if k=='b':return np.zeros(len(pos))
    return ss(-.02,.03,(pos-E)@ud)*ss(-.17,-.19,pos[:,0])
rad=bonepos('Right radius');uln=bonepos('Right ulna')
W_=(rad[rad[:,1]<rad[:,1].min()+.015].mean(0)+uln[uln[:,1]<uln[:,1].min()+.015].mean(0))/2
fd=(W_-E)/np.linalg.norm(W_-E);flen=np.linalg.norm(W_-E)
Erad=rad[rad[:,1]>rad[:,1].max()-.012].mean(0);Wul=uln[uln[:,1]<uln[:,1].min()+.012].mean(0);pax=(Wul-Erad)/np.linalg.norm(Wul-Erad)
HANDB=re.compile(r'scaphoid|lunate|triquetr|pisiform|trapezium|trapezoid|capitate|hamate|metacarpal|phalanx',re.I)
HANDM=re.compile(r'lumbrical|interosse(?!ous membrane)|opponens|(?<!extensor )digiti minimi|abductor pollicis brevis|flexor pollicis brevis|adductor pollicis|palmar aponeurosis|palmaris brevis',re.I)
def w_wr(n,k,pos):
    if k=='b':return np.ones(len(pos)) if HANDB.search(n) else np.zeros(len(pos))
    if not ARM.search(n):return np.zeros(len(pos))
    if HANDM.search(n):return np.ones(len(pos))
    return ss(-.025,.03,(pos-W_)@fd)
def w_pro(n,k,pos):
    if k=='b':
        if re.search(r'\bradius\b',n,re.I) or HANDB.search(n):return np.ones(len(pos))
        return np.zeros(len(pos))
    if not ARM.search(n):return np.zeros(len(pos))
    if HANDM.search(n):return np.ones(len(pos))
    return np.clip((pos-E)@fd/flen,0,1)*ss(-.17,-.19,pos[:,0])
# --- 몸통·어깨뼈·손가락 관절 ---
L3=bonepos('Third lumbar vertebra').mean(0);L3[0]=0.0
cla=bonepos('Right clavicle');SC=cla[cla[:,0]>cla[:,0].max()-.012].mean(0)
TRB=re.compile(r'(first|second) lumbar|thoracic vertebra|cervical vertebra|\batlas\b|\baxis\b|\brib\b|sternum|manubrium|xiphoid|clavicle|scapula',re.I)
def w_tr(n,k,pos):
    if k=='b':
        if re.search(r'third lumbar',n,re.I):return np.full(len(pos),.5)
        if TRB.search(n) or ARM.search(n):return np.ones(len(pos))
        return np.zeros(len(pos))
    return ss(1.0,1.13,pos[:,1])
GIRDLE=re.compile(r'trapezius|rhomboid|serratus anterior|levator scapulae|pectoralis minor|subclavius|omohyoid',re.I)
def w_sc(n,k,pos):
    if k=='b':return np.ones(len(pos)) if re.search(r'clavicle|scapula',n,re.I) or ARM.search(n) else np.zeros(len(pos))
    if ARM.search(n) or CROSSA.search(n):return np.ones(len(pos))
    if CROSSB.search(n):return ss(-.06,-.14,pos[:,0])
    if GIRDLE.search(n):return ss(-.03,-.09,pos[:,0])*ss(1.12,1.25,pos[:,1])
    return ss(-.09,-.14,pos[:,0])*ss(1.2,1.3,pos[:,1])
THUMB=re.compile(r'thumb|pollicis|first metacarpal|thenar|opponens',re.I)
mcs=[bonepos(f'Right {o} metacarpal bone') for o in ('second','third','fourth','fifth')]
MCP=np.mean([m_[m_[:,1]<m_[:,1].min()+.008].mean(0) for m_ in mcs],0);FL=.085
def w_fg(n,k,pos):
    if THUMB.search(n) or not ARM.search(n):return np.zeros(len(pos))
    if k=='b' and not re.search(r'phalanx',n,re.I):return np.zeros(len(pos))
    return np.clip((pos-MCP)@fd/FL,0,1)**.8
print('L3',L3,'SC',SC,'MCP',MCP)
upper=pick(up_sel)
build('upper',upper,[{'id':'tr_flex','wk':'tr','pivot':L3,'axis':[1,0,0],'w':w_tr},{'id':'tr_rot','wk':'tr','pivot':L3,'axis':[0,1,0],'w':w_tr},{'id':'sc_elev','wk':'sc','pivot':SC,'axis':[0,0,1],'w':w_sc},{'id':'sc_pro','wk':'sc','pivot':SC,'axis':[0,1,0],'w':w_sc},{'id':'sh_abd','wk':'sh','pivot':S,'axis':[0,0,1],'w':w_sh},{'id':'sh_flex','wk':'sh','pivot':S,'axis':[1,0,0],'w':w_sh},{'id':'sh_rot','wk':'sh','pivot':S,'axis':ud.tolist(),'w':w_sh},
 {'id':'el','pivot':E,'axis':[1,0,0],'w':w_el},{'id':'pro','pivot':Erad,'axis':pax.tolist(),'w':w_pro},{'id':'wr_flex','wk':'wr','pivot':W_,'axis':[1,0,0],'w':w_wr},{'id':'wr_dev','wk':'wr','pivot':W_,'axis':[0,0,1],'w':w_wr},{'id':'fing','wk':'fg','pivot':MCP,'axis':[1,0,0],'w':w_fg}],
 {'bic':['biceps brachii','brachialis'],'tri':['triceps'],'delt':['deltoid'],'pec':['pectoralis major'],'trap':['trapezius']})
# ---------- lower ----------
fem=bonepos('Right femur');tib=bonepos('Right tibia');tal=bonepos('Right talus')
top=fem[fem[:,1]>fem[:,1].max()-.05];H=top[top[:,0]>top[:,0].min()+.06].mean(0) # femoral head (medial top)
K=(fem[fem[:,1]<fem[:,1].min()+.02].mean(0)+tib[tib[:,1]>tib[:,1].max()-.02].mean(0))/2
Ak=tal[tal[:,1]>tal[:,1].max()-.012].mean(0)
td=(K-H)/np.linalg.norm(K-H);sd=(Ak-K)/np.linalg.norm(Ak-K)
FOOT=re.compile(r'talus|calcaneus|navicular|cuboid|cuneiform|metatarsal|phalanx|toe|sesamoid',re.I)

def lo_sel(n,lo,hi):
    c=(lo+hi)/2;return -0.2<c[0]<0.004 and hi[1]<1.06 and c[1]<1.0 and not ARM.search(n)
def w_hip(n,k,pos):
    if k=='b' and re.search(r'hip bone|sacrum|coccyx|vertebra',n,re.I):return np.zeros(len(pos))
    d=(pos-H)@td;return np.maximum(ss(-.03,.16,d)*ss(.0,-.05,pos[:,0]),ss(.12,.24,d))
    return ss(-.03,.16,(pos-H)@td)*ss(.0,-.05,pos[:,0])
def w_kn(n,k,pos):
    if k=='b':
        if re.search(r'\b(tibia|fibula)\b',n,re.I) or FOOT.search(n):return np.ones(len(pos))
        if 'patella' in n.lower():return np.full(len(pos),.55)
        return np.zeros(len(pos))
    return ss(-.03,.03,(pos-K)@td)
def w_an(n,k,pos):
    if k=='b':return np.ones(len(pos)) if FOOT.search(n) else np.zeros(len(pos))
    return ss(-.015,.02,(pos-Ak)@sd)
lower=pick(lo_sel)
def w_inv(n,k,pos):
    if k=='b':
        if re.search(r'talus',n,re.I):return np.full(len(pos),.25)
        return np.ones(len(pos)) if FOOT.search(n) else np.zeros(len(pos))
    return ss(-.01,.025,(pos-Ak)@sd)
build('lower',lower,[{'id':'hip_flex','wk':'hip','pivot':H,'axis':[1,0,0],'w':w_hip},{'id':'hip_abd','wk':'hip','pivot':H,'axis':[0,0,1],'w':w_hip},{'id':'hip_rot','wk':'hip','pivot':H,'axis':td.tolist(),'w':w_hip},
 {'id':'kn','pivot':K,'axis':[1,0,0],'w':w_kn},{'id':'an','pivot':Ak,'axis':[1,0,0],'w':w_an},{'id':'inv','pivot':Ak+np.array([0,-.025,0]),'axis':[0,0,1],'w':w_inv}],
 {'glu':['gluteus maximus'],'quad':['rectus femoris','vastus'],'gas':['gastrocnemius']})
print('S',S,'E',E,'H',H,'K',K,'A',Ak)
