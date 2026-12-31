"""Packs the parts of the open heart into a layer of their own and adds them to the manifest.
Run after final.py: tools/venv/bin/python tools/inside.py <project>/public/models"""
import sys,os,json,pickle,numpy as np; sys.path.insert(0,'tools'); sys.path.insert(0,'heart'); import pack; from layers import MAT; from tri import raw; from clip import compact
OUT=sys.argv[1]; load=lambda f:pickle.load(open(f'heart/{f}.pkl','rb')); SO,CO,S1,S2,S3=load('solids'),load('cords'),load('scheme1'),load('scheme2'),load('scheme3')
def join(L):
    V,F,o=[],[],0
    for v,f in L: V.append(np.asarray(v,float)); F.append(np.asarray(f)+o); o+=len(v)
    return np.vstack(V),np.vstack(F)
model=lambda nm:join([(a[2],a[3]) for a in raw(nm) if a[0]=='CardioVascular41'])
# slug: [(geometry, material)], share of detail (edge, error, occlusion reach), cut (0 whole, 1 cut open, 2 cut and capped), shift when taken apart
W=(.3,.0045,1.3); F=(.2,.004,.7); T=(.16,.0035,.35)
P=[('right-atrium',[(SO['right-atrium'],'myocardium')],W,2,(-5.2,.6,-.8)),
 ('right-ventricle',[(SO['right-ventricle'],'myocardium')],W,2,(-2.4,-4.8,3.2)),
 ('left-atrium',[(SO['left-atrium'],'myocardium')],W,2,(3.4,4.8,-3.4)),
 ('left-ventricle',[(SO['left-ventricle'],'myocardium')],W,2,(5.6,-1.6,.4)),
 ('interventricular-septum',[(SO['interventricular-septum'],'myocardium')],W,2,(1.2,-1.6,1.2)),
 ('interatrial-septum',[(SO['interatrial-septum'],'myocardium')],W,2,(-1.4,2.2,-2)),
 ('inferior-leaflet-of-right-atrioventricular-valve',[(CO['inf']['leaf'],'valve')],F,0,(-3,-.5,1.3)),
 ('septal-leaflet-of-right-atrioventricular-valve',[(CO['sep']['leaf'],'valve')],F,0,(-3,-.5,1.3)),
 ('superior-leaflet-of-right-atrioventricular-valve',[(join(S1['superior-leaflet-of-right-atrioventricular-valve']),'valve-scheme')],F,0,(-3,-.5,1.3)),
 ('chordae-tendineae-of-right-atrioventricular-valve',[(CO['inf']['cords'],'valve'),(CO['sep']['cords'],'valve'),(join(S1['cords-right']),'valve-scheme')],T,0,(-2.8,-1.5,1.9)),
 ('posterior-leaflet-of-left-atrioventricular-valve',[(CO['post']['leaf'],'valve')],F,0,(2.2,2.2,-1)),
 ('anterior-leaflet-of-left-atrioventricular-valve',[(join(S1['anterior-leaflet-of-left-atrioventricular-valve']),'valve-scheme')],F,0,(2.2,2.2,-1)),
 ('chordae-tendineae-of-left-atrioventricular-valve',[(CO['post']['cords'],'valve'),(join(S1['cords-left']),'valve-scheme')],T,0,(2.9,1.2,-.6)),
 ('superior-papillary-muscle-of-left-ventricle',[(join(S1['superior-papillary-muscle-of-left-ventricle']),'myocardium-scheme')],F,0,(3.9,.1,-.1)),
 ('inferior-papillary-muscle-of-left-ventricle',[(model('Inferior papillary muscle of left ventricle'),'myocardium')],F,0,(3.9,.1,-.1)),
 ('anterior-papillary-muscle-of-right-ventricle',[(model('Anterior papillary muscle of right ventricle'),'myocardium')],F,0,(-2.5,-2.8,2.5)),
 ('inferior-papillary-muscle-of-right-ventricle',[(model('Inferior papillary muscle of right ventricle'),'myocardium')],F,0,(-2.5,-2.8,2.5)),
 ('septal-papillary-muscle-of-right-ventricle',[(model('Septal papillary muscle of right ventricle'),'myocardium')],F,0,(-1.2,-1.2,2.2)),
 ('right-coronary-leaflet',[(model('Right coronary leaflet'),'valve')],F,0,(-1.4,5.2,1)),
 ('left-coronary-leaflet',[(model('Left coronary leaflet'),'valve')],F,0,(-1.4,5.2,1)),
 ('non-coronary-leaflet',[(model('Non-coronary leaflet'),'valve')],F,0,(-1.4,5.2,1)),
 ('right-semilunar-leaflet-of-pulmonary-valve',[(model('Right semilunar leaflet of pulmonary valve'),'valve')],F,0,(.6,6.6,3.6)),
 ('left-semilunar-leaflet-of-pulmonary-valve',[(model('Left semilunar leaflet of pulmonary valve'),'valve')],F,0,(.6,6.6,3.6)),
 ('anterior-semilunar-leaflet-of-pulmonary-valve',[(model('Anterior semilunar leaflet of pulmonary valve'),'valve')],F,0,(.6,6.6,3.6)),
 ('right-coronary-artery',[(join(S3['right-coronary-artery']),'artery')],T,1,(-5,-.8,4.6)),
 ('right-marginal-branch-of-right-coronary-artery',[(join(S3['right-marginal-branch']),'artery')],T,1,(-5,-2.2,5)),
 ('inferior-interventricular-artery',[(join(S3['inferior-interventricular-artery']),'artery-scheme')],T,1,(-.4,-6.2,1)),
 ('right-inferolateral-branch-of-right-coronary-artery',[(model('Right inferolateral branch of right coronary artery'),'artery')],T,1,(3.4,-5.4,-1.4)),
 ('left-coronary-artery',[(model('Left coronary artery'),'artery')],T,1,(5.4,2.4,5)),
 ('anterior-interventricular-artery',[(model('Anterior interventricular artery'),'artery')],T,1,(5.4,.6,5.4)),
 ('circumflex-artery-of-heart',[(model('Circumflex artery of heart'),'artery')],T,1,(8,1.6,1)),
 ('septal-branches-of-anterior-interventricular-artery',[(model('Septal branches of anterior interventricular artery'),'artery')],T,1,(4.6,.2,4.6)),
 ('coronary-sinus',[(model('Coronary sinus'),'vein')],T,1,(4.6,-2.6,-4.6)),
 ('great-cardiac-vein',[(model('Great cardiac vein'),'vein')],T,1,(6.8,-.6,3.4)),
 ('middle-cardiac-vein',[(model('Middle cardiac vein'),'vein')],T,1,(1.6,-6.6,.2)),
 ('sinu-atrial-node',[(join(S2['sinu-atrial-node']),'conduction')],F,0,(-5.2,.6,-.8)),
 ('atrioventricular-node',[(join(S2['atrioventricular-node']),'conduction')],F,0,(1.2,-1.6,1.2)),
 ('atrioventricular-bundle',[(join(S2['atrioventricular-bundle']),'conduction')],T,0,(1.2,-1.6,1.2)),
 ('right-bundle-branch',[(join(S2['right-bundle']),'conduction')],T,0,(1.2,-1.6,1.2)),
 ('left-bundle-branch',[(join(S2['left-bundle']),'conduction')],T,0,(1.2,-1.6,1.2)),
 ('subendocardial-branches',[(join(S2['subendocardial-branches']),'conduction')],T,1,(1.2,-1.6,1.2)),
 ('cardiac-plexus',[(join(S3['cardiac-plexus']),'nerve-scheme')],T,0,(-.4,6.4,-1)),
 ('pericardium',[(join(S3['pericardium']),'pericardium')],(.4,.012,1.5),2,(0,-12.5,0))]
