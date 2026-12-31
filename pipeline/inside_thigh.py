"""Packs the right thigh into a layer of its own, cut across while it is explored from within, and adds it to the manifest.
Everything comes from the layers of the body already published, so the original files are not needed.
Run after inside_leg.py: tools/venv/bin/python tools/inside_thigh.py <project>/public/models [offsets]"""
import sys,json,gzip,struct,os,numpy as np; sys.path.insert(0,'tools'); import pack; from layers import MAT
from scipy.ndimage import distance_transform_edt as edt,gaussian_filter,map_coordinates
from scipy.spatial import cKDTree
OUT=sys.argv[1]; STEP=pack.STEP; MAN=json.load(open(f'{OUT}/manifest.json')); LAY=[l['id'] for l in MAN['layers']]
SURFACE={'anterior':81,'medial':82,'posterior':83}   # muscle by compartment, in the colours of the leg (src/viewer/materials.ts)
# piece: structure, group, whether it is seen from outside in the whole thigh, shift when the thigh is taken apart
P=[('femur','bones',1,(0,0,0)),
 ('femoral-artery','arteries',0,(6.6,0,7.4)),('deep-femoral-artery','arteries',0,(1,0,0.6)),('perforating-femoral-arteries','arteries',0,(0,0,-.9)),
 ('femoral-nerve','nerves',0,(5.6,0,8)),('saphenous-nerve','nerves',0,(6.4,0,8)),
 ('obturator-nerve','nerves',0,(9.2,0,3.2)),('anterior-branch-of-obturator-nerve','nerves',0,(9.2,0,3.2)),('posterior-branch-of-obturator-nerve','nerves',0,(8.8,0,0.9)),('sciatic-nerve','nerves',0,(0.2,0,-1.6)),
 ('fascia-lata','septa',1,(0,0,0)),('lateral-femoral-intermuscular-septum','septa',0,(-6.6,0,-3)),('medial-femoral-intermuscular-septum','septa',0,(5.4,0,6)),
 ('sartorius-muscle','anterior',1,(8,0,9.2)),('rectus-femoris-muscle','anterior',1,(-0.8,0,6.4)),('vastus-lateralis-muscle','anterior',1,(-7.6,0,1.2)),('vastus-intermedius-muscle','anterior',0,(-0.4,0,0.9)),('vastus-medialis-muscle','anterior',1,(3.6,0,7.2)),
 ('pectineus-muscle','medial',1,(7,0,4.8)),('adductor-longus','medial',1,(9,0,4)),('adductor-brevis','medial',0,(8.8,0,2)),('adductor-magnus','medial',1,(9.4,0,-1.2)),('adductor-minimus','medial',0,(8.2,0,0.8)),('gracilis-muscle','medial',1,(13.2,0,0.4)),('obturator-externus','medial',0,(6,0,-0.6)),
 ('long-head-of-biceps-femoris','posterior',1,(-2.4,0,-7.2)),('short-head-of-biceps-femoris','posterior',1,(-4.6,0,-6.2)),('semitendinosus-muscle','posterior',1,(2.6,0,-10)),('semimembranosus-muscle','posterior',1,(5.2,0,-7.4))]
if sys.argv[2:]==['offsets']:
    off={s:list(o) for s,_,_,o in P}; n=LAY.index('thigh-in')
    for p in MAN['parts']:
        if p[2]==n: p[7]=off[p[0]]
    json.dump(MAN,open(f'{OUT}/manifest.json','w'),ensure_ascii=False,separators=(',',':')); sys.exit('offsets replaced')

