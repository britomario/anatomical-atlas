"""Measure every part (depth, peel step, exploded position) and write the web binaries."""
import sys,os,re,json,pickle,collections; sys.path.insert(0,'tools')
import numpy as np, pack
from scipy.spatial import cKDTree
OUT=sys.argv[1]; S=json.load(open('work/structures.json')); X=json.load(open('work/expose.json'))
H=pickle.load(open('work/hi.pkl','rb')); L=pickle.load(open('work/lo.pkl','rb'))
def anc(i):
    while i: yield i; i=S[i]['parent']
# ---- superficial / deep: official compartments first, otherwise measured exposure
SUP={'g2477','g2495','g2655','g2597','g2643','g2651'}; DEEP={'g2490','g2511','g2664','g2603','g2041'}
FORCE={'2600':'d','2458':'s','2469':'d','2307':'s','2619':'d','2204':'d','2412':'d','2153':'d','2164':'d'}
comp={}
def sd(i):
    if i in FORCE: return FORCE[i]
    a=set(anc(i))
    if a&DEEP: return 'd'
    if a&SUP: return 's'
    c=next((g for g in anc(S[i]['parent']) if S[g]['pick']),None)
    ks=[k for k in X if c in set(anc(k))] if c else [i]
    return 's' if np.mean([X[k] for k in ks])>=.25 else 'd'
lay={}
for i in {p['id'] for p in H}:
    l=S[i]['layer']; lay[i]={'muscle':'muscle-'+('s' if sd(i)=='s' else 'd') if l=='muscle' else l,'repro-f':'repro'}.get(l,l) if l in('muscle','repro-f') else l
