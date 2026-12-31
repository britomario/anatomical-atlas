"""Right half of the brain as one partition of solid pieces. Codes in PART; what is drawn by the atlas is listed in SCHEME."""
import sys; sys.path.insert(0,'brain'); from view import *; import scipy.ndimage as nd
z=np.load('brain/fill.npz'); A=z['A']; mid=181; R=A[:,:,:mid+1].copy(); W=np.load('brain/basins.npz')['W']; n3=R.shape; K=[str(k) for k in np.load('brain/labels.npz')['keys']]; ID={k:i for i,k in enumerate(K,1)}
gx,gy,gz=(lo[0]+h*np.arange(n3[2])).astype(np.float32)[None,None,:],(lo[1]+h*np.arange(n3[1])).astype(np.float32)[None,:,None],(lo[2]+h*np.arange(n3[0])).astype(np.float32)[:,None,None]
is_=lambda *k:np.isin(R,[ID[q] for q in k])
def dist(m,pad=8): return (nd.distance_transform_edt(~np.pad(m,((0,0),(0,0),(0,pad)),mode='reflect'))*h)[:,:,:n3[2]].astype(np.float32)
CORTEX,WHITE,CING,PARA,CBC,CBW,VERMIS,STEM,CC,CAU,IC,PUT,GP,TH,HY,HIP,AMY,FX,AC,LV,V3,AQ,V4,CP,PIN,RN,CLA,EXC,EXT,STN,DG,DN,MCP,OPT,SEPT,HC=range(1,37)
P=np.zeros(n3,np.uint8)
for a,b in (('cortex',CORTEX),('white',WHITE),('cb',CBC),('mid',STEM),('pons',STEM),('med',STEM),('bp',STEM),('scp',STEM),('cc',CC),('cau',CAU),('ic',IC),('put',PUT),('gp',GP),('th',TH),('hy',HY),('hip',HIP),('amy',AMY),('fx',FX),('ac',AC),('hc',HC),('sp',SEPT),('lv',LV),('v3',V3),('aq',AQ),('v4',V4),('cp',CP),('pin',PIN),('rn',RN),('st',WHITE),('ot',OPT),('mb',HY),('gen',TH)): P[R==ID[a]]=b
from parity import fill as mesh
half=lambda L,s='r':mesh(L,s)[:,:,:mid+1]
P[half(['Cingulate gyrus and sulcus (Middle anterior part)','Cingulate gyrus and sulcus (Middle posterior part)','Cingulate gyrus and sulcus (Posterior dorsal part)','Cingulate gyrus (Posteroventral part*)'])&(P==CORTEX)]=CING
P[half(['Medial occipitotemporal gyrus (Parahippocampal*)'])&(P==CORTEX)]=PARA
P[half(['Lingula of cerebellum','Central lobule','Culmen','Declive','Folium of vermis','Tuber of vermis','Pyramis of vermis','Uvula of vermis','Nodule of vermis'],None)&(P==CBC)]=VERMIS
# ---- white matter around the deep nuclei
P[(P==0)&(W==2)]=WHITE
# ---- narrow slits between cortex and white matter, and inside each, belong to them
for k in (WHITE,CORTEX,CING,PARA): pass
slit=(P==0)&((W==0)|(W==1)); cw=np.isin(P,(CORTEX,CING,PARA,WHITE)); near=dist(np.isin(P,(CORTEX,CING,PARA)))+dist(P==WHITE); s=slit&(near<.13); P[s]=WHITE
np.savez_compressed('brain/tissue0.npz',P=P)
