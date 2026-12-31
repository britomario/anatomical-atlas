"""How sheet-like the surface of a leaflet is around each triangle."""
import sys,pickle,numpy as np; sys.path.insert(0,'heart'); from tri import *; from render import *; from nets import open_edges,volume
NM={'inf':'Inferior leaflet of right atrioventricular valve','sep':'Septal leaflet of right atrioventricular valve','post':'Posterior leaflet of left atrioventricular valve'}
def flat(nm,r=.24):
    """Per triangle, how sheet-like (1) or string-like (0) the surface around it is."""
    a=raw(nm)[0]; V,T=a[2].astype(float),np.array(a[3]); X=V[T]; s=Surface(X,.035); P=s.K.data
    q=[]
    for w in ((1/3,1/3,1/3),(.7,.15,.15),(.15,.7,.15),(.15,.15,.7)):
        c=np.einsum('k,nkd->nd',np.array(w),X); f=np.zeros(len(T))
        for i,n in enumerate(s.K.query_ball_point(c,r,workers=-1)):
            y=P[n]-P[n].mean(0); e=np.linalg.eigvalsh(y.T@y); f[i]=e[1]/max(e[2],1e-12)
        q.append(f)
    return V,T,np.mean(q,0)
if __name__=='__main__':
    P=[]; out={}
    for k,nm in NM.items():
        V,T,f=flat(nm); out[k]=(V,T,f); print(k,len(T),open_edges(T),'vol',round(volume(V,T),3),np.percentile(f,[5,25,50,75,95]).round(2),flush=True)
        for (a,b),c in zip(((0,.1),(.1,.2),(.2,.3),(.3,.45),(.45,2)),((40,60,200),(60,160,230),(80,200,120),(240,190,60),(220,70,50))): P.append((V,T[(f>=a)&(f<b)],c))
    pickle.dump(out,open('heart/flat.pkl','wb')); g=[[p for p in P[i:i+5] if len(p[1])] for i in (0,5,10)]
    sheet([render(g[0],.2,0,700,half=2.6),render(g[1],1.2,0,700,half=2.4),render(g[2],.4,.2,700,half=3.2),render(g[0],2.4,.5,700,half=2.6),render(g[1],-1.4,.4,700,half=2.4),render(g[2],3.3,.2,700,half=3.2)],3,'heart/leaf.png')
