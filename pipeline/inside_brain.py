"""Packs the parts of the open brain into a layer of their own and adds them to the manifest.
Run after final.py and inside.py: tools/venv/bin/python tools/inside_brain.py <project>/public/models"""
import sys,os,json,pickle,numpy as np; sys.path.insert(0,'tools'); import pack; from layers import MAT
OUT=sys.argv[1]; S=pickle.load(open('brain/solids.pkl','rb')); import scipy.ndimage as nd; NEW=nd.gaussian_filter(np.load('brain/tissue2.npz')['new'].astype(np.float32),5); CING=nd.gaussian_filter((np.load('brain/tissue4.npz')['P']==3).astype(np.float32),5); PONS=np.load('brain/fill.npz')['A']; LO=np.array([-7.24,153.64,-10.24]); H=.04
at=lambda G,v:G[tuple(np.clip(np.round((v[:,::-1]-LO[::-1])/H).astype(int),0,np.array(G.shape)-1).T)]
def paint(k,v,t,plain,drawn):
    """Triangles of a piece that the model has only in part."""
    c=v[t].mean(1); m=np.zeros(len(t),bool)
    if k=='cing': m=at(NEW,c)>.5*at(CING,c)
    if k=='mcp': m=at(PONS,c+np.array([.06,0,0]))!=5
    return np.where(m,MAT[drawn],MAT[plain]).astype(np.uint8)
# piece: structure, material, error of the simplification, occlusion reach, seen from outside
B='brain'; P={
 'cortex':(B,'cortex',.040,1.1,1),'white':(B,'white',.040,1.1,1),'cbc':(B,'cerebellum',.022,1.0,1),'cbw':(B,'white',.018,.9,1),'stem':(B,'brainstem',.014,1.0,1),'opt':(B,'white',.010,.6,1),'sept':(B,'white',.010,.6,1),'hc':(B,'white',.010,.5,1),
 'lv':('lateral-ventricle','csf',.010,.7,0),'v3':('third-ventricle','csf',.007,.6,0),'aq':('aqueduct-of-midbrain','csf',.004,.2,0),'v4':('fourth-ventricle','csf',.008,.6,0),'cp':('choroid-plexus','choroid',.007,.35,0),
 'th':('thalamus','thalamus',.008,.8,0),'hy':('hypothalamus','thalamus',.007,.5,0),'pin':('pineal-gland','gland',.005,.4,0),'stn':('subthalamic-nucleus','subthalamic-scheme',.004,.3,0),
 'cau':('caudate-nucleus','striatum',.008,.6,0),'put':('putamen','striatum',.008,.7,0),'gp':('globus-pallidus','pallidum',.007,.6,0),'cla':('claustrum','claustrum-scheme',.008,.5,0),'amy':('amygdaloid-body','amygdala',.007,.6,0),
 'cc':('corpus-callosum','commissure',.010,.8,0),'fx':('fornix','fornix',.006,.35,0),'ic':('internal-capsule','internal-capsule',.008,.6,0),'ac':('anterior-commissure','commissure',.004,.25,0),'exc':('external-capsule','capsule-scheme',.008,.5,0),'ext':('extreme-capsule','capsule-scheme',.008,.5,0),
 'hip':('hippocampus','hippocampus',.007,.6,0),'dg':('dentate-gyrus','dentate-gyrus-scheme',.005,.3,0),'cing':('cingulate-gyrus','limbic',.018,.9,0),'para':('parahippocampal-gyrus','limbic',.016,.8,0),
 'vermis':('vermis-of-cerebellum','vermis',.014,.9,0),'dn':('dentate-nucleus','dentate-nucleus-scheme',.006,.3,0),'mcp':('middle-cerebellar-peduncle','peduncle',.010,.7,0),'rn':('red-nucleus','red-nucleus',.005,.4,0)}
# how far each piece moves when the brain is taken apart (the left one of a pair is the mirror of the right one)
OFF={'cortex':(-7.5,6.2,-6.0),'white':(-7.5,6.2,-6.0),'cbc':(-5.0,-7.0,-7.2),'cbw':(0,-6.8,-6.6),'stem':(0,-7.0,2.4),'opt':(0,-4.6,5.6),'sept':(0,3.0,4.2),'hc':(0,.9,-5.6),
 'lv':(-2.0,2.6,-1.4),'v3':(0,-.6,2.4),'aq':(0,-3.6,-2.8),'v4':(0,-6.4,-2.6),'cp':(-1.4,1.2,-5.6),'th':(-1.2,-.4,-.9),'hy':(0,-3.4,3.6),'pin':(0,-1.6,-4.6),'stn':(-1.0,-2.7,.2),
 'cau':(-2.6,1.7,6.2),'put':(-5.0,2.1,9.4),'gp':(-4.2,-.7,8.2),'cla':(-7.0,.6,12.6),'amy':(-2.4,-4.8,7.6),'cc':(0,5.2,3.4),'fx':(-.6,-.2,-4.3),'ic':(-3.4,-1.3,5.0),'ac':(0,-2.7,6.6),'exc':(-6.0,-1.7,10.8),'ext':(-8.0,2.9,14.4),
 'hip':(-2.6,-3.7,-2.0),'dg':(-1.9,-4.9,-2.0),'cing':(-2.0,8.6,3.6),'para':(-3.0,-6.6,-2.6),'vermis':(0,-5.0,-8.8),'dn':(-2.6,-6.6,-7.6),'mcp':(-3.4,-7.2,-.6),'rn':(-.8,-4.1,1.6)}