def decode(id):
    """Inverse of pack.pack_layer."""
    raw=gzip.decompress(open(f'{OUT}/{id}.bin','rb').read()); nv,ni,nc=struct.unpack_from('<III',raw); b=np.frombuffer(raw,np.uint8,offset=12); q=np.zeros((nv,3),np.int64); o=0
    for k in range(3):
        z=b[o:o+nv].astype(np.int64)|(b[o+nv:o+2*nv].astype(np.int64)<<8); q[:,k]=np.cumsum((z>>1)^-(z&1))&0xffff; o+=2*nv
    e=np.stack([(np.cumsum(b[o+k*nv:o+(k+1)*nv].astype(np.int64))&0xff).astype(np.uint8).view(np.int8)/127. for k in(0,1)],1); o+=2*nv
    n=np.column_stack([e,1-np.abs(e).sum(1)]); t=np.maximum(-n[:,2],0); n[:,:2]+=np.where(n[:,:2]>=0,-t[:,None],t[:,None]); n/=np.linalg.norm(n,axis=1,keepdims=True)
    m,ao=b[o:o+nv],b[o+nv:o+2*nv]; o+=2*nv; c=b[o:o+nc]; end=np.nonzero(c<128)[0]; start=np.r_[0,end[:-1]+1]; code=np.zeros(ni,np.int64)
    for j in range(int((end-start).max())+1): w=start+j<=end; code[w]|=(c[start[w]+j]&0x7f).astype(np.int64)<<(7*j)
    new=code==0; return dict(v=np.array(MAN['layers'][LAY.index(id)]['hi']['origin'])+q*STEP,n=n,m=m,ao=ao,i=np.r_[0,np.cumsum(new)[:-1]]-code)
BODY={}
def take(slug):
    row=next(p for p in MAN['parts'] if p[0]==slug and p[1]=='R' and not LAY[p[2]].endswith('-in')); id=LAY[row[2]]
    if id not in BODY: BODY[id]=decode(id)
    L=BODY[id]; vo,nv,io,ni=row[3]; s=slice(vo,vo+nv); return dict(v=L['v'][s].copy(),n=L['n'][s].copy(),m=L['m'][s].copy(),ao=L['ao'][s].copy(),t=L['i'][io:io+ni].reshape(-1,3)-vo),row

def weld(a):
    _,first,at=np.unique(np.round(a['v']/STEP).astype(int),axis=0,return_index=True,return_inverse=True); return first,at.reshape(-1)[a['t']]
def shells(w,n):
    p=np.arange(n)
    def root(i):
        while p[i]!=i: p[i]=p[p[i]]; i=p[i]
        return i
    for x,y,z in w: a=root(x); p[root(y)]=a; p[root(z)]=a
    return np.array([root(x) for x in w[:,0]])
def rims(w):
    """Loops of edges that belong to one triangle only, each in the direction of its triangle."""
    E=np.vstack([w[:,[0,1]],w[:,[1,2]],w[:,[2,0]]]); E=E[E[:,0]!=E[:,1]]; have={(a,b) for a,b in E}; nxt={}
    for a,b in E:
        if (b,a) not in have: nxt.setdefault(a,[]).append(b)
    out=[]
    while nxt:
        a=next(iter(nxt)); loop=[a]
        while True:
            b=nxt[loop[-1]].pop(); 
            if not nxt[loop[-1]]: del nxt[loop[-1]]
            if b==a: break
            loop.append(b)
        out.append(loop)
    return out
def split(a):
    """A trunk and its small branches, whose roots lie within it: apart, each has a section of its own."""
    first,w=weld(a); s=shells(w,len(first)); u,c=np.unique(s,return_counts=True); big=s==u[c.argmax()]; return [dict(a,t=a['t'][big]),dict(a,t=a['t'][~big])] if len(u)>1 else [a]
def join(a,v,n,t,m):
    k=len(a['v']); return dict(v=np.vstack([a['v'],v]),n=np.vstack([a['n'],n]),t=np.vstack([a['t'],np.asarray(t)+k]),m=np.r_[a['m'],np.full(len(v),m,np.uint8)],ao=np.r_[a['ao'],np.full(len(v),252,np.uint8)])
def close(a):
    """Drops the loose triangles and puts a lid on the open end of a tendon, a vessel or a nerve, so that its section can be filled."""
    first,w=weld(a); s=shells(w,len(first)); u,c=np.unique(s,return_counts=True); a['t']=a['t'][~np.isin(s,u[c<4])]; first,w=weld(a); lids=0
    for loop in rims(w):
        p=a['v'][first[loop]]; c=p.mean(0); q=np.roll(p,-1,0); f=np.cross(q-c,p-c); f=f.sum(0)/np.linalg.norm(f.sum(0)); k=len(p)
        a=join(a,np.vstack([p,c]),np.tile(f,(k+1,1)),[((i+1)%k,i,k) for i in range(k)],a['m'][first[loop[0]]]); lids+=1
    return a,lids
