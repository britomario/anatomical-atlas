"""Draws the layers of the right femur, cut from front to back while it is explored from within, and adds them to the manifest.
The source model has only the outline of the bone, on which it paints the articular surfaces: everything within it is a scheme.
Proportions and places come from Gray (1918): the wall, the cavity and the spongy bone from fig. 249, a frontal section of a femur;
the epiphysial lines from figs. 253-254; the thick patch of the intercondylar fossa from p. 251-254; the cartilage of the head from p. 333.
Run after inside_thigh.py: tools/venv/bin/python tools/inside_femur.py <project>/public/models"""
import sys,json,gzip,struct,os,numpy as np; sys.path.insert(0,'tools'); sys.path.insert(0,'heart'); import pack; from nets import nets
from scipy.ndimage import distance_transform_edt as edt,gaussian_filter as blur,label
from scipy.spatial import cKDTree
from scipy.interpolate import PchipInterpolator as curve
OUT=sys.argv[1]; STEP=pack.STEP; MAN=json.load(open(f'{OUT}/manifest.json')); LAY=[l['id'] for l in MAN['layers']]; ME='femur-in'
# codes of src/viewer/materials.ts
BONE,CARTILAGE,PERIOSTEUM,ARTICULAR,WALL,SPONGY,LINE,ENDOSTEUM,MARROW=0,1,92,93,94,95,96,97,98

def decode(id):
    """Inverse of pack.pack_layer, without the normals."""
    raw=gzip.decompress(open(f'{OUT}/{id}.bin','rb').read()); nv,ni,nc=struct.unpack_from('<III',raw); b=np.frombuffer(raw,np.uint8,offset=12); q=np.zeros((nv,3),np.int64); o=0
    for k in range(3):
        z=b[o:o+nv].astype(np.int64)|(b[o+nv:o+2*nv].astype(np.int64)<<8); q[:,k]=np.cumsum((z>>1)^-(z&1))&0xffff; o+=2*nv
    o+=2*nv; m=b[o:o+nv]; o+=2*nv; c=b[o:o+nc]; end=np.nonzero(c<128)[0]; start=np.r_[0,end[:-1]+1]; code=np.zeros(ni,np.int64)
    for j in range(int((end-start).max())+1): w=start+j<=end; code[w]|=(c[start[w]+j]&0x7f).astype(np.int64)<<(7*j)
    new=code==0; return np.array(MAN['layers'][LAY.index(id)]['hi']['origin'])+q*STEP,m,np.r_[0,np.cumsum(new)[:-1]]-code
def rims(w):
    """Loops of edges that belong to one triangle only, each in the direction of its triangle."""
    E=np.vstack([w[:,[0,1]],w[:,[1,2]],w[:,[2,0]]]); have={(a,b) for a,b in E.tolist()}; nxt={}
    for a,b in E.tolist():
        if (b,a) not in have: nxt.setdefault(a,[]).append(b)
    out=[]
    while nxt:
        a=next(iter(nxt)); loop=[a]
        while True:
            b=nxt[loop[-1]].pop()
            if not nxt[loop[-1]]: del nxt[loop[-1]]
            if b==a: break
            loop.append(b)
        out.append(loop)
    return out
ROW=next(p for p in MAN['parts'] if p[0]=='femur' and p[1]=='R' and LAY[p[2]]=='bone'); v,m,i=decode('bone'); vo,nv,io,ni=ROW[3]; v=v[vo:vo+nv]; m=m[vo:vo+nv]; t=i[io:io+ni].reshape(-1,3)-vo
_,first,at=np.unique(np.round(v/STEP).astype(int),axis=0,return_index=True,return_inverse=True); V=v[first]; T=at.reshape(-1)[t]; CART=m[t[:,0]]==CARTILAGE
Y0,Y1=V[:,1].min(),V[:,1].max(); LEN=Y1-Y0; smooth=lambda a,b,x:(lambda u:u*u*(3-2*u))(np.clip((x-a)/(b-a),0,1))

# ---- the bone as a field: distance to its surface, inside positive, on a grid of half a millimetre
H=.05; LO=V.min(0)-.4; N=np.ceil((V.max(0)+.4-LO)/H).astype(int); X,Y,Z=(LO[k]+np.arange(N[k])*H for k in range(3)); ins=np.zeros((N[2],N[1],N[0]),bool)
for j,y in enumerate(Y+.0007):
    up=V[:,1]>y; W=T[(up[T].sum(1)%3)!=0]
    if not len(W): continue
    a,p=[],[]
    for k in range(3):
        e,g=W[:,k],W[:,(k+1)%3]; q=np.nonzero(up[e]!=up[g])[0]; f=((y-V[e[q],1])/(V[g[q],1]-V[e[q],1]))[:,None]; a.append(q); p.append((V[e[q]]+(V[g[q]]-V[e[q]])*f)[:,[0,2]])
    s=np.vstack(p)[np.argsort(np.concatenate(a),kind='stable')].reshape(-1,2,2)
    for n,z in enumerate(Z+.0003):
        c=(s[:,0,1]>z)!=(s[:,1,1]>z)
        if c.any(): r=s[c]; x=np.sort(r[:,0,0]+(z-r[:,0,1])/(r[:,1,1]-r[:,0,1])*(r[:,1,0]-r[:,0,0])); ins[n,j]=np.searchsorted(x,X)%2==1
