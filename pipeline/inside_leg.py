"""Packs the right leg into a layer of its own, cut open while it is explored from within, and adds it to the manifest.
Everything comes from the layers of the body already published, so the original files are not needed.
Run after inside_brain.py and rename_capsule.py: tools/venv/bin/python tools/inside_leg.py <project>/public/models [offsets]"""
import sys,json,gzip,struct,os,numpy as np; sys.path.insert(0,'tools'); import pack; from layers import MAT
OUT=sys.argv[1]; STEP=pack.STEP; MAN=json.load(open(f'{OUT}/manifest.json')); LAY=[l['id'] for l in MAN['layers']]
SURFACE={'anterior':81,'lateral':82,'superficial':83,'deep':84}   # order of src/viewer/materials.ts: muscle of each compartment
# piece: structure, group, whether it is seen from outside in the whole leg, shift when the leg is taken apart
P=[('tibia','bones',1,(0,0,0)),('fibula','bones',1,(-1.6,0,-.4)),
 ('anterior-tibial-artery','arteries',0,(-1.1,0,1.5)),('posterior-tibial-artery','arteries',0,(.9,0,-3.9)),('fibular-artery','arteries',0,(-1.5,0,-1.9)),
 ('tibial-nerve','nerves',0,(0,0,-4.0)),('deep-fibular-nerve','nerves',0,(-1.6,0,1.2)),('superficial-fibular-nerve','nerves',0,(-4.7,0,.5)),
 ('interosseous-membrane-of-leg','septa',0,(-.8,0,-.1)),('anterior-intermuscular-septum-of-leg','septa',0,(-4.1,0,1.1)),('posterior-intermuscular-septum-of-leg','septa',0,(-4.1,0,-2.6)),('transverse-intermuscular-septum-of-leg','septa',0,(0,0,-4.9)),
 ('tibialis-anterior-muscle','anterior',1,(-1.2,0,3.4)),('extensor-digitorum-longus','anterior',1,(-3.9,0,2.8)),('extensor-hallucis-longus','anterior',0,(-2.4,0,2.3)),('fibularis-tertius-muscle','anterior',1,(-4.5,0,2.8)),
 ('fibularis-longus-muscle','lateral',1,(-6.4,0,-.6)),('fibularis-brevis-muscle','lateral',1,(-4.5,0,-.6)),
 ('lateral-head-of-gastrocnemius','superficial',1,(-2.4,0,-9.6)),('medial-head-of-gastrocnemius','superficial',1,(2.4,0,-9.6)),('soleus-muscle','superficial',1,(0,0,-6.6)),('plantaris-muscle','superficial',0,(1.4,0,-8.1)),
 ('popliteus-muscle','deep',0,(.6,0,-2.2)),('tibialis-posterior-muscle','deep',0,(-.3,0,-1.9)),('flexor-digitorum-longus','deep',0,(1.9,0,-2.4)),('flexor-hallucis-longus','deep',0,(-2.0,0,-3.0))]
if sys.argv[2:]==['offsets']:
    off={s:list(o) for s,_,_,o in P}; n=LAY.index('leg-in')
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
# ---- two arteries that the source model has out of place
# Middle of each at a height, from the sources: the anterior tibial on the interosseous membrane, medial to the deep fibular nerve, and in the lower third
# on the tibia (Gray 635); the fibular along the medial side of the fibula, between the tibialis posterior and the flexor hallucis longus or within the
# latter (Gray 638, StatPearls NBK538280). Out of these heights both keep the course of the model. Within some millimetres of each point, the one that enters its neighbours least.
COURSE={'anterior-tibial-artery':((37.2,12.2),[(36,-10.32,-3.05),(35,-10.28,-2.96),(34,-10.25,-2.91),(32,-10.22,-2.76),(30,-10.07,-2.62),(28,-9.97,-2.69),(26,-9.81,-2.80),(24,-9.52,-2.96),(22,-9.32,-3.07),(20,-9.25,-3.20),(18,-9.19,-3.36),(16,-9.22,-3.22),(14,-9.02,-2.78),(13,-8.84,-2.45)]),
 'fibular-artery':((36.3,12.3),[(35,-10.19,-5.08),(34,-10.22,-4.95),(33,-10.22,-4.94),(32,-10.18,-4.91),(30,-10.18,-4.50),(28,-10.16,-4.30),(26,-10.12,-4.15),(24,-9.98,-4.22),(22,-9.68,-4.43),(20,-9.56,-4.54),(18,-9.45,-4.62),(16,-9.44,-4.83),(15,-9.50,-5.20),(14,-9.52,-5.55),(13,-9.42,-6.10)])}
