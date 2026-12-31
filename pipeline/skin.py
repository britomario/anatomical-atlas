"""Skin: one continuous surface from the original patches, cut back into the official regions.

The simplified patches used for the other layers lose their common borders, so the skin starts again from the
source: outer sheet only, right side mirrored, identical borders merged, holes filled, rounded by curved subdivision.
"""
import sys,json,pickle,collections; sys.path.insert(0,'tools')
import numpy as np, scene, layers
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
S=json.load(open('work/structures.json')); F='Regions_of_human_body100'; LIFT=.1
want=collections.defaultdict(list)
for i,e in S.items():
    if e['layer']=='skin':
        for f,m,side in e['meshes']: assert f==F; want[m].append((i,side))
def patch(loop,V):
    """Smallest-area triangulation of one closed contour without needless slivers, walked in reverse."""
    p=V[loop]; n=len(p); W=np.zeros((n,n)); K=np.zeros((n,n),int); size=((p-np.roll(p,1,0))**2).sum(1).mean()
    for gap in range(2,n):
        for i in range(n-gap):
            j=i+gap; k=np.arange(i+1,j); a=np.linalg.norm(np.cross(p[k]-p[i],p[j]-p[i]),axis=1); r=(((p[k]-p[i])**2).sum(1)+((p[k]-p[j])**2).sum(1)+((p[j]-p[i])**2).sum())/(a+1e-6); w=W[i,k]+W[k,j]+a+.01*size*r; q=w.argmin(); W[i,j]=w[q]; K[i,j]=k[q]
    out=[]; st=[(0,n-1)]
    while st:
        i,j=st.pop()
        if j-i<2: continue
        k=K[i,j]; out.append((loop[j],loop[k],loop[i])); st+=[(i,k),(k,j)]
    return out
def triangles(o,v):
    """Polygons of the source cut along their best diagonals; a plain fan turns concave ones inside out."""
    idx=np.asarray(o.geo.get('PolygonVertexIndex').props[0],np.int64); out=[]; at=0
    for e in np.where(idx<0)[0]: q=idx[at:e+1].copy(); q[-1]=-q[-1]-1; at=e+1; out+=[(z,y,x) for x,y,z in patch(q,v)] if len(q)>3 else [tuple(q)]
    return np.array(out)
P=[]
for o in scene.load(f'raw/zanatomy-fbx/{F}.fbx'):
    if o.name not in want or o.geo is None: continue
    v,plain=scene.mesh(o); t=triangles(o,v); t=t[:,::-1] if np.linalg.det((o.world@o.geom_m)[:3,:3])<0 else t; assert len(t)==len(plain)
    for i,side in want[o.name]:
        if side!='R': continue
        # a thickened patch lists its outer sheet first; the materials that should tell the sheets apart are swapped in places
        h=len(v)//2; g=np.linalg.norm(v[h:2*h]-v[:h],axis=1); thick=len(v)%2==0 and abs(g.mean()-.3)<.01 and np.ptp(g)<.01
        q=t[(t<h).all(1)] if thick else t; P.append((i,'R',v,q)); P.append((i,'L',v*[-1,1,1],q[:,[0,2,1]]))
base=np.cumsum([0]+[len(p[2]) for p in P]); V=np.vstack([p[2] for p in P]); T=np.vstack([p[3].astype(int)+b for p,b in zip(P,base)]); O=np.concatenate([np.full(len(p[3]),k) for k,p in enumerate(P)])
name=lambda k:S[P[k][0]]['en']
def compact(V,T): u,inv=np.unique(T,return_inverse=True); return V[u],inv.reshape(-1,3)
V,T=compact(V,T); V=V.copy(); V[np.abs(V[:,0])<.05,0]=0
pr=cKDTree(V).query_pairs(.006,output_type='ndarray'); n,lab=connected_components(coo_matrix((np.ones(len(pr)),(pr[:,0],pr[:,1])),shape=(len(V),)*2),directed=False)
C=np.zeros((n,3)); np.add.at(C,lab,V); V=C/np.bincount(lab)[:,None]; T=lab[T]; ok=(T[:,0]!=T[:,1])&(T[:,1]!=T[:,2])&(T[:,2]!=T[:,0]); T,O=T[ok],O[ok]
edges=lambda T:np.vstack([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]); key=lambda e:e[:,0].astype(np.int64)*(1<<32)+e[:,1]
# a patch that walks its shared borders in the same direction as its neighbours is inside out
for _ in range(2):
    e=edges(T); eo=np.tile(O,3); k=key(e); order=np.argsort(k,kind='stable'); ks,os=k[order],eo[order]; same=np.where(ks[1:]==ks[:-1])[0]; twice=collections.Counter(); [twice.update({os[j],os[j+1]}) for j in same if os[j]!=os[j+1]]
    rev=np.isin(key(e[:,::-1]),k); once=np.bincount(eo[~rev],minlength=len(P)); total={a:c for a,c in twice.items()}
    flip=[a for a in total if name(a).startswith('Perionyx')]
    if not flip or _: break
    m=np.isin(O,flip); T[m]=T[m][:,[0,2,1]]; print('turned',sorted({name(a) for a in flip}))
