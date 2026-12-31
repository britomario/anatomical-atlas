"""Tells the cavities apart by flooding the free space, with the atrioventricular orifices closed."""
import numpy as np, scipy.ndimage as nd, subprocess, json
from PIL import Image
z=np.load('heart/field.npz'); W=z['W'].astype(np.float32); lo=z['lo']; h=float(z['h'])
S=nd.gaussian_filter(W,1.1); wall=S>.5; lab,k=nd.label(wall); big=np.argmax(np.bincount(lab.ravel())[1:])+1; wall=lab==big
print('componentes',k,'parede cm3 %.1f'%(wall.sum()*h**3))
NK=json.load(open('heart/neck.json')); n=W.shape
P=np.stack(np.meshgrid(*[lo[a]+h*np.arange(n[2-a]) for a in (2,1,0)],indexing='ij')[::-1],-1).astype(np.float32)  # xyz per voxel
free=~wall; cap=np.zeros(n,bool); side={}
for k,(A,c,nn) in NK.items():
    d=(P-np.array(c,np.float32))@np.array(nn,np.float32); r=np.linalg.norm(P-np.array(c,np.float32)-d[...,None]*np.array(nn,np.float32),axis=-1)
    sl=free&(np.abs(d)<h*1.05)&(r<2.6); L,m=nd.label(sl); i=np.bincount(L[sl&(r<.6)]).argmax(); cap|=L==i; side[k]=(L==i,d)
D=nd.distance_transform_edt(free)*h
ix=lambda p:tuple(np.round((np.array(p)-lo)/h).astype(int)[::-1])
seeds={'RA':(-1.6,129.5,1.5),'RV':(2.0,127.5,5.2),'LA':(2.6,130.6,-1.2),'LV':(4.6,127.6,2.2)}
mk=np.zeros(n,np.uint8); mk[0]=mk[-1]=1; mk[:,0]=mk[:,-1]=1; mk[:,:,0]=mk[:,:,-1]=1
for i,s in enumerate(seeds): mk[(np.linalg.norm(P-np.array(seeds[s],np.float32),axis=-1)<.4)&free]=i+2
H=np.where(wall|cap,1e9,-D).astype('<f4'); H.tofile('heart/h.bin'); mk.tofile('heart/m.bin')
subprocess.run(['heart/flood',str(n[2]),str(n[1]),str(n[0]),'heart/h.bin','heart/m.bin','heart/o.bin'],check=True)
ws=np.fromfile('heart/o.bin',np.uint8).reshape(n).copy(); ws[wall]=0
for k,(a,b) in dict(tric=(2,3),mit=(4,5)).items(): c,d=side[k]; ws[c]=np.where(d[c]<0,a,b)
for i,s in enumerate(('fora','RA','RV','LA','LV')): print(s,'cm3 %.1f'%((ws==i+1).sum()*h**3))
np.savez('heart/labels.npz',wall=wall,ws=ws,S=S.astype(np.float16))
C=np.array([[190,70,60],[245,247,248],[120,160,240],[60,90,200],[250,170,130],[230,90,90]],np.uint8)
def tile(a): return Image.fromarray(C[a][::-1]).resize((a.shape[1]*2,a.shape[0]*2),0)
A=np.where(wall,0,ws)
zs=[-1.5,.5,1.2,2,2.8,3.6,4.4,5.2]; ims=[tile(A[int(round((q-lo[2])/h))]) for q in zs]; w,H2=ims[0].size
R=Image.new('RGB',(w*4,H2*2)); [R.paste(i,((k%4)*w,(k//4)*H2)) for k,i in enumerate(ims)]; R.save('heart/labels.png')
