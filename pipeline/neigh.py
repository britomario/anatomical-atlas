"""Neighbours measured on the 3D model: share of a structure's surface lying within 4 mm of another one."""
import pickle,json,numpy as np,collections
from scipy.spatial import cKDTree
H=pickle.load(open('work/hi.pkl','rb')); S=json.load(open('work/structures.json'))
rng=np.random.default_rng(3); P=[]
for p in H:
    if S[p['id']]['layer'] in('skin','fascia'): continue
    a,b,c=(p['v'][p['t'][:,k]] for k in range(3)); ar=np.linalg.norm(np.cross(b-a,c-a),axis=1)/2; n=int(np.clip(ar.sum()/.12,60,2500)); r=rng.choice(len(ar),n,p=ar/ar.sum()); u,w=rng.random((2,n)); f=u+w>1; u[f],w[f]=1-u[f],1-w[f]
    q=a[r]+(b-a)[r]*u[:,None]+(c-a)[r]*w[:,None]; P.append((p['id'],p['side'],q))
A=np.vstack([x[2] for x in P]); own=np.repeat(np.arange(len(P)),[len(x[2]) for x in P]); T=cKDTree(A)
detail={i for i in S if S[i]['parent'] in('g3023',) or any(x=='g6049' for x in [S[i]['parent'],S.get(S[i]['parent'] or '',{}).get('parent')])}
def anc(i):
    while i: yield i; i=S[i]['parent']
score=collections.defaultdict(collections.Counter)
for k,(i,s,q) in enumerate(P):
    nb=T.query_ball_point(q,.4,workers=-1); c=collections.Counter()
    for l in nb: c.update(set(own[l].tolist())-{k})
    for j,v in c.items():
        o,so,_=P[j]
        if o==i or o in detail: continue
        score[i][o]+=v/len(q)/ (2 if s in 'LR' else 1)
out={}
for i,c in score.items():
    an=set(anc(i)); L=[(o,v) for o,v in c.most_common(30) if v>.03 and o not in an and i not in set(anc(o))][:10]
    out[i]=[(o,round(v,3)) for o,v in L]
json.dump(out,open('work/neigh.json','w'))
for t in ('2465','6569','4616','3114','2596','2604','3863','6431'):
    if t in out or 'g'+t in out: k=t if t in out else 'g'+t; print(S[k]['en'],'->',[(S[o]['en'],v) for o,v in out[k]])
print(len(out))
