"""Winding number of the four chambers on a voxel grid: 1 inside the wall, 0 in the cavities and outside."""
import pickle,numpy as np,struct,subprocess,time
R=pickle.load(open('work/raw.pkl','rb'))
get=lambda nm:[a for v in R.values() for a in v if a[1]==nm and a[0]=='CardioVascular41'][0]
tri=[]
for nm in ('Right atrium','Right ventricle','Left atrium','Left ventricle'):
    a=get(nm); tri.append(a[2][a[3]])
T=np.vstack(tri).astype('<f4'); h=.06; lo=T.reshape(-1,3).min(0)-.6; hi=T.reshape(-1,3).max(0)+.6; n=np.ceil((hi-lo)/h).astype(int)+1
print('grade',n,'pontos',n.prod(),'tri',len(T))
open('heart/in.bin','wb').write(struct.pack('<I3i3ff',len(T),*n,*lo,h)+T.tobytes()); t=time.time()
subprocess.run(['heart/wind','heart/in.bin','heart/out.bin'],check=True); print('s',round(time.time()-t))
W=np.fromfile('heart/out.bin','<f4').reshape(n[2],n[1],n[0]); np.savez_compressed('heart/field.npz',W=W.astype(np.float16),lo=lo,h=h); print(np.percentile(W,[0,1,5,50,95,99,100]).round(2))
