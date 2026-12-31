"""Schematic leaflets, papillary muscle and chordae that the model lacks."""
import sys; sys.path.insert(0,'heart'); from build import *; from render import *
C=pickle.load(open('heart/cords.pkl','rb')); out={}
def leaflet(k,a0,a1,H,b0,b1,sink=.06,nu=34,nv=14):
    c,n,u,v=frame(k); t,r=contour(k,360); r=nd.gaussian_filter1d(r,4,mode='wrap'); th=np.radians(np.linspace(a0,a1,nu)); R=np.interp(th%(2*np.pi),t,r,period=2*np.pi)+sink; s=np.linspace(0,1,nu); er=np.cos(th)[:,None]*u+np.sin(th)[:,None]*v
    ht=H*np.sin(np.pi*np.clip(s,.02,.98))**.6*(1+.05*np.cos(6*np.pi*s)); G=np.zeros((nu,nv,3)); G[:,0]=c+R[:,None]*er
    for j in range(1,nv): b=np.radians(b0+(b1-b0)*(j/(nv-1))); G[:,j]=G[:,j-1]+(ht/(nv-1))[:,None]*(n*np.cos(b)-er*np.sin(b))
    w=np.linspace(0,1,nv)[None,:]; edge=np.clip(np.minimum(s,1-s)/.08,0,1)[:,None]; return G,(.15-.06*w)*(.55+.45*edge)
def strands(E,tip,out_dir,r=.045,sag=.25,k=7):
    """Cords from points of a free edge that gather at the tip of a papillary muscle."""
    L=[]
    for e,d in zip(E,out_dir): q=np.linalg.norm(tip-e); P=spline([e-d*.08,e+d*q*.22,(e+d*q*.35)*.45+tip*.55,tip],.14); L.append(tube(P,np.linspace(r*.8,r*1.15,len(P)),k))
    return L
def tips(V,c,n,m):
    """Heads of a papillary muscle: its highest points toward the valve, kept apart."""
    x=-(V-c)@n; o=np.argsort(-x); got=[]
    for i in o:
        if all(np.linalg.norm(V[i]-g)>.7 for g in got): got.append(V[i])
        if len(got)==m: break
    return got
c,n,u,v=frame('tric'); G,th=leaflet('tric',100,240,1.55,14,46); out['superior-leaflet-of-right-atrioventricular-valve']=[shell(G,th)]
A=raw('Anterior papillary muscle of right ventricle')[0][2]; Sp=raw('Septal papillary muscle of right ventricle')[0][2]; ta=tips(A,c,n,2); ts=min(Sp,key=lambda p:np.linalg.norm(p-G[4,-1])); print('pontas VD',ta,ts)
i=[4,8,12,16,20,24,28,31]; E=G[i,-1]; D=unit(G[i,-1]-G[i,-3]); L=strands(E[:2],ts,D[:2])+strands(E[2:5],ta[1] if np.linalg.norm(ta[1]-E[3])<np.linalg.norm(ta[0]-E[3]) else ta[0],D[2:5])+strands(E[5:],ta[0] if np.linalg.norm(ta[1]-E[3])<np.linalg.norm(ta[0]-E[3]) else ta[1],D[5:]); out['cords-right']=L
# left side: papillary muscle mirrored across the plane through the axis of the ventricle and the middle of the septum
lv=cells(ws==5); a=unit(np.array([.62,-.35,.70])); c0=lv.mean(0); e1=cells(PT==5).mean(0)-c0; e1=unit(e1-a*(e1@a)); e2=np.cross(a,e1)
V,T=[np.array(x) for x in raw('Inferior papillary muscle of left ventricle')[0][2:4]]; mir=lambda p:p-2*((p-c0)@e2)[:,None]*e2; W=mir(V.astype(float)); F=T[:,[0,2,1]]
D5=nd.distance_transform_edt(ws!=5)*h; val=lambda p:nd.map_coordinates(D5,((p-lo)/h)[:,::-1].T,order=1,mode='nearest'); print('fora da cavidade: inferior %.2f espelhado %.2f'%((val(V)>.05).mean(),(val(W)>.05).mean()),'max',val(V).max().round(2),val(W).max().round(2))
r=np.radians(23); q=W-c0; x=q@a; y1,y2=q@e1,q@e2; W=c0+x[:,None]*a+(y1*np.cos(r)-y2*np.sin(r))[:,None]*e1+(y1*np.sin(r)+y2*np.cos(r))[:,None]*e2; W=W.mean(0)+(W-W.mean(0))*.86
rad=lambda p:unit(p.mean(0)-c0-a*((p.mean(0)-c0)@a)); d=rad(W); best=min(np.arange(-.6,.9,.05),key=lambda s:abs((val(W+d*s)>.05).mean()-(val(V)>.05).mean())); W=W+d*best; print('ajuste radial',best,(val(W)>.05).mean().round(2),'centro',W.mean(0).round(2)); out['superior-papillary-muscle-of-left-ventricle']=[(W,F)]
c,n,u,v=frame('mit'); G,th=leaflet('mit',52,218,2.0,20,44); out['anterior-leaflet-of-left-atrioventricular-valve']=[shell(G,th)]
ti=[t for t in tips(V,c,n,2)]; tsu=tips(W,c,n,2); print('pontas VE inf',np.round(ti,2),'sup',np.round(tsu,2)); near=lambda P,q:min(P,key=lambda p:np.linalg.norm(p-q))
i=[4,8,12,15,18,21,25,29]; E=G[i,-1]; D=unit(G[i,-1]-G[i,-3]); bal=lambda p:np.linalg.norm(near(tsu,p)-p)-np.linalg.norm(near(ti,p)-p); first=bal(G[1,-1])<bal(G[-2,-1]); half=[(j<4)==first for j in range(len(E))]; print('cordas por lado',half)
L=[]
for e,d,s in zip(E,D,half): L+=strands([e],near(tsu if s else ti,e),[d])
# the posterior leaflet is held by both muscles: its free end next to the superior one
Vp,_=C['post']['leaf']; far=np.argsort(np.linalg.norm(Vp-np.mean(tsu,0),axis=1)); pick=[]
for q in far:
    if all(np.linalg.norm(Vp[q]-Vp[p])>.45 for p in pick) and (Vp[q]-c)@n>.15: pick.append(q)
    if len(pick)==3: break
L+=[x for q in pick for x in strands([Vp[q]],near(tsu,Vp[q]),[n])]; out['cords-left']=L
pickle.dump(out,open('heart/scheme1.pkl','wb')); [print(k,len(x),sum(len(t) for _,t in x),[open_edges(t) for _,t in x][:3]) for k,x in out.items()]
hp=lambda s:(B[ID[s]]['v'],B[ID[s]]['t']); SC=(250,190,60)
P=[(*C['inf']['leaf'],(224,213,196)),(*C['sep']['leaf'],(224,213,196)),(*C['post']['leaf'],(224,213,196)),(*C['inf']['cords'],(200,200,215)),(*C['sep']['cords'],(200,200,215)),(*C['post']['cords'],(200,200,215))]+[(*hp(s),(170,70,60)) for s in ('anterior-papillary-muscle-of-right-ventricle','inferior-papillary-muscle-of-right-ventricle','septal-papillary-muscle-of-right-ventricle','inferior-papillary-muscle-of-left-ventricle')]+[(*join(x),SC) for x in out.values()]
k=dict(center=(2.8,128.2,3),half=5.6); sheet([render(P,y,p,760,**k) for y,p in ((0,0),(np.pi/2,0),(np.pi,0),(-.9,.3),(.8,.9),(-.6,-.8))],3,'heart/scheme1.png')