def refine(a,most=.3):
    """Splits the long edges of a straight stretch, so that it can bend."""
    while True:
        v,t=a['v'],a['t']; long=np.stack([np.linalg.norm(v[t[:,k]]-v[t[:,(k+1)%3]],axis=1)>most for k in range(3)],1)
        if not long.any(): return a
        mid={}; new=[]
        def half(x,y):
            e=(min(x,y),max(x,y)); 
            if e not in mid: mid[e]=len(v)+len(mid)
            return mid[e]
        for tri,l in zip(t.tolist(),long.tolist()):
            n=sum(l)
            if not n: new.append(tri); continue
            k=l.index(True) if n==1 else (l.index(False)+1)%3 if n==2 else 0; x,y,z=tri[k],tri[(k+1)%3],tri[(k+2)%3]; p=half(x,y)
            if n==1: new+=[[x,p,z],[p,y,z]]; continue
            q=half(y,z)
            if n==2: new+=[[p,y,q],[x,p,q],[x,q,z]]; continue
            r=half(z,x); new+=[[x,p,r],[y,q,p],[z,r,q],[p,q,r]]
        e=np.array(list(mid)); a=dict(v=np.vstack([v,(v[e[:,0]]+v[e[:,1]])/2]),n=np.vstack([a['n'],a['n'][e[:,0]]+a['n'][e[:,1]]]),t=np.array(new),m=np.r_[a['m'],a['m'][e[:,0]]],ao=np.r_[a['ao'],a['ao'][e[:,0]]])
TOP=89.8   # where the femoral artery begins in the model, under the inguinal ligament: above it the nerves are in the pelvis
def trunk(a,top=TOP):
    """The main piece of a nerve, without the roots in the pelvis nor, of the saphenous, the pieces in the leg, cut level at the top."""
    first,w=weld(a); s=shells(w,len(first)); ids,c=np.unique(s,return_counts=True); y=a['v'][:,1]
    if len(ids)>1: a['t']=a['t'][s==max(ids,key=lambda i:np.ptp(y[a['t'][s==i]].clip(38.6,top)))]
    v,n,new=a['v'].tolist(),a['n'].tolist(),[]; m,ao=a['m'].tolist(),a['ao'].tolist(); mid={}
    def at(i,j):
        e=(min(i,j),max(i,j))
        if e not in mid:
            i,j=e; f=(top-v[i][1])/(v[j][1]-v[i][1]); mid[e]=len(v); v.append([v[i][q]+(v[j][q]-v[i][q])*f for q in range(3)]); n.append(n[i]); m.append(m[i]); ao.append(ao[i])
        return mid[e]
    for t in a['t'].tolist():
        up=[v[i][1]>top for i in t]
        if not any(up): new.append(t)
        elif sum(up)==2: k=up.index(False); x,p,q=t[k],t[(k+1)%3],t[(k+2)%3]; new.append([x,at(x,p),at(x,q)])
        elif sum(up)==1: k=up.index(True); x,p,q=t[k],t[(k+1)%3],t[(k+2)%3]; e,f=at(p,x),at(q,x); new+=[[e,p,q],[e,q,f]]
    return dict(v=np.array(v),n=np.array(n),m=np.array(m,np.uint8),ao=np.array(ao,np.uint8),t=np.array(new))
