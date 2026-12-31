"""Third pass: subthalamic nucleus, dentate gyrus, dentate nucleus and middle cerebellar peduncle, each placed by the description of its source."""
import sys; sys.path.insert(0,'brain'); exec(open('brain/tissue.py').read().split('P=np.zeros(n3,np.uint8)')[0]); from scipy.interpolate import CubicSpline
z=np.load('brain/tissue2.npz'); P=z['P'].copy(); X,Y,Z=[np.broadcast_to(g,n3) for g in(gx,gy,gz)]; report=lambda k,m:print(f'{k}: {m.sum()*h**3:.3f} cm3')
# lens under the thalamus, medial to the internal capsule and above the midbrain (StatPearls NBK559002, Gray 812)
c=np.array([-1.06,161.83,.12]); a=np.array([-.88,.47,0]); a/=np.linalg.norm(a); b=np.array([a[1],-a[0],0]); u=(X-c[0])*a[0]+(Y-c[1])*a[1]; v=(X-c[0])*b[0]+(Y-c[1])*b[1]; w=Z-c[2]
m=(u/.47)**2+(v/.165)**2+(w/.43)**2<1; m&=np.isin(P,(WHITE,STEM,TH,0)); P[m]=STN; report('nucleo subtalamico',m)
# notched band along the upper medial edge of the hippocampus, overlapped by the fimbria (Gray 827)
H=P==HIP; pts=[]
for k in range(n3[0]):
    q=np.argwhere(H[k])
    if len(q)<12: continue
    y=lo[1]+h*q[:,0]; x=lo[0]+h*q[:,1]; s=.80*x+.62*y; j=np.argsort(-s)[:4]; pts.append((lo[2]+h*k,x[j].mean(),y[j].mean()))
pts=np.array(pts); zz=pts[:,0]; keep=(zz>-2.45)&(zz<1.0); pts=pts[keep]; zz=pts[:,0]; sx=np.polyval(np.polyfit(zz,pts[:,1],5),zz)-.085; sy=np.polyval(np.polyfit(zz,pts[:,2],5),zz)-.075
C=np.stack([sx,sy,zz],1); L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))]; t=np.arange(0,L[-1],.02); Q=np.stack([np.interp(t,L,C[:,i]) for i in range(3)],1); end=np.clip(np.minimum(t,L[-1]-t)/.35,0,1)**.5; R0=(.118+.03*np.abs(np.sin(np.pi*t/.26)))*(.45+.55*end)
from scipy.spatial import cKDTree
box=np.argwhere((np.abs(X+2.6)<1.2)&(np.abs(Y-161.2)<1.4)&(np.abs(Z+.7)<2.2)); xyz=np.stack([lo[0]+h*box[:,2],lo[1]+h*box[:,1],lo[2]+h*box[:,0]],1); d,i=cKDTree(Q).query(xyz); inn=d<R0[i]; g=np.zeros(n3,bool); g[tuple(box[inn].T)]=True; g&=np.isin(P,(HIP,WHITE,0)); P[g]=DG; report('giro denteado',g); print('  comprimento %.1f cm'%L[-1])
# folded lamina in the white matter of the cerebellum, open towards the superior peduncle (Gray 796)
c=np.array([-1.92,158.14,-3.86]); e=np.array([.68,.37,.74]); p=np.stack([(X-c[0])/e[0],(Y-c[1])/e[1],(Z-c[2])/e[2]],-1); r=np.linalg.norm(p,axis=-1)+1e-6; n_=p/r[...,None]; th=np.arctan2(n_[...,2],n_[...,0]); fold=1+.13*np.sin(8*th+1.5*n_[...,1])*np.clip(1.25-np.abs(n_[...,1]),0,1); hil=n_@(np.array([.80,.32,.50])/np.linalg.norm([.80,.32,.50])); rr=r/fold; shell=(rr<1)&(rr>.70)&(hil<.62)&(P==CBW); P[shell]=DN; report('nucleo denteado',shell)
# from the line of the trigeminal nerve back into the cerebellum (Gray 785, 793)
q=(P==STEM)&(X<-1.52-.10*np.clip((Z+.9)/1.,-1,1))&(Y>157.75)&(Y<160.1)&(Z>-2.75); k=(P==CBW)&(X<-1.02)&(Z>-3.02+.35*np.clip((X+1.9)/.9,0,1))&(Y>157.75)&(Y<159.6); P[q|k]=MCP; report('pedunculo medio, da malha da ponte',q); report('pedunculo medio, ponte ao cerebelo',k)
np.savez_compressed('brain/tissue3.npz',P=P); 
