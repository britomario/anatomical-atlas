import pickle,re,struct,subprocess,os,numpy as np
from PIL import Image
_R=None
def raw():
    global _R
    if _R is None: _R=[a for v in pickle.load(open('work/raw.pkl','rb')).values() for a in v if a[0] in('NervousSystem100','VisceralSystem100')]
    return _R
LO=np.array([-7.24,153.64,-10.24]); HI=np.array([7.24,170.44,8.56])
def grid(h,lo=LO,hi=HI): n=np.round((np.array(hi)-np.array(lo))/h).astype(int)+1; return np.array(lo,float),n
def wind(T,lo,n,h):
    """Winding number of triangles T (k,3,3) on the grid, as [z,y,x]; only the box of the mesh is computed."""
    a=np.maximum(0,np.floor((T.reshape(-1,3).min(0)-lo)/h).astype(int)-1); b=np.minimum(n,np.ceil((T.reshape(-1,3).max(0)-lo)/h).astype(int)+2); m=b-a; W=np.zeros(n[::-1],np.int8)
    if (m<=0).any(): return W
    f=f'brain/_{os.getpid()}'; open(f+'.in','wb').write(struct.pack('<I3i3ff',len(T),*m,*(lo+a*h),h)+T.astype('<f4').tobytes()); subprocess.run(['brain/vox',f+'.in',f+'.out'],check=True); q=np.fromfile(f+'.out',np.int8).reshape(m[::-1]); os.remove(f+'.in'); os.remove(f+'.out'); W[a[2]:b[2],a[1]:b[1],a[0]:b[0]]=q; return W
def tris(names,side=None):
    out=[]
    for a in raw():
        nm=re.sub(r'\.(l|r)$','',a[1]); s=a[1][-1] if re.search(r'\.(l|r)$',a[1]) else 'm'
        if nm in names and (side is None or s==side or s=='m'): out.append((a[1],np.asarray(a[2],float)[np.asarray(a[3])]))
    return out
def vol(T): a,b,c=T[:,0],T[:,1],T[:,2]; return float((a*np.cross(b,c)).sum()/6)
