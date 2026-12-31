"""Final geometry: raw meshes -> corrected, prepared, measured parts (cached) for both levels of detail."""
import sys,os,re,json,pickle,collections; sys.path.insert(0,'tools')
import numpy as np, scene, layers, pack, glb
from cuts import weld,geo,cut
from scipy.spatial import cKDTree
S=json.load(open('work/structures.json')); C=json.load(open('work/candidates.json'))
cname={(r['file'],mn):r['name'] for r in C.values() for mn in r['meshes']}
want=collections.defaultdict(list)
for i,e in S.items():
    for f,m,side in e['meshes']: want[(f,m)].append((i,side))
MAT=layers.MAT; P=[]
def add(i,side,v,t,m): 
    if len(t): P.append(dict(id=i,side=side,v=np.asarray(v,float),t=np.asarray(t),m=np.asarray(m,np.uint8)))
def tri_mats(o,l,name):
    lm=o.geo.get('LayerElementMaterial'); idx=np.asarray(o.geo.get('PolygonVertexIndex').props[0],np.int64); ends=np.where(idx<0)[0]; L=np.diff(np.concatenate([[-1],ends]))
    pm=np.asarray(lm.get('Materials').props[0]) if lm is not None else np.zeros(1,int)
    if len(pm)!=len(L): pm=np.full(len(L),pm[0] if len(pm) else 0)
    tm=np.concatenate([np.tile(pm[np.where(L==n)[0]],n-2) for n in np.unique(L) if n>=3]); names=o.mats or ['']; nn=max(tm.max()+1,len(names)); g=lambda i:names[min(i,len(names)-1)]
    return tm,np.array([not(l=='skin' and g(i)=='Skin-in') for i in range(nn)]),np.array([MAT[layers.material(l,name,g(i))] for i in range(nn)])
raw={}
for f in sorted({f for f,_ in want if f!='HRA'}):
    for o in scene.load(f'raw/zanatomy-fbx/{f}.fbx'):
        if (f,o.name) not in want or o.geo is None: continue
        v,t=scene.mesh(o)
        for i,side in want[(f,o.name)]:
            l=S[i]['layer']; tm,keep,codes=tri_mats(o,l,cname.get((f,o.name),o.name)); k=keep[tm]; raw.setdefault(i,[]).append((side,v,t[k],codes[tm][k]))
one=lambda i:weld(*raw[i][0][1:3])
FIX=collections.defaultdict(list)
for i,e in S.items():
    if e.get('fix') and e['fix']!='hra': FIX[e['fix']].append(i)
fid={k:v[0] for k,v in FIX.items()}; IN=MAT['intestine']
du=weld(*raw['2944'][0][1:3]); sb=one(fid['jejunum']); d,_=cKDTree(du[0]).query(sb[0]); fs=geo(*sb,int(d.argmin())); ac=one(fid['ascending']); d,_=cKDTree(ac[0]).query(sb[0]); L=fs[int(d.argmin())]
a,b=cut(*sb,fs,.4*L); add(fid['jejunum'],'M',*a,np.full(len(a[1]),IN)); add(fid['ileum'],'M',*b,np.full(len(b[1]),IN))
a,b=cut(*ac,ac[0][:,1],94.9); add(fid['caecum'],'M',*a,np.full(len(a[1]),IN)); add(fid['ascending'],'M',*b,np.full(len(b[1]),IN))
dc=one(fid['descending']); tc=one('2984'); d,_=cKDTree(tc[0]).query(dc[0]); fd=geo(*dc,np.where(d<.3)[0]); a,b=cut(*dc,fd,37.8); add(fid['descending'],'M',*a,np.full(len(a[1]),IN)); add(fid['sigmoid'],'M',*b,np.full(len(b[1]),IN))
rc=one(fid['rectum']); a,b=cut(*rc,rc[0][:,1],83.0); add(fid['anal'],'M',*a,np.full(len(a[1]),IN)); add(fid['rectum'],'M',*b,np.full(len(b[1]),IN))
skip={x for v in FIX.values() for x in v}
for i,l in raw.items():
    if i in skip: continue
    by=collections.defaultdict(list)
    for side,v,t,m in l: by[side].append((v,t,m))
    for side,ms in by.items():
        o=0; V,T,Mm=[],[],[]
        for v,t,m in ms: V.append(v); T.append(t+o); Mm.append(m); o+=len(v)
        add(i,side,np.vstack(V),np.vstack(T),np.concatenate(Mm))
# female organs (HRA), placed over the bladder of the male-based pelvis: scale and shift are approximate by design
U={'fundus':['VH_F_fundus_of_uterus','VH_F_cornua'],'body':['VH_F_body_of_uterus'],'isthmus':['VH_F_lower_uterine_segment'],'cervix':['VH_F_cervix','VH_F_external_cervical_os']}
g={nm:(v*100,t) for p in ('uterus','ovary_l','ovary_r','tube_l','tube_r') for nm,v,t,_ in glb.load(f'raw/hra/{p}.glb')}
def place(v): return (v-np.array([-1.25,3.0,-5.5]))*0.88+np.array([0,90.3,.6])
def join(ns):
    V,T,o=[],[],0
    for n in ns: v,t=g[n]; V.append(v); T.append(t+o); o+=len(v)
    return weld(np.vstack(V),np.vstack(T),1e-3)
for i,e in S.items():
    for f,m,side in e['meshes']:
        if f!='HRA': continue
        ns=U.get(m) or [n for n in g if n==f"VH_F_{'left' if m[-1]=='l' else 'right'}_ovary" or (m.startswith('tube') and n.endswith('_'+m[-1].upper()) and 'ovary' not in n)] if not m.startswith('ovary') else [f"VH_F_{'left' if m[-1]=='l' else 'right'}_ovary"]
        v,t=join(ns); add(i,side,place(v),t,np.full(len(t),MAT['gonad' if m.startswith('ovary') else 'uterus']))
Q=dict(layers.Q); Q['repro-f']=(.35,.010,1,0)
AO=dict(bone=2.6,muscle=2.2,cns=1.2,heart=2.0,digestive=2.2,urinary=2,repro=1.5,endocrine=1,respiratory=2,joint=.8,sense=.6); AO['repro-f']=1.2
def prep(scale_e,scale_r,out):
    A=[]
    for p in P:
        e=S[p['id']]; l=e['layer']; ed,er,it,sm=Q[l]
        if re.search('ntercostal',e['en']) and l=='muscle': ed,er=ed*1.7,er*2.2
        A.append(dict(id=p['id'],side=p['side'],layer=l,v=p['v'],t=p['t'],m=p['m'],edge=ed*scale_e,err=er*scale_r,target=16,iters=it,smooth=sm,ao=AO.get(l,0)))
    pack.run(A,'tools/meshprep',f'work/{out}'); pickle.dump([{k:a[k] for k in('id','side','layer','v','n','t','m','ao')} for a in A],open(f'work/{out}.pkl','wb')); print(out,len(A),'parts',sum(len(a['t']) for a in A),'tris')
prep(1,1,'hi'); prep(1.6,3.2,'lo')
