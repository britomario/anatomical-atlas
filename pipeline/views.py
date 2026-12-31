"""Share of each part visible from eight azimuths once everything shallower is removed."""
import pickle,json,numpy as np,collections
H=pickle.load(open('work/hi.pkl','rb')); L=json.load(open('work/layer.json')); PX=.22; W=1600
ST={'skin':0,'fascia':0,'muscle-s':1,'muscle-d':2,'vein':3,'artery':3,'nerve':3,'lymph':3,'joint':5,'bone':6}
st=[ST.get(L[p['id']],4) for p in H]; rng=np.random.default_rng(1); smp=[]
for p in H:
    a,b,c=(p['v'][p['t'][:,k]] for k in range(3)); ar=np.linalg.norm(np.cross(b-a,c-a),axis=1)/2; n=np.maximum(1,np.ceil(ar/(PX*PX*.45)).astype(int)); r=np.repeat(np.arange(len(ar)),n)
    u,w=rng.random((2,len(r))); f=u+w>1; u[f],w[f]=1-u[f],1-w[f]; smp.append((a[r]+(b-a)[r]*u[:,None]+(c-a)[r]*w[:,None]).astype(np.float32))
res=np.zeros((len(H),8))
for s in range(0,7):
    occ=[smp[k] for k in range(len(H)) if (st[k]>=s if s!=4 else st[k]==4)]
    ix=[k for k in range(len(H)) if st[k]==s]
    if not ix: continue
    A=np.vstack(occ); V=np.vstack([H[k]['v'] for k in ix]); N=np.vstack([H[k]['n'] for k in ix]); own=np.repeat(np.arange(len(ix)),[len(H[k]['v']) for k in ix]); cnt=np.bincount(own)
    for d in range(8):
        t=d*np.pi/4; D=np.array([np.sin(t),0,np.cos(t)]); e1=np.cross([0,1,0],D); z=np.full(W*W,-1e9,np.float32)
        f=lambda P:(np.floor((P[:,1]+90)/PX).astype(int)*W+np.floor((P@e1+110)/PX).astype(int))
        np.maximum.at(z,f(A),A@D); vis=((N@D)>.15)&((V@D)>=z[f(V)]-.3); res[ix,d]=np.bincount(own,vis,len(ix))/cnt
out=[''.join(str(min(9,int(x*18))) for x in r) for r in res]; json.dump(out,open('work/views.json','w'))
S=json.load(open('work/structures.json'))
for k,p in enumerate(H):
    if S[p['id']]['en'] in('Popliteus muscle','Subscapularis muscle','Kidney','Heart','Left ventricle','Sciatic nerve','Biceps brachii muscle','Long head of biceps brachii','Soleus muscle','Vertebral artery','Spleen','Parietal bone','Trachea') : print(S[p['id']]['en'],p['side'],out[k])
