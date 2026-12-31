"""Shared pieces for the schematic parts: tubes, shells and shortest paths on the surfaces of the heart."""
import sys; sys.path.insert(0,'heart'); from geo import *; from nets import *; from tri import *; from clip import *
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import dijkstra; from scipy.spatial import cKDTree
unit=lambda v:v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-12)
def resample(P,step):
    P=np.asarray(P,float); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; k=np.r_[True,np.diff(d)>1e-9]; P,d=P[k],d[k]; n=max(2,int(np.ceil(d[-1]/step))+1); s=np.linspace(0,d[-1],n); return np.stack([np.interp(s,d,P[:,a]) for a in range(3)],1)
def spline(P,step=.12):
    """Catmull-Rom through the points."""
    P=np.asarray(P,float); Q=np.vstack([2*P[0]-P[1],P,2*P[-1]-P[-2]]); out=[]
    for i in range(1,len(Q)-2):
        t=np.linspace(0,1,14,endpoint=False)[:,None]; a,b,c,d=Q[i-1:i+3]; out.append(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t**2+(3*b-a-3*c+d)*t**3))
    return resample(np.vstack(out+[P[-1:]]),step)
def soften(P,n=6):
    P=P.copy()
    for _ in range(n): P[1:-1]=.5*P[1:-1]+.25*(P[:-2]+P[2:])
    return P
def tube(P,r,k=8,flat=None,ends=True):
    """Closed tube along P; r is a radius or one per point; flat=(normal per point, ratio) squeezes it against a surface."""
    P=np.asarray(P,float); n=len(P); r=np.broadcast_to(np.asarray(r,float),(n,)).copy(); T=unit(np.gradient(P,axis=0)); u=np.cross(T[0],[0,0,1] if abs(T[0][2])<.9 else [1,0,0]); u=u/np.linalg.norm(u); U=[u]
    for i in range(1,n): u=U[-1]-T[i]*(U[-1]@T[i]); U.append(u/np.linalg.norm(u))
    U=np.array(U)
    if flat is not None: N=flat[0]-T*(flat[0]*T).sum(1,keepdims=True); U=unit(N)
    W=np.cross(T,U); q=flat[1] if flat is not None else 1.; a=np.arange(k)*2*np.pi/k
    V=(P[:,None]+r[:,None,None]*(np.cos(a)[None,:,None]*U[:,None]*q+np.sin(a)[None,:,None]*W[:,None])).reshape(-1,3); F=[]
    for i in range(n-1):
        for j in range(k): p,q2=i*k+j,i*k+(j+1)%k; F+=[(p,q2,q2+k),(p,q2+k,p+k)]
    b=.6 if ends else 0; V=np.vstack([V,P[0]-T[0]*r[0]*b,P[-1]+T[-1]*r[-1]*b]); m=len(V)
    for j in range(k): F+=[(m-2,(j+1)%k,j),(m-1,(n-1)*k+j,(n-1)*k+(j+1)%k)]
    F=np.array(F); return (V,F) if volume(V-P.mean(0),F)>0 else (V,F[:,[0,2,1]])
def shell(G,thick,N=None):
    """Closed plate around a grid of points G (nu,nv,3) with a thickness per point."""
    nu,nv=G.shape[:2]; du=np.gradient(G,axis=0); dv=np.gradient(G,axis=1); n=unit(np.cross(du,dv)); th=np.broadcast_to(np.asarray(thick,float),(nu,nv))[...,None]/2; V=np.vstack([(G+n*th).reshape(-1,3),(G-n*th).reshape(-1,3)]); o=nu*nv; F=[]
    I=lambda i,j:i*nv+j
    for i in range(nu-1):
        for j in range(nv-1): a,b,c,d=I(i,j),I(i+1,j),I(i+1,j+1),I(i,j+1); F+=[(a,b,c),(a,c,d),(o+a,o+c,o+b),(o+a,o+d,o+c)]
    ring=[I(i,0) for i in range(nu)]+[I(nu-1,j) for j in range(1,nv)]+[I(i,nv-1) for i in range(nu-2,-1,-1)]+[I(0,j) for j in range(nv-2,0,-1)]
    for a,b in zip(ring,ring[1:]+ring[:1]): F+=[(a,o+a,o+b),(a,o+b,b)]
    F=np.array(F); return (V,F) if volume(V-V.mean(0),F)>0 else (V,F[:,[0,2,1]])
def join(L):
    V,F,o=[],[],0
    for v,f in L: V.append(v); F.append(f+o); o+=len(v)
    return np.vstack(V),np.vstack(F)
class Skin:
    """Surface of a voxel region with shortest paths over it."""
    def __init__(s,mask,sig=2.,step=2,seed=0,jitter=0.):
        g=nd.gaussian_filter(mask.astype(np.float32),sig)[::step,::step,::step]; s.V,s.T=nets(g-.5,lo,h*step,smooth=4); s.E=None
        a,b,c=s.V[s.T[:,0]],s.V[s.T[:,1]],s.V[s.T[:,2]]; f=np.cross(b-a,c-a); N=np.zeros_like(s.V); [np.add.at(N,s.T[:,k],f) for k in range(3)]; s.N=unit(N); s.K=cKDTree(s.V); E=s.K.query_pairs(h*step*2.9,output_type='ndarray'); E=E[(s.N[E[:,0]]*s.N[E[:,1]]).sum(1)>.35]; s.E=E; s.len=np.linalg.norm(s.V[E[:,0]]-s.V[E[:,1]],axis=1); s.weigh(np.ones(len(s.V)))
    def weigh(s,cost): w=s.len*(cost[s.E[:,0]]+cost[s.E[:,1]])/2; s.G=coo_matrix((w,(s.E[:,0],s.E[:,1])),shape=(len(s.V),)*2).tocsr()
    def near(s,p): return int(s.K.query(p)[1])
    def path(s,a,b,step=.12,smooth=8):
        a=a if isinstance(a,int) else s.near(a); b=b if isinstance(b,int) else s.near(b); _,pre=dijkstra(s.G,directed=False,indices=a,return_predecessors=True); q=[b]
        while q[-1]!=a: q.append(pre[q[-1]])
        return s.lay(s.V[q[::-1]],step,smooth)
    def lay(s,P,step=.12,smooth=8):
        P=resample(soften(resample(P,.1),smooth),step); return P
    def normal(s,P): return s.N[s.K.query(P)[1]]
    def rest(s,P,lift=0.):
        """Puts points on the surface, moved along its normal."""
        d,i=s.K.query(P,4); w=1/(d+1e-3); w/=w.sum(1,keepdims=True); n=unit((s.N[i]*w[...,None]).sum(1)); q=(s.V[i]*w[...,None]).sum(1); return P+n*(((q-P)*n).sum(1,keepdims=True)+lift)