# ---- three nerves that the source model has out of place
# Middle of each at a height, from the sources: the sciatic between the greater trochanter and the tuberosity, then on the adductor magnus, in front of the
# long head of the biceps (Gray 960, StatPearls NBK482431); the femoral, lateral to the artery (Gray 627, NBK482225); the saphenous, lateral to it in the
# femoral triangle, in front of it in the adductor canal and then medial (Gray 956, NBK541045). Out of these heights they keep the course of the model.
COURSE={'sciatic-nerve':((89.6,60.),[(88,-5.60,-5.30),(87,-6.30,-5.80),(86,-7.10,-6.00),(85,-7.70,-6.20),(84,-8.00,-6.20),(83,-8.20,-5.45),(82,-8.30,-4.80),(81,-8.30,-4.50),(80,-8.20,-4.30),(79,-8.07,-3.89),(78,-7.90,-3.40),(77,-7.60,-2.93),(76,-7.30,-2.60),(75,-7.07,-2.41),(74,-6.90,-2.35),(73,-6.80,-2.44),(72,-6.70,-2.55),(71,-6.63,-2.60),(70,-6.60,-2.65),(69,-6.65,-2.75),(68,-6.70,-2.85),(67,-6.78,-2.94),(66,-6.85,-3.05),(65,-6.92,-3.15),(64,-6.95,-3.20),(63,-7.01,-3.29),(62,-7.15,-3.45)]),
 'femoral-nerve':((87.5,66.),[(85,-6.75,4.40),(84,-7.00,4.40),(83,-7.34,4.26),(82,-7.65,4.00),(81,-7.88,3.68),(80,-8.00,3.40),(79,-7.98,3.28),(78,-7.95,3.20),(77,-7.89,3.13),(76,-7.80,3.10),(75,-7.71,3.13),(74,-7.60,3.20),(73,-7.48,3.30),(72,-7.35,3.40),(71,-7.18,3.45),(70,-7.00,3.45),(69,-6.84,3.49)]),
 'saphenous-nerve':((86.1,60.),[(85,-6.55,4.35),(84,-6.80,4.65),(83,-7.14,4.55),(82,-7.45,4.35),(81,-7.68,3.97),(80,-7.80,3.60),(79,-7.77,3.45),(78,-7.70,3.35),(77,-7.60,3.25),(76,-7.50,3.20),(75,-7.43,3.23),(74,-7.35,3.30),(73,-7.24,3.40),(72,-7.10,3.50),(71,-6.95,3.55),(70,-6.75,3.65),(69,-6.53,3.41),(68,-6.37,3.33),(67,-6.20,3.32),(66,-5.97,3.34),(65,-5.66,3.33),(64,-5.27,3.22),(63,-4.92,2.78),(62,-4.70,2.18)])}
def middle(v,w,y):
    up=v[:,1]>y; T=w[(up[w].sum(1)%3)!=0]; q=[]; g=[]
    for k in range(3):
        a,b=T[:,k],T[:,(k+1)%3]; m=up[a]!=up[b]; f=((y-v[a[m],1])/(v[b[m],1]-v[a[m],1]))[:,None]; q.append(v[a[m]]+(v[b[m]]-v[a[m]])*f)
    q=np.vstack(q); return (q.min(0)+q.max(0))[[0,2]]/2
def move(a,slug):
    from scipy.interpolate import PchipInterpolator as curve
    a=refine(a); (top,low),pts=COURSE[slug]; first,w=weld(a); v=a['v'][first]; s=shells(w,len(first)); ids,c=np.unique(s,return_counts=True); W=w[s==ids[c.argmax()]]
    ys=np.arange(low,top+.05,.1); mid=np.array([middle(v,W,y+.0007) for y in ys]); k=np.ones(5)/5; mid[2:-2]=np.column_stack([np.convolve(mid[:,j],k,'valid') for j in(0,1)])
    q=np.array([(low,*mid[0])]+[p for p in pts[::-1]]+[(top,*mid[-1])]); goal=np.column_stack([curve(q[:,0],q[:,j])(ys) for j in(1,2)]); d=goal-mid; d[0]=d[-1]=0
    shift=lambda y:np.column_stack([np.interp(y,ys,d[:,0],left=0,right=0),np.interp(y,ys,d[:,1],left=0,right=0)])
    _,at=np.unique(np.round(a['v']/STEP).astype(int),axis=0,return_inverse=True); at=at.reshape(-1); sh=np.zeros((len(first),2)); info=[]
    for i in ids:
        own=np.unique(w[s==i]); y=v[own,1]
        sh[own]=shift(y)
    a['v'][:,[0,2]]+=sh[at]; print(f'   {slug}: moved up to {np.hypot(*d.T).max()*10:.0f} mm between {low} and {top} cm; mean {np.hypot(*d.T).mean()*10:.0f}')
    first,w=weld(a); b=dict(v=a['v'][first].astype(np.float32),t=w.astype(np.uint32),m=a['m'][first][w[:,0]],edge=9.,err=.004,target=16,iters=0,smooth=0); pack.run([b],'tools/meshprep','work/thigh'); return dict(v=b['v'].astype(float),n=b['n'].astype(float),t=b['t'].astype(np.int64),m=b['m'].copy(),ao=np.full(len(b['v']),252,np.uint8))