def holes():
    e=edges(T); eo=np.tile(O,3); op=~np.isin(key(e),key(e[:,::-1])); b,bo=e[op],eo[op]; nxt=collections.defaultdict(list)
    for k,(x,_) in enumerate(b): nxt[x].append(k)
    left=set(range(len(b))); out=[]
    while left:
        path=[]; at={}; cur=min(left)
        while cur is not None:
            x,y=b[cur]; left.discard(cur); at[x]=len(path); path.append(cur)
            if y in at:
                cut=path[at[y]:]; path=path[:at[y]]; out.append((b[cut][:,0],bo[cut])); [at.pop(b[q][0],None) for q in cut]
            c=[q for q in nxt[y] if q in left]; cur=c[0] if c else None
    return out
def band(a,b):
    """Joins two contours that face each other around a ring."""
    b=b[::-1]; d=np.linalg.norm(V[a][:,None]-V[b][None],axis=2); i,j=np.unravel_index(d.argmin(),d.shape); a=np.roll(a,-i); b=np.roll(b,-j); a=np.append(a,a[0]); b=np.append(b,b[0]); i=j=0; out=[]
    while i<len(a)-1 or j<len(b)-1:
        da=np.linalg.norm(V[a[i+1]]-V[b[j]]) if i<len(a)-1 else 1e9; db=np.linalg.norm(V[a[i]]-V[b[j+1]]) if j<len(b)-1 else 1e9
        if da<=db: out.append((a[i+1],a[i],b[j])); i+=1
        else: out.append((a[i],b[j],b[j+1])); j+=1
    return out