def middle(v,w,y):
    up=v[:,1]>y; T=w[(up[w].sum(1)%3)!=0]; q=[]; g=[]
    for k in range(3):
        a,b=T[:,k],T[:,(k+1)%3]; m=up[a]!=up[b]; f=((y-v[a[m],1])/(v[b[m],1]-v[a[m],1]))[:,None]; q.append(v[a[m]]+(v[b[m]]-v[a[m]])*f)
    q=np.vstack(q); return (q.min(0)+q.max(0))[[0,2]]/2
def move(a,slug):
    from scipy.interpolate import PchipInterpolator as curve
    a=refine(a); (top,low),pts=COURSE[slug]; first,w=weld(a); v=a['v'][first]; s=shells(w,len(first)); ids,c=np.unique(s,return_counts=True); trunk=ids[c.argmax()]; W=w[s==trunk]
    ys=np.arange(low,top+.05,.1); mid=np.array([middle(v,W,y+.0007) for y in ys]); k=np.ones(5)/5; mid[2:-2]=np.column_stack([np.convolve(mid[:,j],k,'valid') for j in(0,1)])
    q=np.array([(low,*mid[0])]+[p for p in pts[::-1]]+[(top,*mid[-1])]); goal=np.column_stack([curve(q[:,0],q[:,j])(ys) for j in(1,2)]); d=goal-mid; d[0]=d[-1]=0
    shift=lambda y:np.column_stack([np.interp(y,ys,d[:,0],left=0,right=0),np.interp(y,ys,d[:,1],left=0,right=0)])
    _,at=np.unique(np.round(a['v']/STEP).astype(int),axis=0,return_inverse=True); at=at.reshape(-1); sh=np.zeros((len(first),2)); info=[]
    for i in ids:
        own=np.unique(w[s==i]); y=v[own,1]
        if i==trunk or y.max()<low+3: sh[own]=shift(y)
        # the branch for the fibular muscles keeps its course behind the fibula; only its root follows the trunk
        else: r=y.max(); sh[own]=shift(np.array([r]))*np.clip((y-(r-.8))/.8,0,1)[:,None]
    a['v'][:,[0,2]]+=sh[at]; print(f'   {slug}: moved up to {np.hypot(*d.T).max()*10:.0f} mm between {low} and {top} cm; mean {np.hypot(*d.T).mean()*10:.0f}')
    first,w=weld(a); b=dict(v=a['v'][first].astype(np.float32),t=w.astype(np.uint32),m=a['m'][first][w[:,0]],edge=9.,err=.004,target=16,iters=0,smooth=0); pack.run([b],'tools/meshprep','work/leg'); return dict(v=b['v'].astype(float),n=b['n'].astype(float),t=b['t'].astype(np.int64),m=b['m'].copy(),ao=np.full(len(b['v']),252,np.uint8))

def thicken(a,h=.05):
    """The septa are sheets without thickness: they get a millimetre, half on each side."""
    first,w=weld(a); v=a['v'][first]; w=w[(w[:,0]!=w[:,1])&(w[:,1]!=w[:,2])&(w[:,2]!=w[:,0])].copy(); by={}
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

