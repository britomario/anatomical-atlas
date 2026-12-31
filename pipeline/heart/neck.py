"""Finds the two atrioventricular orifices as the narrowest sections between the cavities; the result is kept in neck.json."""
import numpy as np, scipy.ndimage as nd, scipy.optimize as so, json
z=np.load('heart/labels.npz'); S=z['S'].astype(np.float32); f=np.load('heart/field.npz'); lo=f['lo']; h=float(f['h'])
g=np.arange(-3,3.001,.08); GX,GY=np.meshgrid(g,g)
def basis(n): n=n/np.linalg.norm(n); a=np.cross(n,[0,1,0]); a/=np.linalg.norm(a); return n,a,np.cross(n,a)
def section(c,n):
    n,a,b=basis(n); P=c+GX[...,None]*a+GY[...,None]*b; q=((P-lo)/h)[...,::-1]; w=nd.map_coordinates(S,q.transpose(2,0,1),order=1,cval=0)
    L,k=nd.label(w<.5); m=len(g)//2; i=L[m,m]
    if i==0: return 1e3,None,None
    C=L==i; edge=C[0].any()|C[-1].any()|C[:,0].any()|C[:,-1].any(); A=C.sum()*.0064; cen=(P[C]).mean(0); return A+(500 if edge else 0),cen,C
def neck(c0,n0,R=1.2,seed=0):
    r=np.random.default_rng(seed); best=(1e9,); c0=np.array(c0,float); n0=np.array(n0,float)/np.linalg.norm(n0)
    c,n=c0,n0; s=1.0
    for it in range(900):
        cc=c+r.normal(0,.35*s,3); nn=n+r.normal(0,.35*s,3); nn/=np.linalg.norm(nn)
        if np.linalg.norm(cc-c0)>R or nn@n0<.75: continue
        A,cen,_=section(cc,nn)
        if A<best[0]: best=(A,cen,nn); c,n=cen,nn
        s=max(.08,s*.996)
    return best
out={}
for k,c,n in (('tric',(.6,128.2,2.8),(.8,-.45,.35)),('mit',(3.6,129.3,.2),(.45,-.45,.75))):
    B=min((neck(c,n,seed=s) for s in range(3)),key=lambda b:b[0]); out[k]=[float(B[0]),*map(list,(B[1].round(3).tolist(),B[2].round(3).tolist()))]; print(k,out[k],'raio eq %.2f'%np.sqrt(B[0]/np.pi))
json.dump(out,open('heart/neck.json','w'))
import pickle
E=json.load(open('work/structures.json')); H=pickle.load(open('work/hi.pkl','rb')); ID={e['slug']:i for i,e in E.items()}; B={p['id']:p for p in H}
for s in ('inferior-leaflet-of-right-atrioventricular-valve','septal-leaflet-of-right-atrioventricular-valve','posterior-leaflet-of-left-atrioventricular-valve'):
    v=B[ID[s]]['v']; k='tric' if 'right' in s else 'mit'; d=(v-np.array(out[k][1]))@np.array(out[k][2]); print(s,'d do plano',np.percentile(d,[0,5,25,50,95,100]).round(2),'min',v.min(0).round(1),'max',v.max(0).round(1))
