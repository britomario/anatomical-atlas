"""Separates the tubes that a source mesh of a vessel is made of."""
import sys; sys.path.insert(0,'heart'); from build import *; from render import *
from scipy.sparse.csgraph import connected_components
def pieces(nm):
    V,T=raw(nm)[0][2:4]; u,inv=np.unique(np.round(np.array(V,float),4),axis=0,return_inverse=True); T=inv.reshape(-1)[np.array(T)]; n,c=connected_components(coo_matrix((np.ones(3*len(T)),(T[:,[0,1,2]].T.ravel(),T[:,[1,2,0]].T.ravel())),shape=(len(u),)*2),directed=False); return u,T,c[T[:,0]],n
if __name__=='__main__':
    np.set_printoptions(precision=1,suppress=True); V,T,c,n=pieces('Right coronary artery'); r=np.random.default_rng(3); P=[]
    for i in range(n):
        t=T[c==i]; v=V[np.unique(t)]; L=np.linalg.norm(v.max(0)-v.min(0)); a=v[np.argmin(v[:,0])]; print(i,len(t),'min',v.min(0),'max',v.max(0),'diag %.1f'%L,open_edges(t)); P.append((V,t,tuple((np.array(__import__('colorsys').hsv_to_rgb(i/n,.75,.85))*255).astype(int))))
    k=dict(center=(2,129,3),half=5.6); sheet([render(P,0,0,800,**k),render(P,0,-1.35,800,**k)],2,'heart/rca.png')