# seen from outside; the walls enclose the others
OUTER={p[0] for p in P if p[3] and 'sept' not in p[0] and p[0]!='subendocardial-branches'}|{'sinu-atrial-node','cardiac-plexus'}
def level(name,se,sr):
    A=[]
    for slug,G,(e,r,ao),cut,off in P:
        v,t=join([g for g,_ in G]); m=np.concatenate([np.full(len(g[1]),MAT[x],np.uint8) for g,x in G]); A.append(dict(slug=slug,v=v.astype(np.float32),t=t.astype(np.uint32),m=m,edge=e*se,err=r*sr,target=16,iters=0 if cut==2 or 'scheme' in G[0][1] else 1,smooth=0,ao=ao))
    pack.run(A,'tools/meshprep',f'work/inside-{name}'); return A
def open_edges(v,t):
    _,i=np.unique(np.round(v/pack.STEP).astype(int),axis=0,return_inverse=True); t=i.reshape(-1)[t]; E=np.sort(np.vstack([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]),1); E=E[E[:,0]!=E[:,1]]; _,c=np.unique(E,axis=0,return_counts=True); return int((c%2).sum())
hi,lo=level('hi',1,1),level('lo',2,3.4)
for p,a,b in zip(P,hi,lo): print(f"{p[0]:55s} {len(a['t']):6d} {len(b['t']):6d}",'abertas',open_edges(a['v'],a['t']),open_edges(b['v'],b['t']) if p[3]==2 else '')
ih,mh=pack.pack_layer(hi,f'{OUT}/heart-in.bin'); il,ml=pack.pack_layer(lo,f'{OUT}/heart-in.lo.bin'); man=json.load(open(f'{OUT}/manifest.json')); man['layers']=[l for l in man['layers'] if l['id']!='heart-in']; n=len(man['layers']); man['parts']=[p for p in man['parts'] if p[2]<n]; heart=next(p for p in man['parts'] if p[0]=='left-ventricle')
lod=lambda i:dict(origin=[round(x,4) for x in i['origin']],verts=i['verts'],indices=i['indices'],bytes=i['bytes']); man['layers'].append(dict(id='heart-in',hi=lod(ih),lo=lod(il)))
for p,a,x,y in zip(P,hi,mh,ml):
    q=a['v']-a['v'].mean(0); ax=np.linalg.svd(q[::max(1,len(q)//2000)],full_matrices=False)[2][0]; man['parts'].append([p[0],'M',n,x,y,[round(float(z),2) for z in a['v'].min(0)],[round(float(z),2) for z in a['v'].max(0)],list(p[4]),[round(float(z),3) for z in ax],heart[9],'99999999' if p[0] in OUTER else '00000000',p[3]])
json.dump(man,open(f'{OUT}/manifest.json','w'),ensure_ascii=False,separators=(',',':')); print('peças',len(P),'tri',ih['indices']//3,il['indices']//3,'MB %.2f %.2f'%(ih['bytes']/1e6,il['bytes']/1e6),'manifesto',os.path.getsize(f'{OUT}/manifest.json'))
