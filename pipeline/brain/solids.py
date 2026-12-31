"""One closed surface for every piece, from a partition smoothed as a whole: neighbours share their boundary and never overlap."""
import sys,pickle,time; sys.path.insert(0,'brain'); sys.path.insert(0,'heart'); src=open('brain/tissue4.py').read(); exec(src.split('P=np.load(')[0]); exec('NM='+src.split('NM=')[1].split('\n')[0]); from nets import nets,relax,volume,open_edges
P=np.load('brain/tissue4.npz')['P']; F=np.concatenate([P,P[:,:,:-1][:,:,::-1]],2); N=F.shape; print(N,'x max',lo[0]+h*(N[2]-1)); t0=time.time(); S=1.0
MID={CC,HY,AC,V3,AQ,V4,PIN,VERMIS,STEM,OPT,SEPT,HC,CBW}       # crossing the median plane
top=np.zeros(N,np.float32); sec=np.zeros(N,np.float32); who=np.zeros(N,np.uint8); G={}
def whole(V,T,least):
    """Drops the closed crumbs smaller than a share of the piece."""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    n,c=connected_components(coo_matrix((np.ones(3*len(T)),(T.T.ravel(),T[:,[1,2,0]].T.ravel())),shape=(len(V),)*2),directed=False); a,b,d=V[T[:,0]],V[T[:,1]],V[T[:,2]]; v=np.abs(np.bincount(c[T[:,0]],(a*np.cross(b,d)).sum(1)/6,minlength=n)); keep=v>=least*v.max(); f=T[keep[c[T[:,0]]]]; u,i=np.unique(f,return_inverse=True); return V[u],i.reshape(-1,3)
def box(m,pad=6): a=[np.where(m.any(tuple(j for j in range(3) if j!=i)))[0] for i in range(3)]; return tuple(slice(max(0,x[0]-pad),x[-1]+pad+1) for x in a)
boost={AQ:1.25,SEPT:1.25,AC:1.15,CLA:1.06,DN:1.08,CP:1.05}   # keeps the thinnest pieces from being eaten by the smoothing
for k in [0,*NM]:
    m=F==k; b=box(m) if k else (slice(None),)*3; g=nd.gaussian_filter(m[b].astype(np.float32),S,mode='nearest')*boost.get(k,1.); a,c,w=top[b],sec[b],who[b]; up=g>a; c[:]=np.where(up,a,np.maximum(c,g)); w[:]=np.where(up,k,w); a[:]=np.where(up,g,a)
    if k: G[k]=(b,g)
print('campos s',round(time.time()-t0)); out={}
for k,nm in NM.items():
    b,g=G[k]; other=np.where(who[b]==k,sec[b],top[b]); E=g-other; o=np.array([lo[0]+h*b[2].start,lo[1]+h*b[1].start,lo[2]+h*b[0].start])
    if k not in MID: x=o[0]+h*np.arange(E.shape[2]); E=np.minimum(E,((-.007-x)/h).astype(np.float32)[None,None,:])
    E=np.pad(E,1,constant_values=-1.); V,T=nets(E.astype(np.float64),o-h,h,smooth=0); flat=np.abs(V[:,0]+.007)<.012 if k not in MID else np.zeros(len(V),bool); x0=V[:,0].copy()
    for _ in range(7): V=relax(V,T,.5); V=relax(V,T,-.52); V[flat,0]=-.007
    V,T=whole(V,T,.004 if k in(CORTEX,WHITE,CBC,CP,STEM) else .06); out[nm]=(V.astype(np.float32),T.astype(np.int32)); e=open_edges(T); print(f'{nm:7s} {len(T):8d} vol {volume(V,T):7.2f} grade {(F[b]==k).sum()*h**3/(1 if k in MID else 2):7.2f} abertas {e}')
pickle.dump(out,open('brain/solids.pkl','wb')); print('s',round(time.time()-t0))
