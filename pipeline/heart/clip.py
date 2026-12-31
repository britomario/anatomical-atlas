"""Splits closed meshes by a plane into closed halves."""
import numpy as np
def section(V,T,d):
    """Oriented segments where the signed distances d change sign: pairs of mesh edges, as (edge keys, points)."""
    s=d[T]>0; k=s.sum(1); m=(k==1)|(k==2); t=T[m]; s=s[m]; lone=np.where(s.sum(1)==1,np.argmax(s,1),np.argmin(s,1)); up=s.sum(1)==1
    i=np.arange(len(t)); a=t[i,lone]; b=t[i,(lone+1)%3]; c=t[i,(lone+2)%3]
    def cut(p,q): lo,hi=np.minimum(p,q),np.maximum(p,q); w=d[lo]/(d[lo]-d[hi]); return np.stack([lo,hi],1),V[lo]+w[:,None]*(V[hi]-V[lo])
    e1,p1=cut(a,b); e2,p2=cut(a,c); f=up[:,None]
    return np.where(f,e2,e1),np.where(f,p2,p1),np.where(f,e1,e2),np.where(f,p1,p2)
def loops(V,T,d):
    e1,p1,e2,p2=section(V,T,d); key=lambda e:list(map(tuple,e)); K1,K2=key(e1),key(e2); nxt={}; pt={}
    for a,b,p,q in zip(K1,K2,p1,p2): nxt.setdefault(a,[]).append(b); pt[a]=p; pt[b]=q
    out=[]
    while nxt:
        a=next(iter(nxt)); L=[a]; c=a
        while True:
            n=nxt[c].pop();  
            if not nxt[c]: del nxt[c]
            if n==a or n not in nxt: break
            L.append(n); c=n
        out.append(L)
    return out,pt
def area(P): c=P.mean(0); q=P-c; return np.linalg.norm(np.cross(q,np.roll(q,-1,0)).sum(0))/2
def clip(V,T,d):
    """Splits a closed mesh by signed vertex distances into (positive, negative) closed meshes."""
    d=np.where(np.abs(d)<1e-9,1e-9,d); L,pt=loops(V,T,d); ids={k:len(V)+i for i,k in enumerate(pt)}; W=np.vstack([V,np.array(list(pt.values())).reshape(-1,3)]); s=d>0; pos,neg=[],[]
    for t in T:
        u=s[t]; k=u.sum()
        if k in (0,3): (pos if k else neg).append(tuple(t)); continue
        j=int(np.argmax(u) if k==1 else np.argmin(u)); a,b,c=t[j],t[(j+1)%3],t[(j+2)%3]; ab=ids[(min(a,b),max(a,b))]; ac=ids[(min(a,c),max(a,c))]
        (pos if k==1 else neg).append((a,ab,ac)); (neg if k==1 else pos).extend([(ab,b,c),(ab,c,ac)])
    for l in L:
        q=[ids[k] for k in l]; c=len(W); W=np.vstack([W,W[q].mean(0)])
        for a,b in zip(q,q[1:]+q[:1]): pos.append((a,b,c)); neg.append((b,a,c))
    return compact(W,np.array(pos).reshape(-1,3)),compact(W,np.array(neg).reshape(-1,3))
def compact(V,T): u,i=np.unique(T,return_inverse=True); return V[u],i.reshape(-1,3)
