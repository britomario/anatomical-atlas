"""Small software renderer used to look at the results."""
import numpy as np
from PIL import Image
def look(yaw,pitch=0):
    cy,sy,cp,sp=np.cos(yaw),np.sin(yaw),np.cos(pitch),np.sin(pitch); f=np.array([sy*cp,sp,cy*cp]); r=np.array([cy,0,-sy]); u=np.cross(f,r); return np.array([r,u,f])
def render(parts,yaw=0,pitch=0,size=700,center=None,half=6.5,bg=(245,247,248)):
    """parts: (v,t,rgb[,alpha]); orthographic, nearest wins; alpha parts blend afterwards."""
    M=look(yaw,pitch); allv=np.vstack([p[0] for p in parts]); c=np.array(center) if center is not None else (allv.min(0)+allv.max(0))/2
    img=np.empty((size,size,3)); img[:]=bg; zb=np.full((size,size),-1e9)
    def draw(v,t,col,blend=None):
        q=(v-c)@M.T; P=np.stack([(q[:,0]/half*.5+.5)*size,(.5-q[:,1]/half*.5)*size,q[:,2]],1); T=P[t]
        n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]); w=v[t]; N=np.cross(w[:,1]-w[:,0],w[:,2]-w[:,0]); N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-9); N=N@M.T; N*=np.sign(N[:,2:3]+1e-12)
        sh=.35+.65*np.clip(N@np.array([-.45,.5,.74]),0,1)
        for tri,s in zip(T,sh):
            x0,y0=np.floor(tri[:,:2].min(0)).astype(int); x1,y1=np.ceil(tri[:,:2].max(0)).astype(int); x0,y0=max(x0,0),max(y0,0); x1,y1=min(x1,size-1),min(y1,size-1)
            if x1<x0 or y1<y0: continue
            X,Y=np.meshgrid(np.arange(x0,x1+1)+.5,np.arange(y0,y1+1)+.5); a,b,d=tri
            D=(b[0]-a[0])*(d[1]-a[1])-(b[1]-a[1])*(d[0]-a[0])
            if abs(D)<1e-9: continue
            l1=((X-a[0])*(d[1]-a[1])-(Y-a[1])*(d[0]-a[0]))/D; l2=((b[0]-a[0])*(Y-a[1])-(b[1]-a[1])*(X-a[0]))/D; m=(l1>=-1e-6)&(l2>=-1e-6)&(l1+l2<=1+1e-6)
            if not m.any(): continue
            z=a[2]+l1*(b[2]-a[2])+l2*(d[2]-a[2]); s0=(slice(y0,y1+1),slice(x0,x1+1)); ok=m&(z>zb[s0])
            if blend is None: zb[s0]=np.where(ok,z,zb[s0]); img[s0]=np.where(ok[...,None],np.array(col)*s,img[s0])
            else: img[s0]=np.where(ok[...,None],img[s0]*(1-blend)+np.array(col)*s*blend,img[s0])
    for p in parts:
        if len(p)==3 or p[3]>=1: draw(*p[:3])
    for p in parts:
        if len(p)>3 and p[3]<1: draw(p[0],p[1],p[2],p[3])
    return Image.fromarray(np.clip(img,0,255).astype(np.uint8))
def sheet(ims,cols,fn):
    w,h=ims[0].size; R=Image.new('RGB',(w*cols,h*((len(ims)+cols-1)//cols)),(255,255,255))
    for k,i in enumerate(ims): R.paste(i,((k%cols)*w,(k//cols)*h))
    R.save(fn)
