"""Labels every mesh of the brain on one grid. Inside is decided by the parity of three rays, so that a few open edges leave no streaks."""
import sys; sys.path.insert(0,'brain'); from lib import *
h=.04; lo,n=grid(h,(-7.24,153.64,-10.24),(7.24,170.44,8.56))
def inside(T):
    """Majority of the parities of rays along x, y and z."""
    a=np.maximum(0,np.floor((T.reshape(-1,3).min(0)-lo)/h).astype(int)-2); b=np.minimum(n,np.ceil((T.reshape(-1,3).max(0)-lo)/h).astype(int)+3); m=b-a; o=lo+a*h; S=np.zeros(m[::-1],np.uint8)
    for k in range(3):
        p=[(0,1,2),(1,2,0),(2,0,1)][k]; W=wind(T[:,:,p],o[list(p)],m[list(p)],h); q=(W&1).astype(np.uint8) # W[z',y',x'] with x'=p[0]
        inv=[0,0,0]
        for i,c in enumerate(p): inv[c]=2-i        # array axis of coordinate c
        S+=q.transpose(inv[2],inv[1],inv[0])
    return a,b,S>=2
def fill(names,side=None,out=None):
    U=np.zeros(n[::-1],bool) if out is None else out
    for nm,T in tris(names,side): a,b,I=inside(T); U[a[2]:b[2],a[1]:b[1],a[0]:b[0]]|=I
    return U