def thicken(a,h=.05):
    """The septa are sheets without thickness: they get a millimetre, half on each side."""
    first,w=weld(a); v=a['v'][first]; w=w[(w[:,0]!=w[:,1])&(w[:,1]!=w[:,2])&(w[:,2]!=w[:,0])].copy()
    while True:   # where the sheet folds onto itself, no edge may be left with more than two triangles
        E=np.sort(np.vstack([w[:,[0,1]],w[:,[1,2]],w[:,[2,0]]]),1); _,i,c=np.unique(E,axis=0,return_inverse=True,return_counts=True); bad=(c[i.reshape(-1)]>2).reshape(3,-1).sum(0)
        if not bad.any(): break
        size=np.linalg.norm(np.cross(v[w[:,1]]-v[w[:,0]],v[w[:,2]]-v[w[:,0]]),axis=1); w=np.delete(w,np.lexsort((size,-bad))[0],0)
    by={}
    for i,t in enumerate(w):
        for k in range(3): by.setdefault(frozenset((t[k],t[(k+1)%3])),[]).append(i)
    seen=np.zeros(len(w),bool); turned=0
    for s in range(len(w)):
        if seen[s]: continue
        seen[s]=True; todo=[s]
        while todo:
            i=todo.pop()
            for k in range(3):
                x,y=w[i][k],w[i][(k+1)%3]
                for j in by[frozenset((x,y))]:
                    if seen[j]: continue
                    if any(w[j][q]==x and w[j][(q+1)%3]==y for q in range(3)): w[j]=w[j][::-1]; turned+=1
                    seen[j]=True; todo.append(j)
    f=np.cross(v[w[:,1]]-v[w[:,0]],v[w[:,2]]-v[w[:,0]]); n=np.zeros_like(v); [np.add.at(n,w[:,k],f) for k in range(3)]; n/=np.maximum(1e-12,np.linalg.norm(n,axis=1,keepdims=True)); k=len(v); m=a['m'][0]
    out=dict(v=np.vstack([v+n*h,v-n*h]),n=np.vstack([n,-n]),t=np.vstack([w,w[:,::-1]+k]),m=np.full(2*k,m,np.uint8),ao=np.full(2*k,252,np.uint8))
    count={}
    for t in w:
        for q in range(3): e=(t[q],t[(q+1)%3]); count[frozenset(e)]=count.get(frozenset(e),0)+1
    for t in w:
        for q in range(3):
            x,y=t[q],t[(q+1)%3]
            if count[frozenset((x,y))]!=1: continue
            c=np.array([v[x]+n[x]*h,v[y]+n[y]*h,v[y]-n[y]*h,v[x]-n[x]*h]); g=np.cross(c[3]-c[0],c[1]-c[0]); g/=max(1e-12,np.linalg.norm(g)); out=join(out,c,np.tile(g,(4,1)),[(0,3,2),(0,2,1)],m)
    return out,turned
def order(t):
    """Vertices numbered as they are first used, which the index code needs."""
    f=t.reshape(-1); u,i=np.unique(f,return_index=True); o=u[np.argsort(i)]; r=np.zeros(int(f.max())+1,np.uint32); r[o]=np.arange(len(o)); return r[f].reshape(-1,3),o

H=.025; LO=np.array([-22.,-14.]); N=(920,920)
def inside(a,y):
    v,t=a['v'],a['t'].astype(int); up=v[:,1]>y; T=t[(up[t].sum(1)%3)!=0]; W=np.zeros((N[1],N[0]+1),np.int32)
    if not len(T): return None
    s=np.zeros((len(T),2,2))
    for k in range(3):
        i,j=T[:,k],T[:,(k+1)%3]; m=up[i]!=up[j]; f=((y-v[i[m],1])/(v[j[m],1]-v[i[m],1]))[:,None]; p=(v[i[m]]+(v[j[m]]-v[i[m]])*f)[:,[0,2]]; g=up[i[m]].astype(int); s[np.nonzero(m)[0],1-g]=p
    for (x0,z0),(x1,z1) in s:
        if z0==z1: continue
        q=1 if z1>z0 else -1; a0,b0=min(z0,z1),max(z0,z1); r=np.arange(max(0,int(np.ceil((a0-LO[1])/H-.5))),min(N[1],int(np.ceil((b0-LO[1])/H-.5)))); x=x0+(x1-x0)*(LO[1]+(r+.5)*H-z0)/(z1-z0); W[r,np.clip(np.ceil((x-LO[0])/H-.5).astype(int),0,N[0])]+=q
    return np.cumsum(W,1)[:,:N[0]]!=0