def zipped():
    """Slits left where one side of a border has more vertices than the other: matching vertices become one, the rest are added to the facing edge."""
    global T,O
    to=np.arange(len(V)); split=collections.defaultdict(list); busy=set()
    for l,_ in holes():
        if not 3<=len(l)<=8 or busy&set(l.tolist()): continue
        d=np.linalg.norm(V[l][:,None]-V[l][None],axis=2); a,b=np.unravel_index(d.argmax(),d.shape); a,b=min(a,b),max(a,b); one=l[a:b+1]; two=np.concatenate([l[b:],l[:a+1]])[::-1]
        along=lambda c:np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(V[c],axis=0),axis=1))]); t1,t2=along(one),along(two); wide=max(np.linalg.norm(V[x]-V[one[0]]-np.clip((V[x]-V[one[0]])@(V[one[-1]]-V[one[0]])/d[a,b]**2,0,1)*(V[one[-1]]-V[one[0]])) for x in l)
        if wide>.45*d[a,b] or wide>.6: continue
        busy|=set(l.tolist()); t1/=t1[-1]; t2/=t2[-1]; free=[*range(1,len(two)-1)]; rest=[]
        for i in range(1,len(one)-1):
            j=min(free,key=lambda j:abs(t2[j]-t1[i]),default=None)
            if j is not None and abs(t2[j]-t1[i])<.2: free.remove(j); m=(V[one[i]]+V[two[j]])/2; V[one[i]]=V[two[j]]=m; to[two[j]]=one[i]
            else: rest.append((one[i],t1[i],two,t2,-1))
        rest+=[(two[j],t2[j],one,t1,1) for j in free]
        for x,t,c,tc,way in rest:
            k=int(np.clip(np.searchsorted(tc,t)-1,0,len(c)-2)); u=(t-tc[k])/(tc[k+1]-tc[k]); V[x]=(V[x]+V[c[k]]*(1-u)+V[c[k+1]]*u)/2; split[(c[k],c[k+1]) if way>0 else (c[k+1],c[k])].append((u if way>0 else 1-u,x))
    e=edges(T); where={(x,y):k for k,(x,y) in enumerate(e.tolist()) if (x,y) in split}; n=len(T); drop=[]; add=[]; ao=[]
    cuts=collections.defaultdict(dict); [cuts[k%n].update({k//n:[x for _,x in sorted(split[q])]}) for q,k in where.items()]
    for f,c in cuts.items():
        ring=[]; [ring.extend([T[f][r],*c.get(r,[])]) for r in range(3)]; drop.append(f); g=patch(np.array(ring),V); add+=[(z,y,x) for x,y,z in g]; ao+=[O[f]]*len(g)
    keep=np.ones(n,bool); keep[drop]=False; T=np.vstack([T[keep],np.array(add,int).reshape(-1,3)]); O=np.concatenate([O[keep],np.array(ao,int)]); T=to[T]; ok=(T[:,0]!=T[:,1])&(T[:,1]!=T[:,2])&(T[:,2]!=T[:,0]); T,O=T[ok],O[ok]
    print('slits closed:',len(split),'edges split,',(to!=np.arange(len(V))).sum(),'vertices merged')
OPENINGS={'Orbital region','Nasal region'}; RINGS=[('Sole','Sole','foot'),('Posterior auricular groove','Auricular region','ear')]
print('contours',len(holes())); [zipped() for _ in range(4)]; H=holes(); fresh=[]; fo=[]; done=set(); eyes=[]
def main(bo): return collections.Counter(bo.tolist()).most_common(1)[0][0]
big=[k for k,(l,_) in enumerate(H) if len(l)>=20]
for owner,inner,where in RINGS:
    for s in 'RL':
        m=[k for k in big if P[main(H[k][1])][1]==s and where in S[P[main(H[k][1])][0]]['regions']]; a=next(k for k in m if {name(o) for o in H[k][1]}=={inner}); b=next(k for k in m if k!=a); t=band(H[a][0],H[b][0]); own=next(k for k,p in enumerate(P) if name(k)==owner and p[1]==s)
        fresh+=t; fo+=[own]*len(t); done|={a,b}
for k,(l,bo) in enumerate(H):
    names={name(o) for o in bo}
    if k in done or len(l)<3: continue
    if names<=OPENINGS and len(l)>9: eyes+=list(l) if names=={'Orbital region'} else []; continue
    t=patch(l,V); fresh+=t; fo+=[main(bo)]*len(t)
[print('  filled',len(l),V[l].mean(0).round(1),np.ptp(V[l],0).round(1),{name(o) for o in bo}) for k,(l,bo) in enumerate(H) if k not in done and V[l][:,0].mean()<.05]
T=np.vstack([T,np.array(fresh)]); O=np.concatenate([O,np.array(fo)]); print('contours',len(H),'filled with',len(fresh),'triangles; left open:',[(len(l),{name(o) for o in bo}) for l,bo in holes()])
def margins():
    """The lids are as thick as the gap up to the eyeball; without this edge the muscle behind them shows."""
    global V,T,O
    for l,bo in holes():
        if {name(o) for o in bo}!={'Orbital region'}: continue
        q=next(p['v'] for p in pickle.load(open('work/hi.pkl','rb')) if S[p['id']]['en']=='Sclera' and p['side']==P[bo[0]][1]); x=np.linalg.lstsq(np.c_[2*q,np.ones(len(q))],(q**2).sum(1),rcond=None)[0]; c=x[:3]; r=np.sqrt(x[3]+c@c)
        d=V[l]-c; ring=np.arange(len(V),len(V)+len(l)); V=np.vstack([V,c+d/np.linalg.norm(d,axis=1,keepdims=True)*(r+.08)]); y,yr=np.roll(l,-1),np.roll(ring,-1); T=np.vstack([T,np.c_[y,l,ring],np.c_[y,ring,yr]]); O=np.concatenate([O,np.full(2*len(l),bo[0])]); eyes.extend(ring)
margins()
def normals(V,T):
    p=V[T]; g=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]); g/=np.maximum(np.linalg.norm(g,axis=1,keepdims=True),1e-12); n=np.zeros_like(V)
    for c in range(3):
        u,w=p[:,(c+1)%3]-p[:,c],p[:,(c+2)%3]-p[:,c]; ang=np.arccos(np.clip((u*w).sum(1)/np.maximum(np.linalg.norm(u,axis=1)*np.linalg.norm(w,axis=1),1e-12),-1,1)); np.add.at(n,T[:,c],g*ang[:,None])
    return n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9)
