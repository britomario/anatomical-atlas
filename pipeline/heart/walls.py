"""Divides the wall by the cavities it lies between: what separates the ventricles, or the atria, is a septum."""
import numpy as np, scipy.ndimage as nd
from PIL import Image
z=np.load('heart/labels.npz'); wall,ws=z['wall'],z['ws']; f=np.load('heart/field.npz'); lo=f['lo']; h=float(f['h'])
D=np.stack([nd.distance_transform_edt(ws!=k)*h for k in (1,2,3,4,5)],-1).astype(np.float32)  # fora RA RV LA LV
o=np.argsort(D,-1); a,b=o[...,0],o[...,1]
L=np.zeros(wall.shape,np.uint8); near=np.argmin(D[...,1:],-1)+1
L[wall]=near[wall]                                              # 1 RA 2 RV 3 LA 4 LV
pair=lambda i,j:((a==i)&(b==j))|((a==j)&(b==i))
L[wall&pair(2,4)]=5; L[wall&pair(1,4)]=5                        # ventricular septum, with the part between right atrium and left ventricle
L[wall&pair(1,3)]=6
print({k:round(float((L==k).sum()*h**3),1) for k in range(1,7)})
for k in (5,6):
    q,m=nd.label(L==k); c=np.bincount(q.ravel())[1:]; print(k,'componentes',sorted((c*h**3).round(2))[::-1][:8])
np.savez_compressed('heart/walls.npz',L=L)
C=np.array([[245,247,248],[120,160,240],[60,90,200],[250,170,130],[230,90,90],[150,60,170],[60,170,120]],np.uint8)
def tile(a): return Image.fromarray(C[a][::-1]).resize((a.shape[1]*2,a.shape[0]*2),0)
zs=[-1.5,-.5,.5,1.2,2,2.8,3.6,4.4]; ims=[tile(L[int(round((q-lo[2])/h))]) for q in zs]
ys=[125.5,127,128.5,129.5,130.5,131.5]; im2=[Image.fromarray(C[L[:,int(round((q-lo[1])/h))]]).resize((220*2,210*2),0) for q in ys]
w,H=ims[0].size; R=Image.new('RGB',(w*4,H*2+430*2),(255,255,255)); [R.paste(i,((k%4)*w,(k//4)*H)) for k,i in enumerate(ims)]; [R.paste(i,((k%4)*w,2*H+(k//4)*430)) for k,i in enumerate(im2)]; R.save('heart/walls.png')