def fields(front,back,ys,h=.05,lo=(-20.,-12.),n=(420,380)):
    """Signed distance to the muscles of two groups, at each height. Where they run into each other, the section shows the smaller ones, those behind."""
    i=np.round((np.arange(n[1])+.5)*h/H+(lo[1]-LO[1])/H-.5).astype(int); j=np.round((np.arange(n[0])+.5)*h/H+(lo[0]-LO[0])/H-.5).astype(int); out=np.full((2,len(ys),n[1],n[0]),9.)
    for k,y in enumerate(ys):
        F,B=(sum([r[np.ix_(i,j)] for s in g if (r:=inside(BELLY[s],y+.0013)) is not None],np.zeros((n[1],n[0]),bool)) for g in(front,back)); F=F&~B
        for q,m in enumerate((F,B)):
            if m.any(): out[q,k]=(edt(~m)-edt(m))*h
    return out
def slide(a,front,back):
    """Takes a septum that the source model has running through the muscles to the interval between the two groups that it separates; where it is clear of them it stays."""
    first,w=weld(a); a=refine(dict(v=a['v'][first],n=a['n'][first],t=w,m=a['m'][first],ao=a['ao'][first]),.25); v=a['v']; h=.05; lo=np.array([-20.,-12.]); ys=np.arange(v[:,1].min()-.5,v[:,1].max()+1,.5)
    A,B=fields(front,back,ys); F=gaussian_filter(A-B,(.7,1,1)); gz,gx=np.gradient(F,h,axis=(1,2)); p=v[:,[0,2]].copy()
    at=lambda f,p:map_coordinates(f,[(v[:,1]-ys[0])/.5,(p[:,1]-lo[1])/h-.5,(p[:,0]-lo[0])/h-.5],order=1,mode='nearest')
    depth=np.maximum(-at(A,p),-at(B,p)); far=cKDTree(v[depth>.08]).query(v)[0]; keep=np.clip((1.4-far)/.6,0,1)[:,None]; t=a['t']; E=np.unique(np.sort(np.vstack([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]),1),axis=0); d=0
    for smooth in(3,2,1):
        for _ in range(60): g=np.column_stack([at(gx,p),at(gz,p)]); s=at(F,p)/np.maximum(.3,(g**2).sum(1)); p-=np.clip(s,-.06,.06)[:,None]*g
        d=(p-v[:,[0,2]])*keep
        for _ in range(smooth):
            q=np.zeros_like(d); c=np.zeros(len(v)); [(np.add.at(q,E[:,i],d[E[:,1-i]]),np.add.at(c,E[:,i],1)) for i in(0,1)]; d=(d+q/np.maximum(c,1)[:,None])/2
        p=v[:,[0,2]]+d
    # what the way to the bone has folded, most of it within the bone, is left out
    f=lambda x:np.cross(x[t[:,1]]-x[t[:,0]],x[t[:,2]]-x[t[:,0]]); o=f(v); u=v.copy(); u[:,[0,2]]+=d; t=t[np.einsum('ij,ij->i',o,f(u))>.05*(o**2).sum(1)]; g=shells(t,len(v)); i,c=np.unique(g,return_counts=True); a['t']=t[np.isin(g,i[c>60])]
    v[:,[0,2]]+=d; l=np.hypot(*d.T); after=np.maximum(-at(A,v[:,[0,2]]),-at(B,v[:,[0,2]])); print(f'   moved {np.mean(l>.1)*100:.0f}% of it, up to {l.max()*10:.0f} mm; deeper than 1 mm in a muscle: {np.mean(depth>.1)*100:.0f}% before, {np.mean(after>.1)*100:.0f}% after')
    first,w=weld(a); b=dict(v=v[first].astype(np.float32),t=w.astype(np.uint32),m=a['m'][first][w[:,0]],edge=9.,err=.02,target=16,iters=0,smooth=0); pack.run([b],'tools/meshprep','work/thigh'); return dict(v=b['v'].astype(float),n=b['n'].astype(float),t=b['t'].astype(np.int64),m=b['m'].copy(),ao=np.full(len(b['v']),252,np.uint8))