D=blur(((edt(ins)-edt(~ins))*H).astype(np.float32),1.2); y=Y[None,:,None]; x=X[None,None,:]; z=Z[:,None,None]; F=(y-Y0)/LEN
gz,gy,gx=np.gradient(blur(D,3)); n=np.sqrt(gx**2+gy**2+gz**2)+1e-6; medial=np.where(gx<0,np.sqrt(gx**2+np.maximum(gy,0)**2),0)/n; lateral=np.maximum(gx,0)/n; del gx,gy,gz,n   # outward normal is minus the gradient; the head points to +x

# ---- compact bone: thickness of its wall at each height, in cm, read from fig. 249 (4/9 of natural size, 568 pixels for the length of the bone).
# The figure shows only the two sides: in front and behind, the wall is their mean, and the thinner of the two from the lesser trochanter upwards
at_=[0,.08,.12,.148,.176,.218,.275,.317,.36,.43,.514,.6,.683,.74,.78,.81,.838,.866,.894,.93,1]
side=curve(at_,[.12,.12,.16,.22,.25,.32,.38,.60,.76,.80,.86,.80,.80,.72,.62,.48,.32,.24,.20,.12,.12]); mid=curve(at_,[.12,.12,.16,.22,.26,.32,.40,.48,.52,.56,.58,.72,.76,.90,.86,.74,.72,.70,.46,.12,.12])
tl,tm=(g(np.clip(F,0,1)).astype(np.float32) for g in(side,mid)); mean=(tl+tm)/2; rest=mean+(np.minimum(tl,tm)-mean)*smooth(.66,.76,F); thick=rest+(tm-rest)*medial**2+(tl-rest)*lateral**2; del medial,lateral
def samples(tri,gap=.06):
    out=[]
    for a,b,c in V[tri]:
        k=max(1,int(np.ceil(max(np.linalg.norm(b-a),np.linalg.norm(c-a),np.linalg.norm(c-b))/gap))); u,w=np.meshgrid(np.arange(k+1),np.arange(k+1)); q=(u+w)<=k; out.append(a+(b-a)*(u[q]/k)[:,None]+(c-a)*(w[q]/k)[:,None])
    return np.vstack(out)
g=np.ones(ins.shape,bool); q=np.round((samples(T[CART])-LO)/H).astype(int); g[q[:,2],q[:,1],q[:,0]]=False; under=1-smooth(.05,.45,(edt(g)*H).astype(np.float32)-np.maximum(D,0)); thick=thick+(.12-thick)*under; del g,under   # a thin shell below the cartilage
# roof of the intercondylar fossa, from front to back: the highest point between the condyles
roof=[]
for zz in np.arange(-3.4,-.4,.2):
    n=int(round((zz-LO[2])/H)); col=ins[n]; r=[]
    for k in range(int((-9.4-LO[0])/H),int((-6.6-LO[0])/H)):
        c=np.nonzero(col[:,k])[0]; r.append(Y[c[0]] if len(c) else 0)
    r=np.array(r); k=int(r.argmax()); roof.append((X[int((-9.4-LO[0])/H)+k],r[k],zz))
roof=np.array(roof); dist=cKDTree(np.vstack([roof[:-1]+(roof[1:]-roof[:-1])*f for f in np.linspace(0,1,8)]))
box=np.nonzero(ins&(F<.12)); p=np.column_stack([X[box[2]],Y[box[1]],Z[box[0]]]); thick[box]+=.30*np.exp(-(dist.query(p)[0]/.55)**2); print('roof of the fossa',roof[[0,-1]].round(2).tolist())
I=blur(D-thick,1.0); I=np.minimum(I,D-.08); del thick   # what the compact bone encloses

# ---- cavity: it narrows as the spongy bone gains on it, towards both ends; its limit is sharp only here
low=np.clip((.36-F)/.19,0,None); top=np.clip((F-.76)/.075,0,None); s=(1.5*np.maximum(low,top)**2).astype(np.float32); C=I-s; I=np.where(s<.07,C,I)   # spongy bone thinner than this counts as compact
gz,gy,gx=np.gradient(C,H); lining=C-.1*np.clip(np.sqrt(gx**2+gy**2+gz**2),.6,1.6); del gx,gy,gz   # a millimetre further in

