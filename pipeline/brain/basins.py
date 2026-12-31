"""Divides the empty space of the right half into basins that meet at the narrowest passages."""
import sys,subprocess; sys.path.insert(0,'brain'); from view import *; import scipy.ndimage as nd
z=np.load('brain/fill.npz'); A=z['A']; mid=181; R=A[:,:,:mid+1]; V=R==0; n3=R.shape
pad=np.pad(V,((0,0),(0,0),(0,6)),mode='reflect'); D=(nd.distance_transform_edt(pad)*h)[:,:,:mid+1].astype(np.float32)
S=[('fora',[(-6.9,155,3),(-6.9,169,0),(-1,170,-9.5),(-3,154,-9)]),('branca',[(-1.9,163.1,3.3),(-2.98,162.6,2.5),(-1.0,163.6,.4),(-2.2,161.9,1.4),(-2.4,163.2,3.0),(-1.2,162.4,1.9),(-1.6,164.2,2.9),(-1.75,162.0,3.0),(-2.55,161.75,.2),(-1.2,164.05,-1.0),(-1.5,161.95,-.0),(-1.3,162.5,3.7),(-1.9,162.2,3.4),(-.6,163.2,1.2),(-.85,162.35,1.35)]),('sylvius',[(-4.5,162.5,1.4),(-4.3,163,-.4),(-4.6,163.6,-2.),(-3.9,162.6,2.6),(-4.2,163.2,3.3),(-3.6,161.6,2.3)]),('medial',[(-.3,163.5,4.6),(-.3,165.1,4.2),(-.4,162.6,4.9)]),('subcaloso',[(-.12,162.35,2.6),(-.3,162.3,3.2)]),('sobre o caloso',[(-.1,165.4,0),(-.1,165.4,-2),(-.1,165.35,2),(-.1,164.3,-4.2)]),('cisterna',[(-1.4,161,-2.6),(-.2,161.9,-3.2),(-1.9,161.0,-1.3),(-1.6,160.4,-2.4),(-.05,161.0,.6),(-1.5,161.2,1.6),(-.3,161,2.6),(-1.2,159.8,1.2)]),('velo',[(-.1,163.45,-.6),(-.1,163.0,-2.2)]),('cerebelo',[(-1.7,158.6,-4.2),(-.1,158.6,-4.2),(-2.6,158.4,-3.2)])]
P=np.stack(np.meshgrid(np.arange(n3[0]),np.arange(n3[1]),np.arange(n3[2]),indexing='ij'),-1)
mk=np.zeros(n3,np.uint8); mk[0]=mk[-1]=1; mk[:,0]=mk[:,-1]=1; mk[:,:,0]=1; mk[~V]=0
for i,(k,L) in enumerate(S,1):
    for p in L:
        c=(ix(p[2],2),ix(p[1],1),ix(p[0],0)); s=tuple(slice(max(0,q-3),q+4) for q in c); m=V[s]; print('' if m.any() else f'semente presa: {k} {p}',end=''); mk[s]=np.where(m&(mk[s]==0),i,mk[s])
H=np.where(V,-D,1e9).astype('<f4'); H.tofile('brain/h.bin'); mk.tofile('brain/m.bin')
subprocess.run(['heart/flood',str(n3[2]),str(n3[1]),str(n3[0]),'brain/h.bin','brain/m.bin','brain/o.bin'],check=True)
W=np.fromfile('brain/o.bin',np.uint8).reshape(n3).copy(); W[~V]=0; [print(k,round(float((W==i).sum()*h**3),2),end='; ') for i,(k,_) in enumerate(S,1)]; np.savez_compressed('brain/basins.npz',W=W)
B=np.where(W>1,W+32,np.where(W==1,0,R)); B=np.where(V&(W>1),W+32,R); full=np.concatenate([B,np.zeros((*n3[:2],n[0]-n3[2]),np.uint8)],2)
sheet([cor(full,v,s=4) for v in (4.6,3.8,3.2,2.6,2,1.4,.8,.2,-.4,-1,-1.8,-2.6)],4,'brain/b1.png',.62); sheet([sag(full,v,(8.4,-7),(156,168.5),4) for v in (0,-.2,-.5,-1)],2,'brain/b2.png',.7)
