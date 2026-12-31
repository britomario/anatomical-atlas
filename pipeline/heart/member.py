"""Chamber to which the source model gives each point of the wall."""
import pickle,numpy as np,scipy.ndimage as nd; from scipy.spatial import cKDTree; from PIL import Image
R=pickle.load(open('work/raw.pkl','rb')); get=lambda nm:[a for v in R.values() for a in v if a[1]==nm and a[0]=='CardioVascular41'][0]
f=np.load('heart/field.npz'); lo=f['lo']; h=float(f['h']); W=np.load('heart/walls.npz')['L']
P,Q=[],[]
for k,nm in enumerate(('Right atrium','Right ventricle','Left atrium','Left ventricle'),1):
    a=get(nm); T=a[2][a[3]]; A=np.linalg.norm(np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]),axis=1)/2; n=np.maximum(1,np.ceil(A/.0025)).astype(int); r=np.random.default_rng(k); i=np.repeat(np.arange(len(T)),n); u=r.random((len(i),2)); s=u.sum(1)>1; u[s]=1-u[s]; p=T[i,0]+u[:,:1]*(T[i,1]-T[i,0])+u[:,1:]*(T[i,2]-T[i,0]); P.append(p); Q.append(np.full(len(p),k)); print(nm,len(T),len(p))
P=np.vstack(P); Q=np.concatenate(Q); K=cKDTree(P); w=np.argwhere(W>0); x=w[:,::-1]*h+lo; d,i=K.query(x,workers=-1); M=np.zeros_like(W); M[tuple(w.T)]=Q[i]
np.savez_compressed('heart/member.npz',M=M); np.savez_compressed('heart/samples.npz',P=P.astype(np.float32),Q=Q.astype(np.uint8))
C=np.array([[245,247,248],[120,160,240],[60,90,200],[250,170,130],[230,90,90],[150,60,170],[60,170,120]],np.uint8)
def tile(a): return Image.fromarray(C[a][::-1]).resize((a.shape[1]*2,a.shape[0]*2),0)
zs=[-1.5,-.5,.5,1.2,2,2.8,3.6,4.4]; ims=[tile(M[int(round((q-lo[2])/h))]) for q in zs]
ys=[125.5,127,128.5,129.5,130.5,131.5]; im2=[Image.fromarray(C[M[:,int(round((q-lo[1])/h))]]).resize((440,420),0) for q in ys]
w_,H=ims[0].size; I=Image.new('RGB',(w_*4,H*2+430*2),(255,255,255)); [I.paste(i,((k%4)*w_,(k//4)*H)) for k,i in enumerate(ims)]; [I.paste(i,((k%4)*w_,2*H+(k//4)*430)) for k,i in enumerate(im2)]; I.save('heart/member.png')