# ---- epiphysial lines
def plane(c,n): n=np.array(n,float); n/=np.linalg.norm(n); return (x-c[0])*n[0]+(y-c[1])*n[1]+(z-c[2])*n[2]
loops=sorted((l for l in rims(T[CART])),key=len); by=[V[l] for l in loops]; head=max((r for r in by if r[:,1].min()>Y0+.8*LEN),key=len); fovea=min((r for r in by if r[:,1].min()>Y0+.8*LEN),key=len)
c=head.mean(0); nh=np.linalg.svd(head-c)[2][2]; nh*=np.sign(nh[0]); gh=plane(c-nh*.1,nh); near=np.sqrt((x-c[0])**2+(y-c[1])**2+(z-c[2])**2)<3.2; print('head: middle of its rim',c.round(2),'axis',nh.round(2))
# greater trochanter: from its notch, 0.9 cm below its tip, to its lateral surface, 3.5 cm below it (fig. 253)
tip=V[(V[:,0]<-11)&(V[:,1]>Y0+.8*LEN)]; tip=tip[tip[:,1].argmax()]; a=np.array([-11.6,tip[1]-.9]); b=np.array([-14.7,tip[1]-3.5]); u=b-a; gt=plane((a[0],a[1],0),(u[1],-u[0],0)); gt=gt if gt[0,int((tip[1]-LO[1])/H),int((tip[0]-LO[0])/H)]>0 else -gt; print('tip of the greater trochanter',tip.round(2))
# lower end: heights across it, in widths of the bone, from the lateral to the medial side (fig. 253: 187 pixels wide, its lower end at 741)
E=V[V[:,1]<Y0+.12*LEN]; xl,xm=E[:,0].min(),E[:,0].max(); wd=xm-xl; across=curve([-.5,0,.12,.27,.5,.74,.85,1,1.5],Y0+wd*np.array([83,83,72,80,73,66,72,96,96])/187); ld=blur(across((X-xl)/wd),6); gd=(y-ld[None,None,:])
half=.06; slabs=[]
for name,g,where,hint in(('head',gh,near&(F>.8),c),('greater trochanter',gt,(x<-11.2)&(F>.8),(a[0]*.5+b[0]*.5,(a[1]+b[1])/2,-1.5)),('lower end',gd,F<.2,((xl+xm)/2,ld[int(((xl+xm)/2-LO[0])/H)],-2.5))):
    f=np.where(where,np.minimum(I,half-abs(g)),-1); l,k=label(f>0); size=np.bincount(l.reshape(-1)); size[0]=0; keep=l==size.argmax(); f=np.where(keep|(l==0),f,-abs(f)); slabs.append(f.astype(np.float32)); print('line of the',name,'pieces',k,'volume',round(float(keep.sum())*H**3,2))
line=np.maximum.reduce(slabs); del slabs
spongy=np.minimum(np.minimum(I,-C),np.where(line>-H,-line,1))   # the lines go through it

# ---- solids
def surface(f,name,least=.02):
    l,k=label(f>0); size=np.bincount(l.reshape(-1))*H**3; bad=size<least; bad[0]=False; f=np.where(bad[l],-1e-3,f); a,b=nets(f.astype(np.float32),LO,H,smooth=0); return a,b
def sheet(tri,h):
    """The surface of the bone, or a part of it, raised by h: a closed solid that rests on the bone."""
    u,w=np.unique(tri,return_inverse=True); w=w.reshape(-1,3); k=len(u); base=V[u]; top_=base+NV[u]*h[u][:,None]; wall=[(a,b,b+k,a,b+k,a+k) for l in rims(w) for a,b in zip(l,l[1:]+l[:1])]
    f0=np.cross(V[tri[:,1]]-V[tri[:,0]],V[tri[:,2]]-V[tri[:,0]]); f1=np.cross(top_[w[:,1]]-top_[w[:,0]],top_[w[:,2]]-top_[w[:,0]]); print('   folded triangles',int(((f0*f1).sum(1)<0).sum()),'of',len(w))
    return np.vstack([base,top_]),np.vstack([w+k,w[:,::-1],np.array(wall).reshape(-1,3)])
