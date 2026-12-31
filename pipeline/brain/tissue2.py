"""Second pass: missing cortex, the layers beside the putamen and the pieces the model lacks."""
import sys; sys.path.insert(0,'brain'); src=open('brain/tissue.py').read().split('P=np.zeros(n3,np.uint8)')[0]; exec(src); P=np.load('brain/tissue0.npz')['P'].copy()
SYL,MED,SUB,CAL,CIS,VEL,CER=3,4,5,6,7,8,9; X,Yg,Zg=[np.broadcast_to(g,n3) for g in(gx,gy,gz)]
report=lambda k,m:print(f'{k}: {m.sum()*h**3:.2f}',end='; ')
CTX=(CORTEX,CING,PARA)
# ---- midline: thalami joined through the hole of the third ventricle, fornices side by side
m=(P==0)&(X>-.34)&((Zg-.27)**2+(Yg-162.6)**2<.36**2); P[m]=TH; report('aderencia',m)
col=P[:,:,mid-3]; m=(P[:,:,mid-3:]==0)&(col==FX)[:,:,None]; P[:,:,mid-3:][m]=FX
# the septum is a sheet without holes
q=P[:,:,mid-2:mid+1]; sheet_=nd.binary_fill_holes(nd.binary_closing(P[:,:,mid]==SEPT,iterations=2)); q[(q==0)&sheet_[:,:,None]]=SEPT
# ---- closed pockets inside the hemisphere
def pockets(limit,w=2):
    L,m=nd.label(nd.binary_erosion(P==0)); s=np.bincount(L.ravel()); s[0]=0; keep=[i for i in range(1,m+1) if s[i]*h**3<limit]; q=nd.binary_dilation(np.isin(L,keep),iterations=w)&(P==0)&~np.isin(W,(SYL,CAL,CIS,VEL,CER,MED,SUB))&(X<-.45); a,b=dist(P==WHITE),dist(np.isin(P,CTX)); P[q]=np.where(a<b+.06,WHITE,CORTEX)[q]; report('bolsas',q)
pockets(4.)
v=(P==0)&(dist(np.isin(P,(LV,HIP,AMY,CAU)))<.24)&(dist(P==WHITE)<.24)&(X<-.9)&(W!=CIS)&(Yg<163.4); P[v]=WHITE; report('junto ao corno inferior',v)
# ---- anterior part of the cingulate gyrus and the cortex under the rostrum: a ribbon on the medial face, white matter behind
B5,B6=(W==MED)&(P==0),(W==SUB)&(P==0); ccm=P[:,:,mid]==CC; d2=np.broadcast_to((nd.distance_transform_edt(~ccm)*h)[:,:,None].astype(np.float32),n3); front=Zg>1.75; new=np.zeros(n3,bool)
cx=dist(P==CORTEX); dc=dist(P==CC); rost=(Yg<162.78)&(Zg<4.0); in_=X<=-.06
m=B5&(X<=-.40); P[m]=WHITE; report('branca medial',m)
a=B5&in_&(X>-.40)&~rost; g=a&(d2>.14)&(d2<1.20)&(cx>.05); P[g]=CING; new|=g; report('cingulo anterior',g); o=a&(d2>=1.36); P[o]=CORTEX; report('cortex medial',o)
s=(P==WHITE)&B5&~rost&(X>-.62)&(((d2>=1.20)&(d2<1.36))|(d2<=.14)); P[s]=0      # the two sulci that bound the gyrus
wall=B5&~rost&(X<=-.40)&(X>-.62)&(d2>1.0)&(d2<1.20)|B5&~rost&(X<=-.40)&(X>-.62)&(d2>=1.36)&(d2<1.56); P[wall]=np.where(d2<1.3,CING,CORTEX)[wall]; new|=wall&(d2<1.3)
u=(B5|B6)&rost&front&(dc>.07)&(cx>.04)&in_&(P==0); P[u]=np.where(X>-.40,CORTEX,WHITE)[u]; report('subcaloso',u)
b=B6&~front&(P==0)&((X<-.12)|(Yg>163)); P[b]=WHITE; report('junto ao terceiro ventriculo',b)
# ---- cortex over white matter left bare in the lateral fissure: insula and polar plane
S=(W==SYL)&(P==0); dw=dist(P==WHITE); dq=dist(np.isin(P,CTX)); ins=S&(dw<.27)&(dw<dq+.02); P[ins]=CORTEX; report('insula e plano polar',ins); INS=ins&(Yg>161.2)&(Yg<164.9)&(Zg>-2.4)&(Zg<3.9)&(X>-4.9)
# ---- external capsule, claustrum and extreme capsule between putamen and insula; the claustrum narrows upwards (Gray 835)
dp,di=dist(P==PUT),dist(INS); t=dp+di; out=((Zg-.72)/2.55)**2+((Yg-162.92)/1.46)**2<1; near=(P==WHITE)&(t<.86)&(X<-2.2)&out&(dp<.62); q=dp/np.maximum(t,1e-6); w=np.clip(.20-.17*np.clip((Yg-161.7)/2.45,0,1)**1.4,0,1); P[near&(q<=.5)]=EXC; P[near&(q>.5)]=EXT; P[near&(np.abs(q-.5)<w)&(dp>.13)&(di>.13)]=CLA; [report(k,P==v) for k,v in(('externa',EXC),('claustro',CLA),('extrema',EXT))]
# ---- white matter of the cerebellum
dv=dist(np.isin(P,(VERMIS,CBC))); c=(W==CER)&(P==0)&(((Zg<-2.95)&(Yg>157.5)&((dv<.24)|(Zg<-3.45)))|((X<-.55)&(Zg<-2.35-.35*np.clip(1+X/.9,0,1))&(Yg>157.9))); P[c]=CBW; report('branca do cerebelo',c)
np.savez_compressed('brain/tissue2.npz',P=P,INS=INS,new=new); print()
