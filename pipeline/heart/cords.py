"""Separates the chordae tendineae from the leaflets with the plane that crosses only strings."""
import sys,pickle,numpy as np; sys.path.insert(0,'heart'); from clip import *; from render import *; from nets import open_edges,volume
F=pickle.load(open('heart/flat.pkl','rb')); r=np.random.default_rng(1); out={}
def reach(V,T,n,Amax):
    """Closest offset to the leaflet at which every section is still a string."""
    x=V@n; lo,hi=x.min(),x.max(); best=None
    for c in np.arange(hi-.25,lo,-.05):
        L,pt=loops(V,T,np.where(np.abs(x-c)<1e-9,1e-9,x-c)); A=[area(np.array([pt[k] for k in l])) for l in L]
        if max(A,default=9)>Amax: break
        best=(c,len(L),sum(A))
    return best
for k,(V,T,f) in F.items():
    c0=V[np.unique(T[f>.7])].mean(0); far=V[np.argsort(np.linalg.norm(V-c0,axis=1))[-30:]].mean(0); n0=(far-c0)/np.linalg.norm(far-c0); best=(1e9,)
    for i in range(140):
        n=n0 if i==0 else (best[1] if len(best)>1 and i>40 else n0)+r.normal(0,.35 if i<=40 else .12,3); n=n/np.linalg.norm(n)
        if n@n0<.6: continue
        b=reach(V,T,n,.1 if k=='post' else .05)
        if not b: continue
        d=V@n-b[0]; t=(d[T]>0).all(1); v=abs(volume(V-V.mean(0),T[~t]));  # leaflet side volume (open, close enough to rank)
        s=np.linalg.norm(np.cross(V[T[~t][:,1]]-V[T[~t][:,0]],V[T[~t][:,2]]-V[T[~t][:,0]]),axis=1).sum()/2
        if s<best[0]: best=(s,n,b)
    s,n,b=best; (Vc,Tc),(Vl,Tl)=clip(V,T,V@n-b[0]); out[k]=dict(leaf=(Vl,Tl),cords=(Vc,Tc),n=n,c=b[0]); print(k,'secoes',b[1],'area %.3f'%b[2],'folheto',len(Tl),open_edges(Tl),'vol %.3f'%volume(Vl,Tl),'cordas',len(Tc),open_edges(Tc),'vol %.3f'%volume(Vc,Tc),flush=True)
pickle.dump(out,open('heart/cords.pkl','wb'))
P=[]
for k in out: P.append([(*out[k]['leaf'],(220,120,90)),(*out[k]['cords'],(90,140,220))])
sheet([render(P[0],.2,0,700,half=2.6),render(P[1],1.2,0,700,half=2.4),render(P[2],.4,.2,700,half=3.2),render(P[0],2.4,.5,700,half=2.6),render(P[1],-1.4,.4,700,half=2.4),render(P[2],3.3,.2,700,half=3.2)],3,'heart/leaf.png')
