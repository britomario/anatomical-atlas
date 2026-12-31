"""Closed solids of the four chambers and the two septa, with their surfaces laid back on the source model."""
import sys,pickle,numpy as np,scipy.ndimage as nd; sys.path.insert(0,'heart'); from nets import *; from render import *; from tri import *
z=np.load('heart/labels.npz'); S=z['S'].astype(np.float32); L=np.load('heart/walls.npz')['L']; M=np.load('heart/member.npz')['M']; f=np.load('heart/field.npz'); lo=f['lo']; h=float(f['h'])
L=np.where(L>=5,L,M)
NAMES={1:'right-atrium',2:'right-ventricle',3:'left-atrium',4:'left-ventricle',5:'interventricular-septum',6:'interatrial-septum'}
# what faces a cavity belongs to its chamber or to a septum
ws=z['ws']
for c,k in ((2,1),(3,2),(4,3),(5,4)):
    near=nd.distance_transform_edt(ws!=c)*h<.15; L=np.where((L>0)&(L<5)&near,k,L)
g=[lo[a]+h*np.arange(S.shape[2-a]) for a in range(3)]; out3=(ws==1)&((g[0][None,None,:]-2.65)**2+(g[1][None,:,None]-131.9)**2+(g[2][:,None,None]-4.75)**2<1.3**2)
near=nd.distance_transform_edt(~out3)*h<.18; L=np.where((L==4)&near,2,L)
Y=(lo[1]+h*np.arange(S.shape[1]))[None,:,None].astype(np.float32)
def tidy(L):
    C=np.zeros_like(L)
    for k in NAMES:
        q,m=nd.label(L==k); c=np.bincount(q.ravel()); c[0]=0; keep=np.where(c*h**3>.25)[0]; C[np.isin(q,keep)]=k
    return C[tuple(nd.distance_transform_edt(C==0,return_distances=False,return_indices=True))]
ex=tidy(L); wl=nd.label(S>.5)[0]; big=np.argmax(np.bincount(wl.ravel())[1:])+1; S=np.where((wl==big)|(S<=.5),S,.4); wall=wl==big
# majority smoothing of the partition, then once more without crumbs
G=np.stack([nd.gaussian_filter(((ex==k)&wall).astype(np.float32),3.) for k in NAMES]); ex=tidy(np.where(wall,np.argmax(G,0)+1,0))
G=np.stack([nd.gaussian_filter((ex==k).astype(np.float32),3.) for k in NAMES]); o=np.sort(G,0)
SF=Surface(np.vstack([a[2][a[3]] for nm in ('Right atrium','Right ventricle','Left atrium','Left ventricle') for a in raw(nm,'CardioVascular41')]))
out={}
for i,(k,nm) in enumerate(NAMES.items()):
    other=np.where(G[i]==o[-1],o[-2],o[-1]); E=(G[i]-other)*.8; F=np.minimum(S-.5,E); F=np.minimum(F,np.minimum(134.2-Y,Y-124.9)) if k==1 else F
    q,m=nd.label(F>0); c=np.bincount(q.ravel()); c[0]=0; F=np.where((q==np.argmax(c))|(F<=0),F,-.05)
    V,T=nets(F,lo,h,smooth=0); g=(V-lo)/h; e=nd.map_coordinates(E,g[:,::-1].T,order=1)
    P,d=SF.project(V); w=np.clip((.09-d)/.04,0,1)*np.clip((e-.02)/.10,0,1); w*=np.clip(np.minimum(134.2-V[:,1],V[:,1]-124.9)/.12-.1,0,1) if k==1 else 1   # keep the cut faces, snap the rest to the model
    for _ in range(6): w=relax(w[:,None],T,.7)[:,0]
    for _ in range(4): V=relax(V,T,.5); V=relax(V,T,-.53)
    P,d=SF.project(V); V=V+(P-V)*w[:,None]
    for _ in range(6): V=relax(V,T,.5); V=relax(V,T,-.52)
    out[nm]=(V.astype(np.float32),T.astype(np.int32)); print(nm,len(T),'vol %.1f'%volume(V,T),'abertas/multiplas',open_edges(T),'presas %.2f'%(w>.5).mean())
pickle.dump(out,open('heart/solids.pkl','wb')); np.savez_compressed('heart/parts.npz',P=np.where(wall,ex,0).astype(np.uint8))
COL={'right-atrium':(120,160,240),'right-ventricle':(70,100,210),'left-atrium':(250,170,130),'left-ventricle':(230,90,90),'interventricular-septum':(160,70,180),'interatrial-septum':(60,170,120)}
P=[(v,t,COL[n]) for n,(v,t) in out.items()]
ims=[render(P,y,p,640,center=(2.4,129.2,2.6),half=6.4) for y,p in ((0,0),(np.pi/2,0),(np.pi,0),(-np.pi/2,0),(0.5,.5))]
cut=[]
for v,t,c in P: k=(v[t][:,:,2]<2.8).all(1); cut.append((v,t[k],c))
ims.append(render(cut,0,0,640,center=(2.4,129.2,2.6),half=6.4)); sheet(ims,3,'heart/solids.png')