def refine(V,N,T,O,bulge,longest):
    """Splits the edges that would show as corners, along the curve given by the two normals."""
    e=edges(T); s=np.sort(e,1); u,inv=np.unique(s,axis=0,return_inverse=True); inv=inv.ravel(); a,b=u.T; d=V[b]-V[a]; w1=(d*N[a]).sum(1,keepdims=True); w2=-(d*N[b]).sum(1,keepdims=True); f=np.clip(((N[a]*N[b]).sum(1,keepdims=True)-.2)/.5,0,1); off=-(w1*N[a]+w2*N[b])/8*f
    cut=(np.linalg.norm(off,axis=1)>bulge)|(np.linalg.norm(d,axis=1)>longest); idx=np.full(len(u),-1); idx[cut]=len(V)+np.arange(cut.sum()); nm=N[a]+N[b]; nm/=np.maximum(np.linalg.norm(nm,axis=1,keepdims=True),1e-9)
    V2=np.vstack([V,((V[a]+V[b])/2+off)[cut]]); N2=np.vstack([N,nm[cut]]); m=idx[inv].reshape(3,-1).T; c=(m>=0).sum(1); out=[T[c==0]]; oo=[O[c==0]]
    for r in range(3):
        t=np.roll(T,-r,1); q=np.roll(m,-r,1)
        k=(c==1)&(q[:,0]>=0); A,B,C,x=t[k,0],t[k,1],t[k,2],q[k,0]; out+=[np.stack([A,x,C],1),np.stack([x,B,C],1)]; oo+=[O[k]]*2
        k=(c==2)&(q[:,2]<0); A,B,C,x,y=t[k,0],t[k,1],t[k,2],q[k,0],q[k,1]; out+=[np.stack([x,B,y],1),np.stack([A,x,y],1),np.stack([A,y,C],1)]; oo+=[O[k]]*3
    k=c==3; A,B,C=T[k].T; x,y,z=m[k].T; out+=[np.stack([A,x,z],1),np.stack([x,B,y],1),np.stack([z,y,C],1),np.stack([x,y,z],1)]; oo+=[O[k]]*4
    return V2,N2,np.vstack(out),np.concatenate(oo)
N=normals(V,T); lids=cKDTree(V[eyes])
def lift(v): x=np.clip(lids.query(v)[0]/.6,0,1); return (LIFT*x*x*(3-2*x))[:,None]
def inside(q,tri):
    out=np.zeros(len(q))
    for a in range(0,len(q),200):
        x=q[a:a+200,None]; A,B,C=(tri[None,:,k]-x for k in range(3)); la,lb,lc=(np.sqrt((w*w).sum(-1)) for w in(A,B,C)); out[a:a+200]=np.arctan2((A*np.cross(B,C)).sum(-1),la*lb*lc+(A*B).sum(-1)*lc+(B*C).sum(-1)*la+(C*A).sum(-1)*lb).sum(1)/(2*np.pi)
    return out>.5
# where a deeper structure would still come through, the skin gives way a little
W=(V+N*lift(V)).astype('f4'); near=cKDTree(np.vstack([W,W[T].mean(1)])); nn=np.vstack([N,N[T].mean(1)]); pushed=0; give=np.zeros(len(V))
for p in pickle.load(open('work/hi.pkl','rb')):
    if p['layer'] in('skin','sense','repro','digestive'): continue
    d,i=near.query(p['v'],distance_upper_bound=1); ok=np.isfinite(d); q=p['v'][ok]; i=i[ok]; d=d[ok]; m=((q-near.data[i])*nn[i]).sum(1)>-.02; q,d=q[m],d[m]
    if not len(q): continue
    m=~inside(q.astype('f4'),W[T]); 
    for x,k in zip(q[m],d[m]): r=np.linalg.norm(W-x,axis=1); f=np.clip(1-(r/(.8+k))**2,0,1)**2; give=np.maximum(give,(k+.05)*f); pushed+=1
