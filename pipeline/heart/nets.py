"""Closed isosurfaces of a voxel field (surface nets) and small mesh helpers."""
import numpy as np
def nets(F,lo,h,steps=3,smooth=2):
    """Closed isosurface F=0 (inside positive) by surface nets on a z,y,x grid; returns xyz vertices and outward triangles."""
    n=F.shape; I=F>0
    c=np.zeros(tuple(k-1 for k in n),np.uint8)
    for dz in (0,1):
        for dy in (0,1):
            for dx in (0,1): c+=I[dz:n[0]-1+dz,dy:n[1]-1+dy,dx:n[2]-1+dx]
    act=(c>0)&(c<8); idx=-np.ones(c.shape,np.int64); cells=np.argwhere(act); idx[act]=np.arange(len(cells))
    acc=np.zeros((len(cells),3)); cnt=np.zeros(len(cells)); z,y,x=cells.T
    corners=[(0,0,0),(0,0,1),(0,1,0),(0,1,1),(1,0,0),(1,0,1),(1,1,0),(1,1,1)]
    val=np.stack([F[z+a,y+b,x+d] for a,b,d in corners],1)
    for i,p in enumerate(corners):
        for j,q in enumerate(corners):
            if j<=i or sum(abs(u-v) for u,v in zip(p,q))!=1: continue
            a,b=val[:,i],val[:,j]; m=(a>0)!=(b>0); t=np.where(m,a/np.where(m,a-b,1),0)
            for k in range(3): acc[:,k]+=np.where(m,p[k]+t*(q[k]-p[k]),0)
            cnt+=m
    V=cells+acc/cnt[:,None]
    T=[]
    for ax in range(3):
        s0=[slice(1,-1)]*3; s0[ax]=slice(0,-1); s1=list(s0); s1[ax]=slice(1,None)
        a=I[tuple(s0)]; b=I[tuple(s1)]; e=np.argwhere(a!=b); off=np.array([1,1,1]); off[ax]=0; p=e+off
        u,v=[k for k in range(3) if k!=ax]; du=np.eye(3,dtype=int)[u]; dv=np.eye(3,dtype=int)[v]
        g=lambda q:idx[q[:,0],q[:,1],q[:,2]]
        q0,q1,q2,q3=g(p-du-dv),g(p-dv),g(p),g(p-du); f=a[tuple(e.T)]
        # orientation: normal along +axis when the solid lies on the lower side
        even=(ax!=1); fl=f==even
        A=np.where(fl[:,None],np.stack([q0,q1,q2],1),np.stack([q0,q2,q1],1)); B=np.where(fl[:,None],np.stack([q0,q2,q3],1),np.stack([q0,q3,q2],1)); T+=[A,B]
    T=np.vstack(T); V=V[:,::-1]*h+np.array(lo)
    # axis order was z,y,x: reversing it flips the handedness
    T=T[:,[0,2,1]]
    if volume(V,T)<0: T=T[:,[0,2,1]]
    for _ in range(smooth): V=relax(V,T,.5); V=relax(V,T,-.53)
    return V,T
def volume(V,T): a,b,c=V[T[:,0]],V[T[:,1]],V[T[:,2]]; return float((a*np.cross(b,c)).sum()/6)
def relax(V,T,w):
    E=np.vstack([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]); E=np.unique(np.sort(E,1),axis=0); s=np.zeros_like(V); d=np.zeros(len(V))
    for a,b in ((0,1),(1,0)): np.add.at(s,E[:,a],V[E[:,b]]); np.add.at(d,E[:,a],1)
    return V+w*(s/np.maximum(d,1)[:,None]-V)
def open_edges(T):
    E=np.sort(np.vstack([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]),1); u,c=np.unique(E,axis=0,return_counts=True); return int((c==1).sum()),int((c>2).sum())
