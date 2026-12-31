"""Schematic cardiac plexus, pericardium and inferior interventricular artery; right marginal branch taken from the model."""
import sys; sys.path.insert(0,'heart'); from build import *; from render import *; from pieces import pieces
np.set_printoptions(precision=2,suppress=True); g=np.random.default_rng(7); out={}
vz=np.load('heart/vessels.npz'); g0,H2,n3=vz['g0'],float(vz['h']),vz['n']; shp=(n3[2],n3[1],n3[0]); mask=lambda s:np.unpackbits(vz[s])[:np.prod(shp)].reshape(shp).astype(bool)
P3=np.stack(np.meshgrid(*[g0[a]+H2*np.arange(n3[a]) for a in (2,1,0)],indexing='ij')[::-1],-1)
body=nd.binary_fill_holes(nd.binary_closing(PT>0,iterations=2)|(ws>1)); on3=lambda m:nd.map_coordinates(m.astype(np.float32),((P3-lo)/h)[...,::-1].reshape(-1,3).T,order=1).reshape(shp)>.5
heart=on3(body); air=mask('trachea')|mask('right-main-bronchus')|mask('left-main-bronchus'); ves={s:mask(s) for s in vz.files if s not in('g0','h','n','trachea','right-main-bronchus','left-main-bronchus')}
# ---- pericardium: a smooth sac around the heart and the roots of the great vessels, open where the vessels pass
root=heart.copy(); Y=P3[...,1]
for s,top in (('ascending-aorta',135.3),('pulmonary-trunk',134.9),('superior-vena-cava',135.2)): root|=ves[s]&(Y<top)
cor=np.vstack([raw(k)[0][2] for k in ('Right coronary artery','Anterior interventricular artery','Circumflex artery of heart','Great cardiac vein','Middle cardiac vein','Coronary sinus')]); i=np.round((cor-g0)/H2).astype(int); m=np.zeros(shp,bool); m[i[:,2],i[:,1],i[:,0]]=True; root|=nd.binary_dilation(m,iterations=1)
pd_=24; D=nd.distance_transform_edt(~np.pad(root,pd_))*H2; near=nd.distance_transform_edt(D<1.7)*H2; sg=nd.gaussian_filter((near>1.7-.2).astype(np.float32),2.2); V,T=nets(sg-.5,g0-pd_*H2,H2,smooth=0)
for _ in range(45): V=relax(V,T,.6); V=relax(V,T,-.62)
allv=np.zeros(shp,bool)
for s in ves: allv|=ves[s]
hole=nd.gaussian_filter(nd.distance_transform_edt(~allv)*H2-nd.distance_transform_edt(allv)*H2,.8); hv=nd.map_coordinates(hole,((V-g0)/H2)[:,::-1].T,order=1,mode='nearest'); T=T[(hv[T]>.04).all(1)]
from scipy.sparse.csgraph import connected_components
n_,c_=connected_components(coo_matrix((np.ones(3*len(T)),(T[:,[0,1,2]].T.ravel(),T[:,[1,2,0]].T.ravel())),shape=(len(V),)*2),directed=False); T=T[c_[T[:,0]]==np.bincount(c_[T[:,0]]).argmax()]; V,T=compact(V,T)
E=np.vstack([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]); key=np.sort(E,1); _,iv_,ct=np.unique(key,axis=0,return_inverse=True,return_counts=True); rim=E[ct[iv_.reshape(-1)]==1]
# even out the rim of each opening before giving the sac its thickness
nb={}
for p_,q_ in rim: nb.setdefault(p_,[]).append(q_); nb.setdefault(q_,[]).append(p_)
for _ in range(25): V2=V.copy(); [V2.__setitem__(i_,.5*V[i_]+.5*V[l_].mean(0)) for i_,l_ in nb.items()]; V=V2
f_=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]); N_=np.zeros_like(V); [np.add.at(N_,T[:,k_],f_) for k_ in range(3)]; N_=unit(N_)
for _ in range(6): N_=unit(relax(N_,T,.6))
o_=len(V); V=np.vstack([V+N_*.05,V-N_*.05]); T=np.vstack([T,T[:,[0,2,1]]+o_]+[[(q_,p_,p_+o_),(q_,p_+o_,q_+o_)] for p_,q_ in rim]); out['pericardium']=[(V,T)]; print('pericardio',len(T),open_edges(T),'vol %.1f'%volume(V,T),V.min(0),V.max(0))
# ---- inferior interventricular artery: along the groove, from the right coronary artery toward the apex
EP=Skin(body); dR=nd.distance_transform_edt(PT!=2)*h; dL=nd.distance_transform_edt(~np.isin(PT,(4,)))*h; at=lambda D,p:nd.map_coordinates(D,((p-lo)/h)[:,::-1].T,order=1,mode='nearest'); f=at(dL,EP.V)-at(dR,EP.V)  # positive on the right ventricle
under=EP.N[:,1]<-.15; EP.weigh(1+7*np.clip(np.abs(f-.22)/.5,0,1)+np.where(under,0,6)); rca,_,pc,_=pieces('Right coronary artery'); V0,T0,c0,_=pieces('Right coronary artery'); main=V0[np.unique(T0[c0==0])]
groove=np.where(under&(np.abs(f-.22)<.12))[0]; d=cKDTree(main).query(EP.V[groove])[0]; st=int(groove[np.argmin(d)]); apex=EP.V[np.argmax(EP.V@unit(np.array([.62,-.35,.70])))]; en=int(groove[np.argmin(np.linalg.norm(EP.V[groove]-(EP.V[st]+.86*(apex-EP.V[st])),axis=1))]); p=EP.path(st,en); a=main[cKDTree(main).query(p[0])[1]]; print('RCA->sulco dist %.2f'%d.min(),'inicio',p[0],'fim',p[-1],'comprimento %.1f'%np.linalg.norm(np.diff(p,axis=0),axis=1).sum())
ringc=lambda q:main[np.linalg.norm(main-q,axis=1)<.16].mean(0); p=np.vstack([spline([ringc(a),(ringc(a)+p[2])/2,p[2]],.1)[:-1],EP.rest(p[2:],.06)]); out['inferior-interventricular-artery']=[tube(p,np.linspace(.095,.04,len(p)),10)]
for t,s in ((.22,1),(.42,-1),(.6,1),(.78,-1)):
    b=p[int(t*len(p))]; w=EP.normal(b[None])[0]; dr=unit(p[min(len(p)-1,int(t*len(p))+2)]-b); side=np.cross(w,dr)*s; e=EP.V[EP.near(b+side*.9+dr*.75)]; m=EP.V[EP.near((b+e)/2+dr*.12)]; q=spline([b,m,e],.12); q[1:]=EP.rest(q[1:],.04); out['inferior-interventricular-artery'].append(tube(q,np.linspace(.05,.024,len(q)),7))
