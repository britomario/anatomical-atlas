"""Schematic conducting system, laid on the inner surfaces of the model."""
import sys; sys.path.insert(0,'heart'); from build import *; from render import *
np.set_printoptions(precision=2,suppress=True); r=np.random.default_rng(4); out={}; s1=pickle.load(open('heart/scheme1.pkl','rb'))
inner={2:ws==2,3:ws==3,4:ws==4,5:ws==5}; RA,RV,LV=Skin(inner[2]),Skin(inner[3]),Skin(inner[5]); body=nd.binary_fill_holes(nd.binary_closing(PT>0,iterations=2)|(ws>1)); EP=Skin(body)
# ---- sinu-atrial node: upper end of the terminal sulcus, where the superior vena cava meets the atrium
y0=132.6; q=cells(ws==2); q=q[np.abs(q[:,1]-y0)<.1]; c=q.mean(0); d=unit(np.array([-.80,0,.60])); 
def surface_at(y,d): q=cells(ws==2); q=q[np.abs(q[:,1]-y)<.1]; c=q.mean(0); return EP.V[EP.K.query(c+d*3.)[1]] if False else ray(c,d)
def ray(c,d):
    t=np.arange(0,4,.02); p=c+t[:,None]*d; g=nd.map_coordinates(z['S'].astype(np.float32),((p-lo)/h)[:,::-1].T,order=1); w=np.where(g>.5)[0]; i=w[0]
    while i+1<len(g) and g[i+1]>.5: i+=1
    return p[i]