print('superficial:',', '.join(sorted(S[i]['en'] for i in lay if lay[i]=='muscle-s')))
print('deep:',', '.join(sorted(S[i]['en'] for i in lay if lay[i]=='muscle-d')))
# ---- depth below the skin
skin=np.vstack([p['v'] for p in H if p['layer']=='skin']); sk=cKDTree(skin[::3])
for p in H: d,_=sk.query(p['v'][::max(1,len(p['v'])//400)]); p['depth']=float(d.mean())
STAGE={'skin':(0,.13),'fascia':(.13,.18),'muscle-s':(.18,.36),'muscle-d':(.36,.54),'vein':(.54,.70),'artery':(.54,.70),'nerve':(.54,.70),'lymph':(.54,.70),'digestive':(.70,.92),'respiratory':(.70,.92),'urinary':(.70,.92),'repro':(.70,.92),'endocrine':(.70,.92),'heart':(.70,.92),'cns':(.70,.92),'sense':(.70,.92),'joint':(.92,.98),'bone':(1.01,1.01)}
grp=collections.defaultdict(list)
for p in H: grp[STAGE[lay[p['id']]]].append(p)
for (a,b),ps in grp.items():
    # both sides of a structure leave together
    by=collections.defaultdict(list)
    for p in ps: by[p['id']].append(p['depth'])
    order=sorted(by,key=lambda i:np.mean(by[i])); r={i:k/max(1,len(order)-1) for k,i in enumerate(order)}
    for p in ps: p['peel']=round(a+(b-a)*(.04+.96*r[p['id']]),4) if a<1 else 1.01
# ---- exploded view
def cen(p):
    t=p['v'][p['t']]; ar=np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1); return (t.mean(1)*ar[:,None]).sum(0)/max(1e-9,ar.sum())
for p in H: p['c']=cen(p)
B={(p['id'],p['side']):p for p in H}
def ends(i,s,top):
    v=B[(i,s)]['v']; y=v[:,1]; return v[y>y.max()-2.5].mean(0) if top else v[y<y.min()+2.5].mean(0)
AX={}
for s in 'LR':
    AX['U'+s]=np.array([ends('1180',s,True),ends('1180',s,False),(ends('1210',s,False)+ends('1230',s,False))/2,B[('1278/III' if ('1278/III',s) in B else '1269',s)]['c']])
    AX['L'+s]=np.array([ends('1360',s,True),ends('1360',s,False),ends('1397',s,False),B[('1448',s)]['c']])
def near(poly,q):
    best=None
    for a,b in zip(poly[:-1],poly[1:]):
        t=np.clip(((q-a)@(b-a))/((b-a)@(b-a)),0,1); r=a+t*(b-a); d=np.linalg.norm(q-r)
        if best is None or d<best[0]: best=(d,r)
    return best[1]
UL={'shoulder':(16,6,0),'arm':(24,0,0),'elbow':(28,-7,0),'forearm':(33,-14,0),'hand':(38,-27,6)}
LL={'hip':(11,-4,0),'thigh':(15,-14,0),'knee':(17,-24,0),'leg':(19,-34,0),'foot':(21,-46,5)}
RC=collections.defaultdict(list)
for p in H: r=S[p['id']]['regions'][0]; RC[r].append(p['c']*[np.sign(p['c'][0]) if r in UL or r in LL else 1,1,1])
RC={k:np.median(v,0) for k,v in RC.items()}; RC['skull']=np.array([0,157.5,1.5]); RC['brain']=np.array([0,160.5,-1.]); RC['neck']=np.array([0,146.,-1.])
TR={'skull':(0,34,0),'brain':(0,34,0),'eye':(0,34,3),'ear':(0,34,0),'nose':(0,34,6),'mouth':(0,28,6),'neck':(0,20,0),'chest':(0,6,0),'mediast':(0,4,14),'lungs':(0,5,2),'abdomen':(0,-6,12),'abwall':(0,-5,4),'pelvis':(0,-14,2),'back':(0,0,-16)}
def off(p):
    e=S[p['id']]; r=e['regions'][0]; l=lay[p['id']]; c=p['c']; s=p['side'] if p['side']!='M' else ('L' if c[0]>0 else 'R'); sg=1 if s=='L' else -1
    if r in UL or r in LL:
        m=np.array((UL if r in UL else LL)[r],float)*[sg,1,1]; k={'skin':2.6,'fascia':1.9,'muscle-s':1.6,'muscle-d':1.25,'bone':1.0,'joint':1.1}.get(l,1.1)
        if r in('hand','foot'):
            d=c-RC[r]*[sg,1,1]; return m+d*np.array([1.0,.95,1.3])*(1.5 if l=='skin' else 1.0)*k*.9
        ax=near(AX[('U' if r in UL else 'L')+s],c); d=c-ax; n=np.linalg.norm(d); u=d/max(n,1e-6)
        return m+d*k*.9+u*{'skin':7,'fascia':4,'muscle-s':3.5,'muscle-d':1.5}.get(l,0)*min(1,n/1.5)
    m=np.array(TR[r],float); o=RC[r]
    if r in('skull','eye','ear','nose','mouth'):
        d=c-RC['skull']; k={'skin':3.1,'fascia':2.3,'muscle-s':2.0,'muscle-d':1.6,'bone':1.15,'joint':1.1}.get(l,1.35); return m+d*k*[1,.9,1]
    if r=='brain': return m+(c-o)*(.95 if l=='cns' else 1.15)
    if r=='neck': d=c-np.array([0,c[1],-1.5]); return m+d*{'skin':3.0,'muscle-s':2.2,'muscle-d':1.7}.get(l,1.5)+[0,(c[1]-o[1])*.8,0]
    if r=='back': d=c-np.array([0,c[1],-3.]); return m*(1.7 if l in('skin','fascia') else 1.3 if l.startswith('muscle') else .55 if l=='bone' or l=='joint' else .3)+d*[1.0,0,.5]+[0,(c[1]-115)*.16,0]
    if r in('chest','abwall'): d=c-np.array([0,c[1],0.]); return m+d*{'skin':1.9,'fascia':1.5,'muscle-s':1.3,'muscle-d':1.05,'bone':.8}.get(l,.8)+[0,(c[1]-o[1])*.35,0]
    if r=='lungs': return m+np.array([sg*11 if abs(c[0])>1 else 0,0,0])+(c-np.array([sg*7.,o[1],0]))*.8
    if r=='mediast': return m+(c-o)*1.0
    if r=='abdomen': return m+(c-np.array([0,o[1],1.]))*np.array([1.05,.8,1.0])
    if r=='pelvis': return m+(c-np.array([0,o[1],-1.]))*np.array([1.0,.8,1.0])
    raise KeyError(r)
for p in H: p['o']=off(p)
# ---- pack
ORDER=['bone','joint','cns','nerve','sense','artery','vein','heart','lymph','digestive','respiratory','urinary','repro','endocrine','muscle-d','muscle-s','fascia','skin']
THIN={'nerve','artery','vein','lymph','joint'}
os.makedirs(OUT,exist_ok=True); [os.remove(f'{OUT}/{f}') for f in os.listdir(OUT)]
VW=json.load(open('work/views.json')) if os.path.exists('work/views.json') else ['00000000']*len(H)
man=dict(step=pack.STEP,layers=[],parts=[]); tot=[0,0]
for li,l in enumerate(ORDER):
    ix=[k for k,p in enumerate(H) if lay[p['id']]==l]; ix.sort(key=lambda k:(H[k]['id'],H[k]['side']))
    ih,mh=pack.pack_layer([H[k] for k in ix],f'{OUT}/{l}.bin'); il,ml=pack.pack_layer([L[k] for k in ix],f'{OUT}/{l}.lo.bin')
    man['layers'].append(dict(id=l,hi=dict(origin=[round(x,4) for x in ih['origin']],verts=ih['verts'],indices=ih['indices'],bytes=ih['bytes']),lo=dict(origin=[round(x,4) for x in il['origin']],verts=il['verts'],indices=il['indices'],bytes=il['bytes'])))
    tot[0]+=ih['bytes']; tot[1]+=il['bytes']
    for k,a,b in zip(ix,mh,ml):
        p=H[k]; q=p['v']-p['v'].mean(0); ax=np.linalg.svd(q[::max(1,len(q)//2000)],full_matrices=False)[2][0]
        man['parts'].append([S[p['id']]['slug'],p['side'],li,a,b,[round(float(x),2) for x in p['v'].min(0)],[round(float(x),2) for x in p['v'].max(0)],[round(float(x),1) for x in p['o']],[round(float(x),3) for x in ax],p['peel'],VW[k]])
json.dump(man,open(f'{OUT}/manifest.json','w'),ensure_ascii=False,separators=(',',':'))
json.dump(lay,open('work/layer.json','w'))
print('parts',len(man['parts']),'hi MB %.2f lo MB %.2f'%(tot[0]/1e6,tot[1]/1e6),'manifest',os.path.getsize(f'{OUT}/manifest.json'))
for l in man['layers']: print(l['id'],l['hi']['indices']//3,'%.2f'%(l['hi']['bytes']/1e6),'|',l['lo']['indices']//3,'%.2f'%(l['lo']['bytes']/1e6))