f=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]); NV=np.zeros_like(V); [np.add.at(NV,T[:,k],f) for k in range(3)]; NV/=np.linalg.norm(NV,axis=1,keepdims=True)
assert np.einsum('ij,ij->i',V[T[:,0]],f).sum()>0
rim=cKDTree(head).query(V)[0]; hc=np.where(V[:,1]>Y0+.5*LEN,.10+.12*smooth(0,2.2,rim),.10+.06*smooth(0,.6,cKDTree(np.vstack([r for r in by if r[:,1].min()<Y0+.5*LEN])).query(V)[0]))   # the head: thicker at the centre (Gray 333); the condyles: even
hp=np.full(len(V),.10)
# where the bone is hollowed the raised surface would run into itself: there it is thinner
for _ in range(12):
    q=V+NV*hp[:,None]; f1=np.cross(q[T[:,1]]-q[T[:,0]],q[T[:,2]]-q[T[:,0]]); bad=np.unique(T[((f*f1).sum(1)<.3*(f**2).sum(1))&~CART]); 
    if not len(bad): break
    hp[bad]*=.7
va,ta=surface(I,'inner wall'); K=len(V)
PIECES=[('periosteum',*sheet(T[~CART],hp),PERIOSTEUM,(-21,0,0),1),('articular-cartilage',*sheet(T[CART],hc),ARTICULAR,(-10.5,0,0),1),
 ('compact-bone',np.vstack([V,va]),np.vstack([T,ta[:,::-1]+K]),np.r_[np.full(len(T),BONE),np.full(len(ta),WALL)],(0,0,0),1),
 ('spongy-bone',*surface(spongy,'spongy'),SPONGY,(11.5,0,0),0),('epiphysial-line',*surface(line,'lines'),LINE,(21.5,0,0),0),
 ('endosteum',*surface(np.minimum(C,-lining),'lining'),ENDOSTEUM,(27.5,0,0),0),('yellow-bone-marrow',*surface(lining,'marrow'),MARROW,(31.5,0,0),0)]
def order(t):
    """Vertices numbered as they are first used, which the index code needs."""
    f=t.reshape(-1); u,i=np.unique(f,return_index=True); o=u[np.argsort(i)]; r=np.zeros(int(f.max())+1,np.uint32); r[o]=np.arange(len(o)); return r[f].reshape(-1,3),o
def level(err):
    A=[dict(v=a.astype(np.float32),t=b.astype(np.uint32),m=np.broadcast_to(np.asarray(mt,np.uint8),(len(b),)).copy(),edge=9.,err=err,target=16,iters=0,smooth=0,ao=.6) for _,a,b,mt,_,_ in PIECES]; pack.run(A,'tools/meshprep','work/femur')
    for a in A: a['t'],o=order(a['t']); a.update({k:a[k][o] for k in('v','n','m','ao')})
    return A
def closed(a):
    _,i=np.unique(np.round(a['v']/STEP).astype(int),axis=0,return_inverse=True); w=i.reshape(-1)[a['t']]; e=np.sort(np.vstack([w[:,[0,1]],w[:,[1,2]],w[:,[2,0]]]),1); e=e[e[:,0]!=e[:,1]]; return int((np.unique(e,axis=0,return_counts=True)[1]%2).sum())
hi,lo=level(.006),level(.02)
for (s,*_),a,b in zip(PIECES,hi,lo): print(f"{s:22s} triangles {len(a['t']):6d} {len(b['t']):6d}  open edges {closed(a)} {closed(b)}  first material {a['m'][a['t'][0,0]]}")
ih,mh=pack.pack_layer(hi,f'{OUT}/{ME}.bin'); il,ml=pack.pack_layer(lo,f'{OUT}/{ME}.lo.bin'); keep=[i for i,l in enumerate(LAY) if l!=ME]; assert keep==list(range(len(keep))); n=len(keep)
lod=lambda i:dict(origin=[round(x,4) for x in i['origin']],verts=i['verts'],indices=i['indices'],bytes=i['bytes']); r=lambda z:[round(float(x),2) for x in z]
MAN['layers']=MAN['layers'][:n]+[dict(id=ME,hi=lod(ih),lo=lod(il))]; MAN['parts']=[p for p in MAN['parts'] if p[2]<n]
for (s,_,_,_,off,outer),a,q,w in zip(PIECES,hi,mh,ml): MAN['parts'].append([s,'R',n,q,w,r(a['v'].min(0)),r(a['v'].max(0)),list(off),ROW[8],ROW[9],'99999999' if outer else '00000000',2])
json.dump(MAN,open(f'{OUT}/manifest.json','w'),ensure_ascii=False,separators=(',',':')); print('KB',ih['bytes']//1024,il['bytes']//1024,'manifest KB',os.path.getsize(f'{OUT}/manifest.json')//1024)
np.savez_compressed('work/femur-fields.npz',D=D.astype(np.float16),I=I.astype(np.float16),C=C.astype(np.float16),LO=LO,H=H,fovea=fovea.mean(0))
