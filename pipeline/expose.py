"""How much of every muscle is visible from outside when skin and fascia are removed."""
import pickle,json,numpy as np,collections
H=pickle.load(open('work/hi.pkl','rb')); S=json.load(open('work/structures.json'))
rng=np.random.default_rng(1); PX=.22; pts=[];
for p in H:
    if p['layer'] not in('muscle','bone','joint'): continue
    a,b,c=(p['v'][p['t'][:,k]] for k in range(3)); ar=np.linalg.norm(np.cross(b-a,c-a),axis=1)/2; n=np.maximum(1,np.ceil(ar/(PX*PX*.35)).astype(int)); r=np.repeat(np.arange(len(ar)),n)
    u,w=rng.random((2,len(r))); f=u+w>1; u[f],w[f]=1-u[f],1-w[f]; pts.append(a[r]+(b-a)[r]*u[:,None]+(c-a)[r]*w[:,None])
A=np.vstack(pts).astype(np.float32); print('samples',len(A))
D=[]
for el in (-.35,0,.35):
    for k in range(16): t=2*np.pi*(k+.5*(el!=0))/16; D.append([np.cos(el)*np.sin(t),np.sin(el),np.cos(el)*np.cos(t)])
vis=collections.Counter(); tot=collections.Counter()
mus=[p for p in H if p['layer']=='muscle']; V=np.vstack([p['v'] for p in mus]); Nn=np.vstack([p['n'] for p in mus]); own=np.repeat(np.arange(len(mus)),[len(p['v']) for p in mus])
area=np.concatenate([np.bincount(p['t'].reshape(-1),np.repeat(np.linalg.norm(np.cross(p['v'][p['t'][:,1]]-p['v'][p['t'][:,0]],p['v'][p['t'][:,2]]-p['v'][p['t'][:,0]]),axis=1)/6,3),len(p['v'])) for p in mus])
VS=np.zeros(len(V),bool); best=np.zeros(len(V))
for d in np.array(D,np.float32):
    e1=np.cross([0,1,0],d); e1/=np.linalg.norm(e1); e2=np.cross(d,e1)
    x=np.floor((A@e1+110)/PX).astype(int); y=np.floor((A@e2+90)/PX).astype(int); W=1600; ix=y*W+x; z=np.full(W*W,-1e9,np.float32); np.maximum.at(z,ix,A@d)
    q=np.floor((V@e2+90)/PX).astype(int)*W+np.floor((V@e1+110)/PX).astype(int); f=(Nn@d)>.25; ok=f&((V@d)>=z[q]-.3); VS|=ok
ex=np.bincount(own,VS*area,len(mus))/np.bincount(own,area,len(mus))
R=collections.defaultdict(list)
for p,x in zip(mus,ex): R[p['id']].append(float(x))
R={k:float(np.mean(v)) for k,v in R.items()}; json.dump(R,open('work/expose.json','w'))
for k,x in sorted(R.items(),key=lambda a:a[1]): print('%.2f %s'%(x,S[k]['en']),end='; ')
