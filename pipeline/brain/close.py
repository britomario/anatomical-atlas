"""Closes the brain into solid matter: joins the halves, fills what the model leaves empty between its pieces and completes the cortex of the insula."""
import sys; sys.path.insert(0,'brain'); from parity import *; import scipy.ndimage as nd,time
z=np.load('brain/labels.npz'); A=z['A'].copy(); K=[str(k) for k in z['keys']]; ID={k:i for i,k in enumerate(K,1)}; X=(lo[0]+h*np.arange(n[0])); Y=(lo[1]+h*np.arange(n[1])); Z=(lo[2]+h*np.arange(n[2])); mid=181
is_=lambda *k:np.isin(A,[ID[q] for q in k])
ball=lambda r:(lambda g:(g**2).sum(0)<=r*r+.01)(np.stack(np.meshgrid(*[np.arange(-r,r+1)]*3,indexing='ij')))
# the seam of one voxel between the two halves
for k in ('mid','pons','med','cc','sp','cb'):
    m=A==ID[k]; s=m[:,:,mid-2]&m[:,:,mid+2]
    for x in (mid-1,mid,mid+1): A[:,:,x]=np.where(s&(A[:,:,x]==0),ID[k],A[:,:,x])
deep=is_('cau','ic','put','gp','th','hy','amy','ac','lv','fx','v3','st','sp','mid','bp')
def holes(U,r):
    """Empty places enclosed in the coronal plane once gaps of up to 2r voxels are bridged."""
    D=nd.generate_binary_structure(2,1); d=nd.iterate_structure(D,r); H=np.zeros_like(U)
    for k in range(U.shape[0]):
        if U[k].any(): c=nd.binary_closing(np.pad(U[k],r+1),d)[r+1:-r-1,r+1:-r-1]; H[k]=nd.binary_fill_holes(c)&~U[k]
    return H
U=A>0; H=holes(U,3); L,m=nd.label(H); near=nd.binary_dilation(deep,iterations=2); touch=np.unique(L[near&(L>0)]); size=np.bincount(L.ravel())
print('buracos',m,'tocam o centro',len(touch)); F=np.isin(L,touch)
C=nd.center_of_mass(F,L,touch); big=sorted(((size[t]*h**3,tuple(np.round([X[int(c[2])],Y[int(c[1])],Z[int(c[0])]],1))) for t,c in zip(touch,C)),reverse=True)[:14]; print([(round(float(a),2),b) for a,b in big])
np.savez_compressed('brain/fill.npz',A=A,F=F)
from PIL import ImageDraw
PAL=np.array([(250,250,252),(207,167,155),(240,232,214),(194,154,147),(217,194,171),(205,180,150),(190,165,140),(230,210,160),(250,220,120),(255,250,190),(150,90,170),(120,220,220),(110,60,140),(230,120,170),(240,140,60),(200,60,60),(60,150,60),(20,90,40),(255,210,0),(255,120,0),(180,140,0),(120,200,170),(60,120,230),(20,60,200),(0,200,255),(90,170,255),(230,20,40),(0,0,0),(150,0,0),(120,120,0),(255,150,150),(90,30,30),(255,90,200),(0,0,0),(0,0,0),(0,0,0),(255,0,255)],np.uint8)
B=np.where(F,36,A)
def cor(v,x=(-6.6,.4),y=(157.5,166.5),s=4):
    a=B[int(round((v-lo[2])/h)),int((y[0]-lo[1])/h):int((y[1]-lo[1])/h),int((x[0]-lo[0])/h):int((x[1]-lo[0])/h)]; I=Image.fromarray(PAL[a][::-1]).resize((a.shape[1]*s,a.shape[0]*s),0); ImageDraw.Draw(I).text((5,5),f'z={v}',fill=(0,0,0)); return I
def sheet(I,c,fn,k=1):
    w,H=I[0].size; R=Image.new('RGB',(w*c,H*((len(I)+c-1)//c)),(255,255,255)); [R.paste(i,((j%c)*w,(j//c)*H)) for j,i in enumerate(I)]; R.resize((int(R.width*k),int(R.height*k))).save(fn)
sheet([cor(v) for v in (4.4,3.8,3.2,2.6,2,1.4,.8,.2,-.4,-1,-1.8,-2.6)],4,'brain/fill.png',.62)
