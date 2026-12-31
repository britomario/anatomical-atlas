"""Closest points on a triangle soup and access to the source meshes."""
import numpy as np, pickle
from scipy.spatial import cKDTree
def closest(p,T):
    """Closest point of triangle T[i] to p[i]."""
    a,b,c=T[:,0],T[:,1],T[:,2]; ab,ac,ap=b-a,c-a,p-a; d=lambda u,v:(u*v).sum(1)
    d1,d2=d(ab,ap),d(ac,ap); bp=p-b; d3,d4=d(ab,bp),d(ac,bp); cp=p-c; d5,d6=d(ab,cp),d(ac,cp)
    vc=d1*d4-d3*d2; vb=d5*d2-d1*d6; va=d3*d6-d5*d4; den=va+vb+vc; den=np.where(np.abs(den)<1e-14,1e-14,den); v,w=vb/den,vc/den
    q=a+ab*v[:,None]+ac*w[:,None]; e=lambda n,m:n/np.where(np.abs(m)<1e-14,1e-14,m)
    m=(va<=0)&((d4-d3)>=0)&((d5-d6)>=0); t=e(d4-d3,(d4-d3)+(d5-d6)); q=np.where(m[:,None],b+(c-b)*t[:,None],q)
    m=(vb<=0)&(d2>=0)&(d6<=0); q=np.where(m[:,None],a+ac*e(d2,d2-d6)[:,None],q)
    m=(vc<=0)&(d1>=0)&(d3<=0); q=np.where(m[:,None],a+ab*e(d1,d1-d3)[:,None],q)
    q=np.where(((d6>=0)&(d5<=d6))[:,None],c,q); q=np.where(((d3>=0)&(d4<=d3))[:,None],b,q); q=np.where(((d1<=0)&(d2<=0))[:,None],a,q); return q
class Surface:
    def __init__(s,T,step=.05,seed=0):
        A=np.linalg.norm(np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]),axis=1)/2; n=np.maximum(1,np.ceil(A/step**2)).astype(int); r=np.random.default_rng(seed); i=np.repeat(np.arange(len(T)),n); u=r.random((len(i),2)); k=u.sum(1)>1; u[k]=1-u[k]
        s.T=T; s.i=i; s.K=cKDTree(T[i,0]+u[:,:1]*(T[i,1]-T[i,0])+u[:,1:]*(T[i,2]-T[i,0]))
    def project(s,p,k=10):
        _,j=s.K.query(p,k,workers=-1); best=np.full(len(p),1e9); out=p.copy()
        for c in range(k):
            q=closest(p,s.T[s.i[j[:,c]]]); d=np.linalg.norm(q-p,axis=1); m=d<best; best[m]=d[m]; out[m]=q[m]
        return out,best
def raw(nm,file=None):
    R=pickle.load(open('work/raw.pkl','rb')); return [a for v in R.values() for a in v if a[1]==nm and (file is None or a[0]==file)]
