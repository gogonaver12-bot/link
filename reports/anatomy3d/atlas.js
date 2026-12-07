// 전신 아틀라스: 계통(뼈·근육·신경·동맥·정맥·장기) × 부위별 정적 3D 뷰어
(()=>{
const $=id=>document.getElementById(id);
const LAYERS=[
 {id:'bone',n:'뼈',c:[.86,.81,.70],on:1},
 {id:'muscle',n:'근육',c:[.62,.13,.10],on:1},
 {id:'nerve',n:'신경계',c:[.98,.80,.25]},
 {id:'artery',n:'동맥',c:[.88,.12,.12]},
 {id:'vein',n:'정맥',c:[.20,.40,.92]},
 {id:'organ',n:'장기',c:[.85,.52,.48]}];
const REG={all:['전체',[0,.88,0],2.3],hn:['머리·목',[0,1.56,0],.62],th:['가슴·등',[0,1.26,0],1.0],ab:['배·골반',[0,.94,0],.85],ar:['어깨·팔',[-.24,1.08,0],1.15],lg:['다리',[-.08,.42,0],1.35]};
const SYS={ske:'뼈대계통',mus:'근육계통',con:'결합조직(힘줄·인대)',ner:'신경계통',art:'동맥',ven:'정맥',car:'심장',dig:'소화계통',res:'호흡계통',uri:'비뇨계통',end:'내분비계통',rep:'생식계통',lym:'림프계통',sen:'감각기관'};
// 한글 이름: 앞쪽 규칙이 우선
const KO=[[/descending part of (right|left) trapezius/,'등세모근 윗부분'],[/transverse part of (right|left) trapezius/,'등세모근 중간부분'],[/ascending part of (right|left) trapezius/,'등세모근 아랫부분'],
[/rhomboid major/,'큰마름근'],[/rhomboid minor/,'작은마름근'],[/supraspinatus/,'가시위근'],[/infraspinatus/,'가시아래근'],[/teres minor/,'작은원근'],[/teres major/,'큰원근'],[/subscapularis/,'어깨밑근'],
[/clavicular part of (right|left) deltoid/,'어깨세모근 앞부분'],[/acromial part of (right|left) deltoid/,'어깨세모근 중간부분'],[/spinal part of (right|left) deltoid/,'어깨세모근 뒷부분'],
[/clavicular part of (right|left) pectoralis major/,'큰가슴근 빗장부분'],[/sternocostal part of (right|left) pectoralis major/,'큰가슴근 복장갈비부분'],[/abdominal part of (right|left) pectoralis major/,'큰가슴근 배부분'],[/pectoralis minor/,'작은가슴근'],
[/serratus anterior/,'앞톱니근'],[/serratus posterior superior/,'위뒤톱니근'],[/serratus posterior inferior/,'아래뒤톱니근'],[/subclavius/,'빗장밑근'],[/external oblique/,'배바깥빗근'],[/internal oblique/,'배속빗근'],[/transversus abdominis/,'배가로근'],[/rectus abdominis/,'배곧은근'],[/pyramidalis/,'배세모근'],[/quadratus lumborum/,'허리네모근'],
[/sternocleidomastoid/,'목빗근'],[/platysma/,'넓은목근'],[/scalenus anterior|anterior scalene/,'앞목갈비근'],[/scalenus medius|middle scalene/,'중간목갈비근'],[/scalenus posterior|posterior scalene/,'뒤목갈비근'],[/levator scapulae/,'어깨올림근'],[/splenius capitis/,'머리널판근'],[/splenius cervicis/,'목널판근'],
[/external intercostal/,'바깥갈비사이근'],[/internal intercostal/,'속갈비사이근'],[/innermost intercostal/,'맨속갈비사이근'],[/diaphragm/,'가로막'],[/iliocostalis/,'엉덩갈비근'],[/longissimus/,'가장긴근'],[/spinalis/,'가시근'],[/semispinalis/,'반가시근'],[/multifidus/,'뭇갈래근'],[/rotatores/,'돌림근'],[/levatores costarum/,'갈비올림근'],[/interspinal/,'가시사이근'],[/intertransvers/,'가로돌기사이근'],
[/long head of (right|left) biceps brachii/,'위팔두갈래근 긴갈래'],[/short head of (right|left) biceps brachii/,'위팔두갈래근 짧은갈래'],[/brachialis/,'위팔근'],[/coracobrachialis/,'부리위팔근'],[/long head of (right|left) triceps/,'위팔세갈래근 긴갈래'],[/lateral head of (right|left) triceps/,'위팔세갈래근 가쪽갈래'],[/medial head of (right|left) triceps/,'위팔세갈래근 안쪽갈래'],[/anconeus/,'팔꿈치근'],
[/brachioradialis/,'위팔노근'],[/pronator teres/,'원엎침근'],[/pronator quadratus/,'네모엎침근'],[/supinator/,'손뒤침근'],[/flexor carpi radialis/,'노쪽손목굽힘근'],[/palmaris longus/,'긴손바닥근'],[/palmaris brevis/,'짧은손바닥근'],[/flexor carpi ulnaris/,'자쪽손목굽힘근'],[/flexor digitorum superficialis/,'얕은손가락굽힘근'],[/flexor digitorum profundus/,'깊은손가락굽힘근'],[/flexor pollicis longus/,'긴엄지굽힘근'],[/flexor pollicis brevis/,'짧은엄지굽힘근'],
[/extensor carpi radialis longus/,'긴노쪽손목폄근'],[/extensor carpi radialis brevis/,'짧은노쪽손목폄근'],[/extensor digiti minimi/,'새끼폄근'],[/extensor indicis/,'집게폄근'],[/extensor carpi ulnaris/,'자쪽손목폄근'],[/abductor pollicis longus/,'긴엄지벌림근'],[/abductor pollicis brevis/,'짧은엄지벌림근'],[/extensor pollicis brevis/,'짧은엄지폄근'],[/extensor pollicis longus/,'긴엄지폄근'],[/opponens pollicis/,'엄지맞섬근'],[/adductor pollicis/,'엄지모음근'],
[/abductor digiti minimi of (right|left) hand/,'새끼벌림근(손)'],[/flexor digiti minimi brevis of (right|left) hand/,'짧은새끼굽힘근(손)'],[/opponens digiti minimi of (right|left) hand/,'새끼맞섬근'],[/interossei of (right|left) hand/,'손뼈사이근'],[/lumbricals of (right|left) hand/,'벌레근(손)'],[/extensor digitorum longus/,'긴발가락폄근'],[/extensor digitorum brevis/,'짧은발가락폄근'],[/extensor digitorum/,'손가락폄근'],
[/psoas major/,'큰허리근'],[/psoas minor/,'작은허리근'],[/iliacus/,'엉덩근'],[/gluteus maximus/,'큰볼기근'],[/gluteus medius/,'중간볼기근'],[/gluteus minimus/,'작은볼기근'],[/tensor fasciae latae/,'넙다리근막긴장근'],[/piriformis/,'궁둥구멍근'],[/gemellus superior/,'위쌍둥이근'],[/gemellus inferior/,'아래쌍둥이근'],[/obturator internus/,'속폐쇄근'],[/obturator externus/,'바깥폐쇄근'],[/quadratus femoris/,'넙다리네모근'],
[/rectus femoris/,'넙다리곧은근'],[/vastus lateralis/,'가쪽넓은근'],[/vastus medialis/,'안쪽넓은근'],[/vastus intermedius/,'중간넓은근'],[/sartorius/,'넙다리빗근'],[/pectineus/,'두덩근'],[/adductor longus/,'긴모음근'],[/adductor brevis/,'짧은모음근'],[/adductor magnus/,'큰모음근'],[/adductor minimus/,'작은모음근'],[/gracilis/,'두덩정강근'],
[/long head of (right|left) biceps femoris/,'넙다리두갈래근 긴갈래'],[/short head of (right|left) biceps femoris/,'넙다리두갈래근 짧은갈래'],[/semitendinosus/,'반힘줄근'],[/semimembranosus/,'반막근'],[/gastrocnemius/,'장딴지근'],[/soleus/,'가자미근'],[/plantaris/,'장딴지빗근'],[/popliteus/,'오금근'],[/tibialis anterior/,'앞정강근'],[/tibialis posterior/,'뒤정강근'],
[/fibularis longus/,'긴종아리근'],[/fibularis brevis/,'짧은종아리근'],[/fibularis tertius/,'셋째종아리근'],[/extensor hallucis longus/,'긴엄지폄근(발)'],[/extensor hallucis brevis/,'짧은엄지폄근(발)'],[/flexor hallucis longus/,'긴엄지굽힘근(발)'],[/flexor hallucis brevis/,'짧은엄지굽힘근(발)'],[/flexor digitorum longus/,'긴발가락굽힘근'],[/flexor digitorum brevis/,'짧은발가락굽힘근'],[/abductor hallucis/,'엄지벌림근(발)'],[/adductor hallucis/,'엄지모음근(발)'],[/quadratus plantae|flexor accessorius/,'발바닥네모근'],[/lumbrical of (right|left) foot/,'벌레근(발)'],[/interosse(ous|i) of (right|left) foot/,'뼈사이근(발)'],
[/masseter/,'깨물근'],[/temporalis/,'관자근'],[/pterygoid/,'날개근'],[/orbicularis oculi/,'눈둘레근'],[/orbicularis oris/,'입둘레근'],[/zygomaticus/,'광대근'],[/buccinator/,'볼근'],[/frontalis|frontal belly/,'이마근'],[/rectus|oblique/,'눈 근육'],
[/achilles|calcaneal tendon/,'발꿈치힘줄(아킬레스)'],[/iliotibial tract/,'엉덩정강띠'],[/thoracolumbar fascia/,'등허리근막'],[/linea alba/,'백색선'],[/ligament/,'인대'],[/tendon/,'힘줄'],[/aponeurosis/,'널힘줄'],[/retinacul/,'지지띠'],[/meniscus/,'반달연골'],[/cartilage/,'연골'],[/intervertebral disc/,'척추사이원반'],
// 뼈
[/skull|cranium/,'머리뼈'],[/frontal bone/,'이마뼈'],[/parietal bone/,'마루뼈'],[/temporal bone/,'관자뼈'],[/occipital bone/,'뒤통수뼈'],[/sphenoid/,'나비뼈'],[/ethmoid/,'벌집뼈'],[/mandible/,'아래턱뼈'],[/maxilla/,'위턱뼈'],[/zygomatic bone/,'광대뼈'],[/nasal bone/,'코뼈'],[/hyoid/,'목뿔뼈'],[/tooth|incisor|canine|molar|premolar/,'치아'],
[/atlas/,'고리뼈(C1)'],[/axis/,'중쇠뼈(C2)'],[/cervical vertebra/,'목뼈'],[/thoracic vertebra/,'등뼈'],[/lumbar vertebra/,'허리뼈'],[/sacrum/,'엉치뼈'],[/coccyx/,'꼬리뼈'],[/sternum|manubrium|xiphoid/,'복장뼈'],[/costal cartilage/,'갈비연골'],[/rib/,'갈비뼈'],
[/clavicle/,'빗장뼈'],[/scapula/,'어깨뼈'],[/humerus/,'위팔뼈'],[/radius/,'노뼈'],[/ulna/,'자뼈'],[/scaphoid/,'손배뼈'],[/lunate/,'반달뼈'],[/triquetr/,'세모뼈'],[/pisiform/,'콩알뼈'],[/trapezium/,'큰마름뼈'],[/trapezoid/,'작은마름뼈'],[/capitate/,'알머리뼈'],[/hamate/,'갈고리뼈'],[/metacarpal/,'손허리뼈'],[/phalanx of (right|left) (thumb|index|middle|ring|little) finger|of (right|left) hand.*phalanx|finger/,'손가락뼈'],
[/hip bone|ilium|ischium|pubis/,'볼기뼈'],[/femur/,'넙다리뼈'],[/patella/,'무릎뼈'],[/tibia/,'정강뼈'],[/fibula/,'종아리뼈'],[/talus/,'목말뼈'],[/calcaneus/,'발꿈치뼈'],[/navicular/,'발배뼈'],[/cuboid/,'입방뼈'],[/cuneiform/,'쐐기뼈'],[/metatarsal/,'발허리뼈'],[/phalanx|toe/,'발가락뼈'],
// 혈관
[/ascending aorta/,'오름대동맥'],[/arch of aorta|aortic arch/,'대동맥활'],[/descending thoracic aorta/,'가슴대동맥'],[/abdominal aorta/,'배대동맥'],[/brachiocephalic trunk/,'팔머리동맥'],[/brachiocephalic vein/,'팔머리정맥'],[/common carotid/,'온목동맥'],[/internal carotid/,'속목동맥'],[/external carotid/,'바깥목동맥'],[/vertebral artery/,'척추동맥'],[/basilar/,'뇌바닥동맥'],
[/anterior cerebral/,'앞대뇌동맥'],[/middle cerebral/,'중간대뇌동맥'],[/posterior cerebral/,'뒤대뇌동맥'],[/cerebellar artery/,'소뇌동맥'],[/subclavian artery/,'빗장밑동맥'],[/subclavian vein/,'빗장밑정맥'],[/axillary artery/,'겨드랑동맥'],[/axillary vein/,'겨드랑정맥'],[/deep brachial/,'깊은위팔동맥'],[/brachial artery/,'위팔동맥'],[/brachial vein/,'위팔정맥'],[/radial artery/,'노동맥'],[/ulnar artery/,'자동맥'],[/palmar arch/,'손바닥동맥활'],[/cephalic vein/,'노쪽피부정맥'],[/basilic vein/,'자쪽피부정맥'],[/median cubital/,'팔오금중간정맥'],
[/coronary/,'심장동맥(관상동맥)'],[/pulmonary trunk/,'폐동맥줄기'],[/pulmonary artery/,'폐동맥'],[/pulmonary vein/,'폐정맥'],[/superior vena cava/,'위대정맥'],[/inferior vena cava/,'아래대정맥'],[/azygos/,'홀정맥'],[/hemiazygos/,'반홀정맥'],[/intercostal artery/,'갈비사이동맥'],[/intercostal vein/,'갈비사이정맥'],[/internal thoracic artery/,'속가슴동맥'],[/internal thoracic vein/,'속가슴정맥'],
[/celiac/,'복강동맥'],[/superior mesenteric artery/,'위창자간막동맥'],[/inferior mesenteric artery/,'아래창자간막동맥'],[/renal artery/,'콩팥동맥'],[/renal vein/,'콩팥정맥'],[/splenic artery/,'지라동맥'],[/hepatic artery/,'간동맥'],[/portal vein/,'간문맥'],[/hepatic vein/,'간정맥'],[/common iliac artery/,'온엉덩동맥'],[/internal iliac artery/,'속엉덩동맥'],[/external iliac artery/,'바깥엉덩동맥'],[/iliac vein/,'엉덩정맥'],
[/deep femoral artery|profunda femoris/,'깊은넙다리동맥'],[/circumflex femoral/,'넙다리휘돌이동맥'],[/femoral artery/,'넙다리동맥'],[/femoral vein/,'넙다리정맥'],[/great saphenous/,'큰두렁정맥'],[/small saphenous/,'작은두렁정맥'],[/popliteal artery/,'오금동맥'],[/popliteal vein/,'오금정맥'],[/anterior tibial artery/,'앞정강동맥'],[/posterior tibial artery/,'뒤정강동맥'],[/tibial vein/,'정강정맥'],[/fibular artery|peroneal artery/,'종아리동맥'],[/dorsalis pedis|dorsal artery of foot/,'발등동맥'],[/plantar arter/,'발바닥동맥'],[/genicular/,'무릎동맥·정맥'],[/jugular/,'목정맥'],[/sinus/,'정맥굴'],
// 신경계
[/cerebellum/,'소뇌'],[/medulla oblongata/,'숨뇌(연수)'],[/pons/,'다리뇌(교뇌)'],[/midbrain/,'중간뇌'],[/thalamus/,'시상'],[/hypothalamus/,'시상하부'],[/hippocampus/,'해마'],[/amygdala/,'편도체'],[/corpus callosum/,'뇌들보'],[/caudate/,'꼬리핵'],[/putamen/,'조가비핵'],[/globus pallidus/,'창백핵'],[/insula/,'뇌섬엽'],[/internal capsule/,'속섬유막'],[/fornix/,'뇌활'],[/white matter/,'대뇌 백질'],
[/precentral gyrus/,'중심앞이랑(운동피질)'],[/postcentral gyrus/,'중심뒤이랑(감각피질)'],[/superior frontal gyrus/,'위이마이랑'],[/middle frontal gyrus/,'중간이마이랑'],[/inferior frontal gyrus/,'아래이마이랑'],[/orbital gyrus/,'눈확이랑'],[/temporal gyrus/,'관자이랑'],[/fusiform/,'방추이랑'],[/parahippocampal/,'해마곁이랑'],[/cingulate/,'띠이랑'],[/angular gyrus/,'모이랑'],[/supramarginal/,'모서리위이랑'],[/parietal lobule/,'마루소엽'],[/occipital lobe/,'뒤통수엽'],
[/optic chiasm/,'시각교차'],[/optic tract/,'시각로'],[/optic nerve/,'시각신경'],[/oculomotor/,'눈돌림신경'],[/trochlear nerve/,'도르래신경'],[/ophthalmic nerve/,'눈신경'],[/frontal nerve/,'이마신경'],[/lacrimal nerve/,'눈물신경'],[/ciliary/,'섬모체신경'],[/spinal cord/,'척수'],[/colliculus/,'둔덕(위·아래)'],[/geniculate/,'무릎체'],[/mammillary/,'유두체'],[/commissure/,'맞교차'],[/nerve/,'신경'],
// 장기
[/heart|ventricle|atrium/,'심장'],[/lung|lobe of (right|left) lung/,'허파(폐)'],[/bronch/,'기관지'],[/trachea/,'기관'],[/larynx|thyroid cartilage|cricoid|epiglottis/,'후두'],[/liver|hepatic/,'간'],[/gallbladder/,'쓸개'],[/stomach/,'위'],[/duodenum/,'샘창자(십이지장)'],[/jejunum/,'빈창자'],[/ileum/,'돌창자'],[/colon/,'잘록창자(대장)'],[/cecum|caecum/,'막창자'],[/appendix/,'막창자꼬리(충수)'],[/rectum/,'곧창자'],[/esophagus|oesophagus/,'식도'],[/pancreas/,'이자(췌장)'],[/spleen/,'지라(비장)'],[/kidney/,'콩팥(신장)'],[/ureter/,'요관'],[/urinary bladder/,'방광'],[/thyroid gland/,'갑상샘'],[/adrenal|suprarenal/,'부신'],[/tongue/,'혀'],[/eyeball|eye|lens|cornea|retina/,'눈'],[/ear|cochlea|tympanic|ossicle|malleus|incus|stapes/,'귀'],[/pharyn/,'인두'],[/prostate/,'전립샘'],[/testis/,'고환'],[/thymus/,'가슴샘'],[/lymph/,'림프']];
function ko(n){const l=n.toLowerCase();for(const[r,k]of KO)if(r.test(l))return k;return ''}
const side=n=>/\bright\b/i.test(n)?'오른쪽':/\bleft\b/i.test(n)?'왼쪽':'';
let R,scene,cam,ctl,mat={},ready=false,reg='all',sel=null,xray=false,inited=false;const D={},parts=[];
const U={uSel:{value:-1}};
function init(){if(inited)return;inited=true;const st=$('astage');
 R=new THREE.WebGLRenderer({antialias:true});R.setPixelRatio(Math.min(devicePixelRatio,2));R.outputEncoding=THREE.sRGBEncoding;R.toneMapping=THREE.ACESFilmicToneMapping;R.toneMappingExposure=.95;st.appendChild(R.domElement);
 scene=new THREE.Scene();cam=new THREE.PerspectiveCamera(30,1.6,.01,20);
 scene.add(new THREE.HemisphereLight(0xc8d0e0,0x1a0c08,.6));const k=new THREE.DirectionalLight(0xfff1e0,1.4);k.position.set(1.2,2.2,2);scene.add(k);
 const r=new THREE.DirectionalLight(0x9fb6ff,1);r.position.set(-1.5,1.2,-2.2);scene.add(r);const f=new THREE.DirectionalLight(0xffd2b0,.5);f.position.set(-2,.4,1.5);scene.add(f);
 ctl=new THREE.OrbitControls(cam,R.domElement);ctl.enableDamping=true;ctl.minDistance=.15;ctl.maxDistance=5;ctl.screenSpacePanning=true;
 new ResizeObserver(size).observe(st);size();frame('all');
 R.domElement.addEventListener('pointerdown',e=>{down=[e.clientX,e.clientY]});
 R.domElement.addEventListener('pointerup',e=>{if(down&&Math.hypot(e.clientX-down[0],e.clientY-down[1])<5)pick(e)});
 LAYERS.forEach(L=>{if(L.on)load(L)});loop()}
let down=null;
function size(){const st=$('astage'),w=st.clientWidth,h=st.clientHeight;if(!w)return;R.setSize(w,h,false);cam.aspect=w/h;cam.updateProjectionMatrix()}
function frame(r){const[ ,c,d]=REG[r];ctl.target.set(...c);cam.position.set(c[0]+d*.25,c[1]+d*.15,c[2]+d*1.6);ctl.update()}
function mk(L){const m=new THREE.MeshStandardMaterial({vertexColors:true,roughness:L.id=='bone'?.7:.5,metalness:.02,transparent:false});
 m.onBeforeCompile=sh=>{sh.vertexShader=sh.vertexShader.replace('#include <common>','#include <common>\nattribute float aVis;').replace('#include <begin_vertex>','vec3 transformed=vec3(position)*aVis;')};return m}
async function load(L){if(D[L.id])return;D[L.id]={loading:1};const b=$('al-'+L.id);b.dataset.st='로딩';
 try{const meta=await (await fetch('atlas/'+L.id+'.json')).json(),txt=await (await fetch('atlas/'+L.id+'.b64.txt')).text();
  const s=atob(txt),u=new Uint8Array(s.length);for(let i=0;i<s.length;i++)u[i]=s.charCodeAt(i);
  const nv=meta.nv,q=new Uint16Array(u.buffer,0,nv*3),pos=new Float32Array(nv*3);for(let i=0;i<pos.length;i++){const a=i%3;pos[i]=meta.lo[a]+q[i]/65535*(meta.hi[a]-meta.lo[a])}
  const i16=new Uint16Array(u.buffer,nv*6,meta.nt*3),idx=new Uint32Array(meta.nt*3);let v0=0,t0=0;const P=[];
  meta.parts.forEach(([n,sy,rg,vc,tc],k)=>{for(let j=0;j<tc*3;j++)idx[t0*3+j]=i16[t0*3+j]+v0;P.push({n,sy,rg,v0,vc,t0,tc,L:L.id,ko:ko(n),sd:side(n)});v0+=vc;t0+=tc});
  const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(pos,3));g.setIndex(new THREE.BufferAttribute(idx,1));g.computeVertexNormals();
  const col=new Float32Array(nv*3);let s2=11;const rnd=()=>(s2=s2*16807%2147483647)/2147483647;
  P.forEach(p=>{const c=L.c.map(x=>x*(.85+rnd()*.3));p.c=c;for(let i=p.v0;i<p.v0+p.vc;i++)col.set(c,i*3)});
  g.setAttribute('color',new THREE.BufferAttribute(col,3));g.setAttribute('aVis',new THREE.BufferAttribute(new Float32Array(nv).fill(1),1));
  const me=new THREE.Mesh(g,mk(L));me.frustumCulled=false;me.visible=b.getAttribute('aria-pressed')=='true';scene.add(me);
  D[L.id]={mesh:me,P};parts.push(...P);b.dataset.st='';applyVis();list();xr()}
 catch(e){b.dataset.st='실패';D[L.id]=null}}
function applyVis(){for(const id in D){const d=D[id];if(!d||!d.mesh)continue;const a=d.mesh.geometry.attributes.aVis;d.P.forEach(p=>a.array.fill(reg=='all'||p.rg==reg?1:0,p.v0,p.v0+p.vc));a.needsUpdate=true}}
function xr(){const m=D.muscle&&D.muscle.mesh;if(!m)return;const on=xray&&LAYERS.some(L=>L.id!='muscle'&&L.id!='bone'&&$('al-'+L.id).getAttribute('aria-pressed')=='true')||xray;
 m.material.transparent=on;m.material.opacity=on?.18:1;m.material.depthWrite=!on;m.material.needsUpdate=true}
function paint(p,on){const d=D[p.L];const a=d.mesh.geometry.attributes.color;const c=on?[1,.55,.05]:p.c;for(let i=p.v0;i<p.v0+p.vc;i++)a.array.set(c,i*3);a.needsUpdate=true}
function choose(p,focus){if(sel)paint(sel,false);sel=p;if(!p){info();list();return}paint(p,true);
 if(focus){const pos=D[p.L].mesh.geometry.attributes.position.array;const bb=new THREE.Box3();for(let i=p.v0;i<p.v0+p.vc;i++)bb.expandByPoint(new THREE.Vector3(pos[3*i],pos[3*i+1],pos[3*i+2]));
  const c=bb.getCenter(new THREE.Vector3()),r=Math.max(bb.getSize(new THREE.Vector3()).length(),.08);const dir=cam.position.clone().sub(ctl.target).normalize();ctl.target.copy(c);cam.position.copy(c).add(dir.multiplyScalar(r*2.4+.12));ctl.update()}
 info();list()}
function info(){const p=sel,el=$('ainfo');if(!p){el.innerHTML='<p class="sub">3D에서 구조를 누르거나 목록에서 고르세요.</p>';return}
 const L=LAYERS.find(x=>x.id==p.L);el.innerHTML=`<h3>${p.ko||p.n}</h3><p class="sub">${p.ko?p.n:'영문 이름(한글 표기 준비 중)'}</p><dl><dt>계통</dt><dd>${SYS[p.sy]||L.n}</dd><dt>부위</dt><dd>${REG[p.rg][0]}${p.sd?' · '+p.sd:''}</dd></dl>`}
function list(){const q=$('aq').value.trim().toLowerCase(),on=new Set(LAYERS.filter(L=>$('al-'+L.id).getAttribute('aria-pressed')=='true').map(L=>L.id));
 const seen=new Set(),out=[];for(const p of parts){if(!on.has(p.L)||(reg!='all'&&p.rg!=reg))continue;if(q&&!(p.n.toLowerCase().includes(q)||p.ko.includes(q)))continue;const key=p.L+(p.ko||p.n)+p.sd;if(seen.has(key))continue;seen.add(key);out.push(p)}
 $('acount').textContent=out.length+'개';const lim=out.slice(0,300);
 $('alist').innerHTML=lim.map((p,i)=>`<button class="ai" data-i="${parts.indexOf(p)}" aria-current="${sel&&(sel.ko||sel.n)==(p.ko||p.n)&&sel.sd==p.sd&&sel.L==p.L}"><i style="background:rgb(${LAYERS.find(L=>L.id==p.L).c.map(x=>x*255|0)})"></i>${p.ko||p.n}${p.sd?` <small>${p.sd}</small>`:''}${p.ko?`<small>${p.n.replace(/^(Right|Left) /,'')}</small>`:''}</button>`).join('')+(out.length>300?`<p class="sub">검색으로 더 좁혀 보세요 (${out.length-300}개 더)</p>`:'')}
function pick(e){const rc=new THREE.Raycaster(),r=R.domElement.getBoundingClientRect();rc.setFromCamera({x:(e.clientX-r.left)/r.width*2-1,y:-(e.clientY-r.top)/r.height*2+1},cam);
 const ms=Object.values(D).filter(d=>d&&d.mesh&&d.mesh.visible&&!(d.mesh.material.transparent)).map(d=>d.mesh);const h=rc.intersectObjects(ms)[0];if(!h){choose(null);return}
 const d=Object.values(D).find(d=>d&&d.mesh==h.object);const p=d.P.find(p=>h.faceIndex>=p.t0&&h.faceIndex<p.t0+p.tc);choose(p,false)}
function loop(){requestAnimationFrame(loop);if(document.body.dataset.pg!='atlas')return;ctl.update();R.render(scene,cam)}
$('alay').onclick=e=>{const b=e.target.closest('[data-l]');if(!b)return;const on=b.getAttribute('aria-pressed')!='true';b.setAttribute('aria-pressed',on);const L=LAYERS.find(x=>x.id==b.dataset.l);
 if(on)load(L);if(D[L.id]&&D[L.id].mesh)D[L.id].mesh.visible=on;if(!on&&sel&&sel.L==L.id)choose(null);xr();list()};
$('areg').onclick=e=>{const b=e.target.closest('[data-g]');if(!b)return;reg=b.dataset.g;document.querySelectorAll('#areg button').forEach(x=>x.setAttribute('aria-pressed',x==b));applyVis();frame(reg);list()};
$('axr').onclick=()=>{xray=!xray;$('axr').setAttribute('aria-pressed',xray);xr()};
$('aq').oninput=list;
$('alist').onclick=e=>{const b=e.target.closest('[data-i]');if(b)choose(parts[+b.dataset.i],true)};
$('ahome').onclick=()=>{frame(reg)};
window.__atlasInit=()=>{init();setTimeout(size,0)};
})();