# ---- right marginal branch: tubes of its own in the model
V0,T0,c0,_=pieces('Right coronary artery'); out['right-marginal-branch']=[compact(V0,T0[np.isin(c0,(1,9,13))])]; out['right-coronary-artery']=[compact(V0,T0[~np.isin(c0,(1,9,13))])]
# ---- cardiac plexus: superficial part under the arch, deep part in front of the bifurcation of the trachea
solid=allv|air|heart; dist=nd.distance_transform_edt(~solid)*H2; cost=np.where(solid,60.,1+2.5*np.clip(dist-.12,0,1.2)); pad=slice(None)
box=(slice(35,130),slice(80,190),slice(20,100)); cst=cost[box].astype(np.float32); org=g0+H2*np.array([box[2].start,box[1].start,box[0].start]); ns=cst.shape; ids=np.arange(cst.size).reshape(ns); W=[];I=[];J=[]
for dz in (-1,0,1):
    for dy in (-1,0,1):
        for dx in (-1,0,1):
            if (dz,dy,dx)<=(0,0,0): continue
            a=tuple(slice(max(0,-o),ns[k]-max(0,o)) for k,o in enumerate((dz,dy,dx))); b=tuple(slice(max(0,o),ns[k]-max(0,-o)) for k,o in enumerate((dz,dy,dx))); I.append(ids[a].ravel()); J.append(ids[b].ravel()); W.append((np.sqrt(dz*dz+dy*dy+dx*dx)*(cst[a]+cst[b])/2).ravel())
G=coo_matrix((np.concatenate(W),(np.concatenate(I),np.concatenate(J))),shape=(cst.size,)*2).tocsr(); free=np.argwhere(~solid[box])[:,::-1]*H2+org; KF=cKDTree(free)
idx=lambda p:int(np.ravel_multi_index(tuple(np.clip(np.round((np.array(p)-org)/H2).astype(int),0,np.array(ns[::-1])-1)[::-1]),ns)); snap=lambda p:free[KF.query(p)[1]]
def routes(a,targets):
    _,pre=dijkstra(G,directed=False,indices=idx(a),return_predecessors=True); R=[]
    for t in targets:
        q=[idx(t)]
        while pre[q[-1]]>=0: q.append(pre[q[-1]])
        p=np.stack(np.unravel_index(q[::-1],ns),1)[:,::-1]*H2+org; R.append(resample(soften(resample(p,.12),8),.14))
    return R