print('points outside the skin',pushed,'largest give %.2f cm'%give.max()); V=V+N*give[:,None]; N=normals(V,T)
def first_use(p,q):
    u,first=np.unique(q.ravel(),return_index=True); u=u[np.argsort(first)]; m=np.empty(q.max()+1,int); m[u]=np.arange(len(u)); return dict(p,t=m[q].astype('u4'),**{k:p[k][u] for k in('v','n','m','ao')})
def trimmed(p):
    """A fascia ends at the skin; a few of its faces bridge the armpit and the groin in open air."""
    if p['layer']!='fascia': return p
    a=p['v'][p['t']]; q=np.concatenate([a.mean(1),(a[:,0]+a[:,1])/2,(a[:,1]+a[:,2])/2,(a[:,2]+a[:,0])/2]); W=(V+N*lift(V)).astype('f4'); near=cKDTree(np.vstack([W,W[T].mean(1)])); nn=np.vstack([N,N[T].mean(1)]); d,i=near.query(q,distance_upper_bound=3); ok=np.isfinite(d); j=np.where(ok)[0]; j=j[((q[j]-near.data[i[ok]])*nn[i[ok]]).sum(1)>-.05]
    out=np.zeros(len(q),bool); out[j]=~inside(q[j].astype('f4'),W[T]) if len(j) else False; bad=out.reshape(4,-1).any(0)
    if not bad.any(): return p
    print('  trimmed',bad.sum(),'faces of',S[p['id']]['en'],p['side']); return first_use(p,p['t'][~bad].astype(int))
def creased(v,n,t):
    """In a fold the two walls share vertices but not their normals."""
    p=v[t]; g=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]); g/=np.maximum(np.linalg.norm(g,axis=1,keepdims=True),1e-12); bad=np.argwhere((n[t]*g[:,None]).sum(2)<.2); hit=set(t[bad[:,0],bad[:,1]].tolist()); round_=collections.defaultdict(list)
    for f,c in np.argwhere(np.isin(t,list(hit))): u,w=p[f,(c+1)%3]-p[f,c],p[f,(c+2)%3]-p[f,c]; round_[t[f,c]].append((f,np.arccos(np.clip(u@w/max(np.linalg.norm(u)*np.linalg.norm(w),1e-12),-1,1))))
    t=t.copy(); more=[]; src=[]; seen={}
    for f,c in bad:
        x=t[f,c]; q=sum(g[a]*w for a,w in round_[x] if g[a]@g[f]>.3); l=np.linalg.norm(q)
        if l<1e-9: continue
        k=(x,*np.round(q/l,1)); 
        if k not in seen: seen[k]=len(v)+len(more); more.append(q/l); src.append(x)
        t[f,c]=seen[k]
    return np.vstack([v,v[src]]),np.vstack([n,more]),t
def level(steps):
    v,n,t,o=V,N,T,O
    for bulge,longest in steps: v,n,t,o=refine(v,n,t,o,bulge,longest)
    v,n,t=creased(v+n*lift(v),n,t); out=[]
    for k,p in enumerate(P):
        q=t[o==k]; u,first=np.unique(q.ravel(),return_index=True); u=u[np.argsort(first)]; m=np.empty(len(v),int); m[u]=np.arange(len(u))
        out.append(dict(id=p[0],side=p[1],layer='skin',v=v[u].astype('f4'),n=n[u].astype('f4'),t=m[q].astype('u4'),m=np.full(len(u),layers.MAT['nail' if name(k).startswith('Nail') else 'skin'],'u1'),ao=np.full(len(u),255,'u1')))
    return out
for f,steps in(('hi',[(.012,1.1),(.012,1.1)]),('lo',[])):
    A=pickle.load(open(f'work/{f}.pkl','rb')); new={(p['id'],p['side']):p for p in level(steps)}; assert {(p['id'],p['side']) for p in A if p['layer']=='skin'}==set(new)
    pickle.dump([new[(p['id'],p['side'])] if p['layer']=='skin' else trimmed(p) for p in A],open(f'work/{f}.pkl','wb')); print(f,'skin',sum(len(p['t']) for p in new.values()),'triangles')