pts=[surface_at(y,unit(np.array([-np.cos(a),0,np.sin(a)]))) for y,a in ((133.0,1.05),(132.65,.85),(132.2,.62),(131.7,.42),(131.25,.28))]
P=spline(pts,.08); P=EP.rest(P,.03); s=np.linspace(0,1,len(P)); out['sinu-atrial-node']=[tube(P,.05+.22*np.sin(np.pi*np.clip(s*.92+.06,0,1))**.8,12,flat=(EP.normal(P),.5))]; print('no SA',P[0],P[len(P)//2],P[-1])
# ---- atrioventricular node: right side of the atrial septum, above the septal leaflet and in front of the coronary sinus
c,n,u,v=frame('tric'); t,rad=contour('tric',360); ann=lambda a:c+np.interp(np.radians(a),t,rad)*(np.cos(np.radians(a))*u+np.sin(np.radians(a))*v)
AV=RA.V[RA.near(ann(38)-.45*n)]; print('no AV',AV,'anel septal',ann(38)); Nq=lambda sk,p:sk.N[sk.near(p)]
non=B[ID['non-coronary-leaflet']]['v'].mean(0); rcl=B[ID['right-coronary-leaflet']]['v'].mean(0); memb=(non+rcl)/2+np.array([0,-1.0,0]); iv=cells(PT==5); crest=iv[np.argsort(np.linalg.norm(iv-memb,axis=1))[:40]].mean(0); print('membranacea',memb,'crista do septo',crest)
out['atrioventricular-node']=[tube(spline([AV-.28*unit(crest-AV),AV,AV+.28*unit(crest-AV)],.05),np.array([.07,.13,.17,.18,.18,.17,.15,.12,.09,.07][:len(spline([AV-.28*unit(crest-AV),AV,AV+.28*unit(crest-AV)],.05))]+[.07]*9)[:len(spline([AV-.28*unit(crest-AV),AV,AV+.28*unit(crest-AV)],.05))],12,flat=(np.repeat(-Nq(RA,AV)[None],len(spline([AV-.28*unit(crest-AV),AV,AV+.28*unit(crest-AV)],.05)),0),.55))]
start=AV+.25*unit(crest-AV); fork=crest+.45*unit(iv.mean(0)-crest)*1.0; his=spline([start,(start+crest)/2+np.array([0,.12,0]),crest,fork],.08); out['atrioventricular-bundle']=[tube(his,np.linspace(.10,.085,len(his)),10)]
# ---- bundle branches: down each side of the septum to the bases of the papillary muscles
base=lambda V,sk:sk.near(V[np.argsort(-np.linalg.norm(V-sk.V.mean(0),axis=1))[:max(8,len(V)//5)]].mean(0))
apR=raw('Anterior papillary muscle of right ventricle')[0][2]; ipR=raw('Inferior papillary muscle of right ventricle')[0][2]; ipL=raw('Inferior papillary muscle of left ventricle')[0][2]; spL=s1['superior-papillary-muscle-of-left-ventricle'][0][0]
sept=cKDTree(iv[::7])
def on_septum(sk,cost): d=sept.query(sk.V)[0]; sk.weigh(np.where(d<.35,1.,cost)); return d<.35
def begin(sk,p,m): i=np.where(m)[0]; return int(i[np.argmin(np.linalg.norm(sk.V[i]-p,axis=1))])
mR=on_septum(RV,1.6); a0=begin(RV,fork,mR); R=RV.path(a0,base(apR,RV)); R=np.vstack([spline([fork,(fork+R[2])/2,R[2]],.08)[:-1],R[2:]]); R=np.vstack([R[:4],RV.rest(R[4:],.02)]); out['right-bundle']=[tube(R,np.linspace(.085,.055,len(R)),9)]
mL=on_septum(LV,1.6); b0=begin(LV,fork,mL); axis=unit(np.array([.62,-.35,.70])); low=LV.V[mL]; mid=LV.near(low[np.argmin(np.linalg.norm(low-(LV.V[b0]+axis*2.6),axis=1))]); st=LV.path(b0,mid); stem=st[:max(3,int(len(st)*.36))]; div=LV.near(stem[-1]); apex=LV.near(LV.V[np.argmax(LV.V@axis)])
ways=[LV.path(div,base(spL,LV)),LV.path(div,base(ipL,LV)),LV.path(div,apex)]; stem=np.vstack([spline([fork,(fork+stem[2])/2,stem[2]],.08)[:-1],LV.rest(stem[2:],.02)]); out['left-bundle']=[tube(stem,np.linspace(.09,.08,len(stem)),9)]+[tube(LV.rest(w,.02),np.linspace(.075,.05,len(w)),8) for w in ways]
# ---- subendocardial branches: a tree of shortest paths from the ends of the bundle branches
def tree(sk,trunks,count,keep,rmin=.022,seed=1):
    g=np.random.default_rng(seed); w=1+1.4*nd.gaussian_filter1d(g.random(len(sk.V)),1); sk.weigh(w); src=np.unique([sk.near(p) for t in trunks for p in t[len(t)//3:]]); D,pre,_=dijkstra(sk.G,directed=False,indices=src,return_predecessors=True,min_only=True); ok=np.where(keep&np.isfinite(D))[0]; far=np.linalg.norm(sk.V[ok][:,None]-sk.V[src][None,::3],axis=2).min(1); T=[]
    for _ in range(count): i=int(np.argmax(far)); T.append(ok[i]); far=np.minimum(far,np.linalg.norm(sk.V[ok]-sk.V[ok[i]],axis=1))
    load={}; 
    for q in T:
        while q>=0: load[q]=load.get(q,0)+1; q=pre[q]
    kids={}
    for q in load:
        if pre[q]>=0: kids.setdefault(pre[q],[]).append(q)
    L=[]
    for q in [x for x in load if pre[x]<0 or len(kids.get(x,[]))!=1]:
        for k in kids.get(q,[]):
            ch=[q,k]
            while len(kids.get(ch[-1],[]))==1: ch.append(kids[ch[-1]][0])
            p=sk.V[ch]; p=soften(resample(p,.1),4) if len(p)>2 else p; p=resample(p,.2); p[0],p[-1]=sk.V[ch[0]],sk.V[ch[-1]]; p=sk.rest(p,.01); L.append(tube(p,min(.05,rmin+.011*np.sqrt(load[ch[1]])),6))
    print('ramos',len(L),'tri',sum(len(t) for _,t in L)); return L
cm,nm,_,_=frame('mit'); dL=(LV.V-cm)@nm; aort=(B[ID['left-coronary-leaflet']]['v'].mean(0)+non+rcl)/3; keepL=(dL>1.3)&(np.linalg.norm(LV.V-aort,axis=1)>2.6)
dR=(RV.V-c)@n; pv=np.array([2.65,131.9,4.75]); keepR=(dR>1.2)&(np.linalg.norm(RV.V-pv,axis=1)>2.8)
out['subendocardial-branches']=tree(RV,[R],42,keepR,seed=3)+tree(LV,ways,46,keepL,seed=5)
pickle.dump(out,open('heart/scheme2.pkl','wb')); [print(k,len(x),sum(len(t) for _,t in x),{open_edges(t) for _,t in x}) for k,x in out.items()]
Sd=pickle.load(open('heart/solids.pkl','rb')); COL={'right-atrium':(150,95,90),'right-ventricle':(165,85,80),'left-atrium':(175,110,100),'left-ventricle':(160,75,70),'interventricular-septum':(150,65,75),'interatrial-septum':(165,95,85)}
def half(zc): return [(v,t[(v[t][:,:,2]<zc).all(1)],COL[n]) for n,(v,t) in Sd.items()]
CC=dict(zip(out,((250,235,80),(120,240,120),(90,220,230),(90,160,250),(240,130,230),(250,210,90)))); W=[(*join(x),CC[k]) for k,x in out.items()]
k=dict(center=(2.4,129,2.6),half=6.4); ims=[render(half(zc)+W,0,0,800,**k) for zc in (4.4,2.6)]+[render(W,0,0,800,**k)]+[render([(v,t,COL[n]) for n,(v,t) in Sd.items()]+W,-1.0,.2,800,**k),render(half(5.4)+W,.7,.3,800,**k),render(W,np.pi/2,0,800,**k)]; sheet(ims,3,'heart/scheme2.png')