sup=[snap(p) for p in ((1.5,136.2,2.0),(2.1,136.0,1.4),(2.6,136.1,2.2),(1.9,136.5,2.7),(1.0,136.0,1.4))]; deep=[snap(p) for p in ((-.5,136.6,.6),(.2,136.9,.9),(.9,136.7,.4),(.3,136.0,.7),(-.9,136.1,.9))]
print('superficial',np.array(sup)); print('profundo',np.array(deep)); L=[]; ln=lambda R,r:[L.append(tube(p,np.linspace(r,r*.75,len(p)),6)) for p in R if len(p)>2]
ln(routes(sup[0],sup[1:]),.035); ln(routes(sup[1],[sup[2],sup[4]]),.03); ln(routes(deep[1],[deep[0],deep[2],deep[3],deep[4]]),.035); ln(routes(deep[3],[deep[4],deep[2],sup[4]]),.03); ln(routes(sup[4],[deep[2]]),.03)
for p,r in ((sup[0],.11),(deep[1],.12),(sup[1],.07),(deep[3],.08),(deep[0],.07)): u=unit(g.normal(0,1,3)); q=np.array([p-u*r*1.3,p-u*r*.6,p,p+u*r*.6,p+u*r*1.3]); L.append(tube(q,np.array([.35,.85,1,.85,.35])*r,9))
vag=lambda x,y:np.array([x,y,-.12]); ln(routes(deep[0],[vag(-1.62,138.9),(-1.3,140.4,-2.4)]),.04); ln(routes(deep[2],[(1.3,140.4,-2.4)]),.04); ln(routes(sup[2],[vag(1.62,138.9)]),.04)
s2=pickle.load(open('heart/scheme2.pkl','rb')); SA=s2['sinu-atrial-node'][0][0].mean(0); lca=raw('Left coronary artery')[0][2]; lad=raw('Anterior interventricular artery')[0][2]; cx=raw('Circumflex artery of heart')[0][2]
def along(V,frac=1.): return V
ln(routes(deep[4],[snap(SA+np.array([-.1,.55,.15]))]),.034); r1=main[np.argsort(np.linalg.norm(main-np.array([.6,132.9,5.3]),axis=1))[:20]].mean(0); r2=main[np.argsort(np.linalg.norm(main-np.array([-.3,130.3,6.6]),axis=1))[:20]].mean(0); ln(routes(sup[0],[snap(r1),snap(r2)]),.034)
l1=lad[np.argsort(np.linalg.norm(lad-lca.max(0),axis=1))[:20]].mean(0); l2=lad[np.argmin(np.abs(lad[:,1]-129.8)+.3*np.linalg.norm(lad-l1,axis=1)*0)]; l3=cx[np.argmin(np.abs(cx[:,1]-130.2))]; ln(routes(sup[2],[snap(l1),snap(l2),snap(l3)]),.034); out['cardiac-plexus']=L
pickle.dump(out,open('heart/scheme3.pkl','wb')); [print(k,len(x),sum(len(t) for _,t in x),{open_edges(t) for _,t in x}) for k,x in out.items()]
Sd=pickle.load(open('heart/solids.pkl','rb')); W=[(v,t[::3],(205,150,140)) for v,t in Sd.values()]; hp=lambda s:(B[ID[s]]['v'],B[ID[s]]['t']); GV=[(*hp(s),c) for s,c in (('ascending-aorta',(200,70,60)),('aortic-arch',(200,70,60)),('pulmonary-trunk',(90,120,190)),('bifurcation-of-pulmonary-trunk',(90,120,190)),('right-pulmonary-artery',(90,120,190)),('left-pulmonary-artery',(90,120,190)),('superior-vena-cava',(70,90,170)),('trachea',(200,205,205)),('right-main-bronchus',(200,205,205)),('left-main-bronchus',(200,205,205)))]; Vg=[(p['v'],p['t'],(230,200,60)) for p in H if S[p['id']]['slug'] in('vagus-nerve','sympathetic-trunk')]
CA=[(*join(out['right-coronary-artery']),(210,60,50)),(*join(out['right-marginal-branch']),(250,140,40)),(*join(out['inferior-interventricular-artery']),(250,220,60)),(raw('Right inferolateral branch of right coronary artery')[0][2],raw('Right inferolateral branch of right coronary artery')[0][3],(150,40,120)),(raw('Middle cardiac vein')[0][2],raw('Middle cardiac vein')[0][3],(60,100,200)),(lad,raw('Anterior interventricular artery')[0][3],(210,60,50))]
PX=[(*join(L),(120,235,90))]; k=dict(center=(1.8,130.6,2),half=8.2); PC=[(*join(out['pericardium']),(210,200,215))]
sheet([render(W+GV+Vg+PX+CA,0,0,800,**k),render(W+GV+Vg+PX+CA,-1.0,.5,800,**k),render(W+CA,0,-1.35,800,**k),render(PC+GV,0,0,800,**k),render(PC+GV,np.pi,.1,800,**k),render(PX+Vg+[(v,t,c,.25) for v,t,c in GV],.5,.2,800,center=(1,136,1),half=4)],3,'heart/scheme3.png')