def turn(a):
    """The perforating arteries go round the front of the femur in the source model: each is taken to the other side of the line from its root to the middle
    of the bone, at the same distance from the bone, so that it passes behind, close to the linea aspera (Gray 631)."""
    a=refine(a,.25); first,w=weld(a); s=shells(w,len(first)); at=weld(a)[1]; ids=np.unique(s); v=a['v']; FEM=take('femur')[0]; ang=np.linspace(-np.pi,np.pi,361)
    for i in ids:
        own=np.unique(a['t'][s==i]); 
        if len(own)<12: continue
        q=v[own]; y=np.median(q[:,1]); m=inside(FEM,y+.0013); zz,xx=np.nonzero(m); X=LO[0]+(xx+.5)*H; Z=LO[1]+(zz+.5)*H; c=np.array([X.mean(),Z.mean()])
        R=np.array([max((r for r in np.arange(.2,4.5,.02) if m[int((c[1]+r*np.sin(f)-LO[1])/H),int((c[0]+r*np.cos(f)-LO[0])/H)]),default=.2) for f in ang]); R=np.convolve(np.r_[R[-6:-1],R,R[1:6]],np.ones(11)/11,'valid')
        e=q[:,[0,2]]-c; f=np.arctan2(e[:,1],e[:,0]); rho=np.hypot(*e.T); f0=f[q[:,0]>q[:,0].max()-.15].mean(); g=2*f0-f; g=(g+np.pi)%(2*np.pi)-np.pi; r=np.interp(g,ang,R)+np.maximum(rho-np.interp(f,ang,R),.05)
        k=np.clip(abs(f-f0)/.35,0,1); k=k*k*(3-2*k); r=rho*(1-k)+r*k; v[own,0]=c[0]+r*np.cos(g); v[own,2]=c[1]+r*np.sin(g); print(f'   perforating at {y:.1f} cm: root at {np.degrees(f0):.0f} degrees, reach {np.degrees(np.ptp(f)):.0f}')
    a['t']=a['t'][:,::-1].copy(); first,w=weld(a); x=a['v'][first]; n=np.zeros_like(x); f=np.cross(x[w[:,1]]-x[w[:,0]],x[w[:,2]]-x[w[:,0]]); [np.add.at(n,w[:,k],f) for k in range(3)]; n/=np.maximum(1e-12,np.linalg.norm(n,axis=1,keepdims=True)); return dict(v=x,n=n,t=w,m=a['m'][first],ao=a['ao'][first])

MEDIAL=['pectineus-muscle','adductor-longus','adductor-brevis','adductor-magnus','adductor-minimus','gracilis-muscle']
BELLY={s:take(s)[0] for s,g,_,_ in P if g in SURFACE}
parts=[]
for slug,group,outer,off in P:
    a,row=take(slug); note=''
    if group=='nerves': a=trunk(a)
    if slug in COURSE: a=move(a,slug)
    if slug=='perforating-femoral-arteries': a=turn(a)
    if slug=='lateral-femoral-intermuscular-septum': a=slide(a,['vastus-lateralis-muscle','vastus-intermedius-muscle'],['long-head-of-biceps-femoris','short-head-of-biceps-femoris'])
    if slug=='medial-femoral-intermuscular-septum': a=slide(a,['vastus-medialis-muscle','rectus-femoris-muscle','sartorius-muscle'],MEDIAL)
    if group=='septa': a,k=thicken(a); note=f'1 mm thick, {k} triangles turned'
    else: a,k=close(a); note=f'{k} lids' if k else ''
    if group in SURFACE: a['m']=np.where(a['m']==MAT['muscle'],SURFACE[group],a['m']).astype(np.uint8)
    if slug=='perforating-femoral-arteries': a['m']=np.full(len(a['m']),MAT['artery-scheme'],np.uint8)
    for a in split(a) if slug in('femoral-artery','deep-femoral-artery') else [a]:
        # the first triangle tells what the section is painted with
        belly=SURFACE.get(group,MAT['bone'] if group=='bones' else a['m'][0]); i=np.nonzero(a['m'][a['t'][:,0]]==belly)[0][0]; a['t']=a['t'].copy(); a['t'][[0,i]]=a['t'][[i,0]]
        a['t'],o=order(a['t']); a.update({k:a[k][o] for k in('v','n','m','ao')})
        # drawn as a scheme but for the first vertex: a nerve has no colour of its own for the section of a scheme
        if slug in COURSE: a['m']=np.r_[a['m'][:1],np.full(len(a['m'])-1,MAT['nerve-scheme'],np.uint8)]
        parts.append(dict(a,slug=slug,group=group,outer=outer,off=off,row=row)); print(f"{slug:42s} tri {len(a['t']):5d} {note}")