TWO={k for k in P if k not in('cbw','stem','opt','sept','hc','v3','aq','v4','hy','pin','cc','ac','vermis')}
def shift(q,side): x,y,z=OFF[q]; return [-x if side=='L' else x,y,z]
if sys.argv[2:]==['offsets']:
    man=json.load(open(f'{OUT}/manifest.json')); n=next(i for i,l in enumerate(man['layers']) if l['id']=='brain-in'); rows=[p for p in man['parts'] if p[2]==n]; order_=[(q,s) for q in P for s in('RL' if q in TWO else 'M')]; assert [(P[q][0],s) for q,s in order_]==[(p[0],p[1]) for p in rows]
    for (q,s),p in zip(order_,rows): p[7]=shift(q,s)
    json.dump(man,open(f'{OUT}/manifest.json','w'),ensure_ascii=False,separators=(',',':')); sys.exit('deslocamentos trocados')
def level(name,k):
    A=[]
    for q,(slug,mat,err,ao,outer) in P.items():
        v,t=S[q]; m=paint(q,v,t,mat,{'cing':'limbic-scheme','mcp':'peduncle-scheme'}[q]) if q in('cing','mcp') else np.full(len(t),MAT[mat],np.uint8); A.append(dict(q=q,v=v.astype(np.float32),t=t.astype(np.uint32),m=m,edge=9.,err=err*k,target=16,iters=0,smooth=0,ao=ao))
    pack.run(A,'tools/meshprep',f'work/brain-{name}'); out=[]
    for a in A:
        if a['q'] in TWO: a['v']=np.minimum(a['v'],np.array([-.009,1e9,1e9],np.float32))   # nothing of one half is left on the other side of the median plane
        if a['q'] in TWO:
            out.append({**a,'side':'R'}); b={**a,'side':'L','v':a['v']*np.array([-1,1,1],np.float32),'n':a['n']*np.array([-1,1,1],np.float32),'t':a['t'][:,[0,2,1]]}; b['t'],o=order(b['t']); b.update({x:b[x][o] for x in('v','n','m','ao')}); out.append(b)
        else: out.append({**a,'side':'M'})
    return out
def order(t):
    """Vertices numbered as they are first used, which the index code needs."""
    f=t.reshape(-1); u,i=np.unique(f,return_index=True); o=u[np.argsort(i)]; r=np.zeros(len(u),np.uint32); r[o]=np.arange(len(o)); return r[f].reshape(-1,3),o
def open_edges(v,t):
    _,i=np.unique(np.round(v/pack.STEP).astype(int),axis=0,return_inverse=True); t=i.reshape(-1)[t]; E=np.sort(np.vstack([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]),1); E=E[E[:,0]!=E[:,1]]; _,c=np.unique(E,axis=0,return_counts=True); return int((c%2).sum())
hi,lo=level('hi',1.),level('lo',2.6)
for a,b in zip(hi,lo):
    if a['side']!='L': print(f"{a['q']:7s}{a['side']} {len(a['t']):6d} {len(b['t']):6d} abertas",open_edges(a['v'],a['t']),open_edges(b['v'],b['t']))
ih,mh=pack.pack_layer(hi,f'{OUT}/brain-in.bin'); il,ml=pack.pack_layer(lo,f'{OUT}/brain-in.lo.bin'); man=json.load(open(f'{OUT}/manifest.json')); keep=[i for i,l in enumerate(man['layers']) if l['id']!='brain-in']; assert keep==list(range(len(keep))); man['layers']=man['layers'][:len(keep)]; n=len(keep); man['parts']=[p for p in man['parts'] if p[2]<n]; peel=next(p for p in man['parts'] if p[0]=='thalamus')[9]
lod=lambda i:dict(origin=[round(x,4) for x in i['origin']],verts=i['verts'],indices=i['indices'],bytes=i['bytes']); man['layers'].append(dict(id='brain-in',hi=lod(ih),lo=lod(il)))
for a,x,y in zip(hi,mh,ml):
    slug,_,_,_,outer=P[a['q']]; off=shift(a['q'],a['side']); r=lambda z:[round(float(w),2) for w in z]; man['parts'].append([slug,a['side'],n,x,y,r(a['v'].min(0)),r(a['v'].max(0)),off,[0,0,1],peel,'99999999' if outer else '00000000',2])
json.dump(man,open(f'{OUT}/manifest.json','w'),ensure_ascii=False,separators=(',',':')); print('pecas',len(hi),'estruturas',len({P[a['q']][0] for a in hi}),'tri',ih['indices']//3,il['indices']//3,'MB %.2f %.2f'%(ih['bytes']/1e6,il['bytes']/1e6),'manifesto',os.path.getsize(f'{OUT}/manifest.json'))