parts=[]
for slug,group,outer,off in P:
    a,row=take(slug); note=''
    if slug in COURSE: a=move(a,slug)
    if group=='septa' and slug!='interosseous-membrane-of-leg': a,k=thicken(a); note=f'1 mm thick, {k} triangles turned'
    else: a,k=close(a); note=f'{k} lids' if k else ''
    if group in SURFACE: a['m']=np.where(a['m']==MAT['muscle'],SURFACE[group],a['m']).astype(np.uint8)
    if slug in COURSE: a['m']=np.full(len(a['m']),MAT['artery-scheme'],np.uint8)
    for a in split(a) if group=='arteries' else [a]:
        # the first triangle tells what the section is painted with
        belly=SURFACE.get(group,MAT['bone'] if group=='bones' else a['m'][0]); i=np.nonzero(a['m'][a['t'][:,0]]==belly)[0][0]; a['t']=a['t'].copy(); a['t'][[0,i]]=a['t'][[i,0]]
        a['t'],o=order(a['t']); a.update({k:a[k][o] for k in('v','n','m','ao')}); parts.append(dict(a,slug=slug,group=group,outer=outer,off=off,row=row)); print(f"{slug:42s} tri {len(a['t']):5d} {note}")

# ---- closed?
for a in parts:
    first,w=weld(a); E=np.sort(np.vstack([w[:,[0,1]],w[:,[1,2]],w[:,[2,0]]]),1); E=E[E[:,0]!=E[:,1]]; _,c=np.unique(E,axis=0,return_counts=True); a['open']=int((c%2).sum()); v=a['v'][first]; a['vol']=abs(np.einsum('ij,ij->i',v[w[:,0]],np.cross(v[w[:,1]],v[w[:,2]])).sum()/6)
print('open edges',{a['slug']:a['open'] for a in parts if a['open']} or 'none')

# ---- where two meshes run into each other the section belongs to one of them: bones, arteries, nerves, membrane and septa, muscles; within a class, the smaller one
H=.025; LO=np.array([-15.,-12.]); N=(520,680)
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
CLASS={'bones':0,'arteries':1,'nerves':2,'septa':3}; first=sorted(range(len(parts)),key=lambda i:(CLASS.get(parts[i]['group'],4),parts[i]['vol'])); area={}
for y in np.arange(1.2,43.3,.4):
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
for f in('leg-in.bin','leg-in.lo.bin'): info,meta=pack.pack_layer(parts,f'{OUT}/{f}')
keep=[i for i,l in enumerate(LAY) if l!='leg-in']; assert keep==list(range(len(keep))); n=len(keep); lod=dict(origin=[round(x,4) for x in info['origin']],verts=info['verts'],indices=info['indices'],bytes=info['bytes'])
MAN['layers']=MAN['layers'][:n]+[dict(id='leg-in',hi=lod,lo=lod)]; MAN['parts']=[p for p in MAN['parts'] if p[2]<n]; r=lambda z:[round(float(x),2) for x in z]; T=parts[0]['v'][:,1]
for a,x in zip(parts,meta):
    # sideways, the box is that of the leg alone: the tendons that go on into the foot would shift it
    v=a['v']; h=v[(v[:,1]>=T.min())&(v[:,1]<=T.max())]; lo,hi=h.min(0),h.max(0); lo[1],hi[1]=v[:,1].min(),v[:,1].max()
    MAN['parts'].append([a['slug'],'R',n,x,x,r(lo),r(hi),list(a['off']),a['row'][8],a['row'][9],'99999999' if a['outer'] else '00000000',2,a['level']])
json.dump(MAN,open(f'{OUT}/manifest.json','w'),ensure_ascii=False,separators=(',',':')); print('pieces',len(parts),'triangles',info['indices']//3,'KB',round(info['bytes']/1024),'manifest KB',round(os.path.getsize(f'{OUT}/manifest.json')/1024))