# ---- closed?
for a in parts:
    first,w=weld(a); E=np.sort(np.vstack([w[:,[0,1]],w[:,[1,2]],w[:,[2,0]]]),1); E=E[E[:,0]!=E[:,1]]; _,c=np.unique(E,axis=0,return_counts=True); a['open']=int((c%2).sum()); v=a['v'][first]; a['vol']=abs(np.einsum('ij,ij->i',v[w[:,0]],np.cross(v[w[:,1]],v[w[:,2]])).sum()/6)
print('open edges',{a['slug']:a['open'] for a in parts if a['open']} or 'none')

# ---- where two meshes run into each other the section belongs to one of them: bones, arteries, nerves, membrane and septa, muscles; within a class, the smaller one
CLASS={'bones':0,'arteries':1,'nerves':2,'septa':3}; first=sorted(range(len(parts)),key=lambda i:(CLASS.get(parts[i]['group'],4),parts[i]['vol'])); area={}
for y in np.arange(35,100,.4):
    R={i:m for i in range(len(parts)) if (m:=inside(parts[i],y+.0013)) is not None}; ks=[i for i in first if i in R]
    for a,i in enumerate(ks):
        for j in ks[a+1:]:
            s=float((R[i]&R[j]).sum()*H*H)
            if s>.002: area[i,j]=max(area.get((i,j),0),s)
level={}   # the face of the one that wins stands some steps before the other, enough to cover the edge of its wall
for i in reversed(first): level[i]=1+max((level[j] for k,j in area if k==i),default=-1)
for i,a in enumerate(parts): a['level']=level[i]
print('levels',max(level.values())+1,[(a['slug'],a['level']) for a in parts]); print('largest overlaps, cm2:',[(parts[i]['slug'],'over',parts[j]['slug'],round(s,2)) for (i,j),s in sorted(area.items(),key=lambda x:-x[1])[:8]])

# ---- the phones get the same pieces: the whole layer is lighter than most of the body's
for f in('thigh-in.bin','thigh-in.lo.bin'): info,meta=pack.pack_layer(parts,f'{OUT}/{f}')
keep=[i for i,l in enumerate(LAY) if l!='thigh-in']; assert keep==list(range(len(keep))); n=len(keep); lod=dict(origin=[round(x,4) for x in info['origin']],verts=info['verts'],indices=info['indices'],bytes=info['bytes'])
MAN['layers']=MAN['layers'][:n]+[dict(id='thigh-in',hi=lod,lo=lod)]; MAN['parts']=[p for p in MAN['parts'] if p[2]<n]; r=lambda z:[round(float(x),2) for x in z]; T=parts[0]['v'][:,1]
for a,x in zip(parts,meta):
    # sideways, the box is that of the thigh alone: what goes on up to the pelvis would shift it
    v=a['v']; h=v[(v[:,1]>=T.min())&(v[:,1]<=T.max())]; lo,hi=h.min(0),h.max(0); lo[1],hi[1]=v[:,1].min(),v[:,1].max()
    MAN['parts'].append([a['slug'],'R',n,x,x,r(lo),r(hi),list(a['off']),a['row'][8],a['row'][9],'99999999' if a['outer'] else '00000000',2,a['level']])
json.dump(MAN,open(f'{OUT}/manifest.json','w'),ensure_ascii=False,separators=(',',':')); print('pieces',len(parts),'triangles',info['indices']//3,'KB',round(info['bytes']/1024),'manifest KB',round(os.path.getsize(f'{OUT}/manifest.json')/1024))
