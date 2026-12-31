"""Shapes the middle cerebellar peduncle as one band and clears crumbs, so that every piece is whole."""
import sys; sys.path.insert(0,'brain'); exec(open('brain/tissue.py').read().split('P=np.zeros(n3,np.uint8)')[0]); from scipy.spatial import cKDTree
P=np.load('brain/tissue3.npz')['P'].copy(); X,Y,Z=[np.broadcast_to(g,n3) for g in(gx,gy,gz)]
# ---- middle peduncle: a band from the line of the trigeminal nerve into the white matter of the cerebellum
back=(P==MCP)&(R==0); P[back]=CBW; ax=np.array([(-1.66,158.95,-.55),(-1.80,158.85,-1.35),(-1.98,158.68,-2.15),(-2.16,158.42,-2.85),(-2.24,158.28,-3.12)]); s=np.linspace(0,1,120); L=np.linspace(0,1,len(ax)); Q=np.stack([np.interp(s,L,ax[:,i]) for i in range(3)],1); rad=np.interp(s,[0,.35,.75,1],[.30,.62,.60,.30])
b=np.argwhere((X>-3.3)&(X<-.9)&(Y>157.4)&(Y<160.2)&(Z>-3.6)&(Z<.2)); p=np.stack([lo[0]+h*b[:,2],lo[1]+h*b[:,1],lo[2]+h*b[:,0]],1); w=np.array([1.35,1,1.]); d,i=cKDTree(Q*w).query(p*w); t=np.zeros(n3,bool); t[tuple(b[d<rad[i]].T)]=True
m=t&((P==CBW)|((P==0)&(Z<-1.6))|((P==STEM)&(X<-1.50))); P[m]=MCP
front=(P==CBW)&(Z>-2.95)&(X<-1.25); P[front]=0
print('pedunculo medio %.2f cm3'%((P==MCP).sum()*h**3))
# ---- midline: the septum is whole between the corpus callosum and the fornix; behind the column of the fornix the interventricular foramen joins the lateral and the third ventricle
FXm=P[:,:,mid-3]==FX; zf=np.where((P[:,:,mid]==FX).any(1))[0]; ks=[0,0]
for d in range(11):
    s=P[:,:,mid-d]; fx=FXm if d<3 else s==FX; up=np.cumsum(fx[:,::-1],1)[:,::-1]>0; front=np.cumsum(fx[::-1],0)[::-1]>0; under=np.cumsum(fx,1)>0      # fornix above, in front of or below each point
    wall=np.isin(s,(V3,TH)); low=np.cumsum(wall,1)>0; rear=np.cumsum(wall,0)>0; z_=(gz.ravel()[:,None]>.45)&(gz.ravel()[:,None]<1.75); y_=(gy.ravel()[None,:]>162.2)&(gy.ravel()[None,:]<164.0)
    m=(s==WHITE)&z_&y_&(up|front)&(low|rear)&~fx; s[m]=V3; ks[1]+=m.sum()
    if d>2: continue
    roof=np.cumsum((s==CC)[:,::-1],1)[:,::-1]>0; face=np.cumsum((s==CC)[::-1],0)[::-1]>0; ahead=~front&~under&(gz.ravel()[:,None]>.45); inn=roof&face&np.isin(s,(0,WHITE,LV))&((under&(np.arange(n3[0])[:,None]>=zf[0]))|(ahead&(nd.binary_dilation(s==SEPT,iterations=9))))&(gy.ravel()[None,:]>162.35); s[inn]=SEPT; inn2=nd.binary_fill_holes(s==SEPT)&(s!=SEPT); s[inn2]=SEPT; ks[0]+=inn.sum()+inn2.sum()
print('septo %.3f cm3; forame interventricular %.3f cm3'%(ks[0]*h**3,ks[1]*h**3))
# ---- crumbs: every piece keeps its main bodies, the rest goes to the neighbour that surrounds it
NM={CORTEX:'cortex',WHITE:'white',CING:'cing',PARA:'para',CBC:'cbc',CBW:'cbw',VERMIS:'vermis',STEM:'stem',CC:'cc',CAU:'cau',IC:'ic',PUT:'put',GP:'gp',TH:'th',HY:'hy',HIP:'hip',AMY:'amy',FX:'fx',AC:'ac',LV:'lv',V3:'v3',AQ:'aq',V4:'v4',CP:'cp',PIN:'pin',RN:'rn',CLA:'cla',EXC:'exc',EXT:'ext',STN:'stn',DG:'dg',DN:'dn',MCP:'mcp',OPT:'opt',SEPT:'sept',HC:'hc'}
least={CORTEX:.05,WHITE:.05,CBC:.02,STEM:.03,VERMIS:.02,CBW:.05,CING:.03,PARA:.05,CP:.004,OPT:.01}; free=np.zeros(n3,bool); st=nd.generate_binary_structure(3,1)
for k,nm in NM.items():
    q,c=nd.label(P==k,st); v=np.bincount(q.ravel())*h**3; v[0]=0
    if c: keep=np.where(v>=least.get(k,.35*v.max()))[0]; f=(q>0)&~np.isin(q,keep); free|=f
print('migalhas %.2f cm3'%(free.sum()*h**3)); base=P.copy(); base[free]=0
near=nd.distance_transform_edt(free|(base==0),return_distances=False,return_indices=True); vote=base[tuple(near)]; P[free]=vote[free]
np.savez_compressed('brain/tissue4.npz',P=P)
