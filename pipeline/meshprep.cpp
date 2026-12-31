// Mesh preparation: weld, PN subdivision of coarse meshes, quadric simplification with
// original normals preserved, vertex-cache ordering. Batch format, little endian.
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <cmath>
#include <vector>
#include <unordered_map>
#include <algorithm>
#include <queue>
#include <array>
#include <thread>
#include <atomic>
using namespace std;
struct V3 { double x=0,y=0,z=0; };
static V3 operator+(V3 a,V3 b){return{a.x+b.x,a.y+b.y,a.z+b.z};}
static V3 operator-(V3 a,V3 b){return{a.x-b.x,a.y-b.y,a.z-b.z};}
static V3 operator*(V3 a,double s){return{a.x*s,a.y*s,a.z*s};}
static double dot(V3 a,V3 b){return a.x*b.x+a.y*b.y+a.z*b.z;}
static V3 cross(V3 a,V3 b){return{a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
static double len(V3 a){return sqrt(dot(a,a));}
static V3 unit(V3 a){double l=len(a);return l>1e-20?a*(1/l):V3{0,0,0};}
struct Mesh { vector<V3> p,n; vector<array<int,3>> t; vector<uint8_t> m, vm, ao; };
struct Part { Mesh M; float edge=0, err=0; int target=0, maxIter=0; float smooth=0, ao=0; };

static void weld(Mesh&M,double eps){
  struct K{int64_t a,b,c;bool operator==(const K&o)const{return a==o.a&&b==o.b&&c==o.c;}};
  struct H{size_t operator()(const K&k)const{return (size_t)(k.a*73856093LL^k.b*19349663LL^k.c*83492791LL);}};
  unordered_map<K,int,H> map; map.reserve(M.p.size()*2); vector<int> r(M.p.size()); vector<V3> np;
  for(size_t i=0;i<M.p.size();i++){auto&v=M.p[i];K k{llround(v.x/eps),llround(v.y/eps),llround(v.z/eps)};auto it=map.find(k);if(it==map.end()){map.emplace(k,(int)np.size());r[i]=np.size();np.push_back(v);}else r[i]=it->second;}
  vector<array<int,3>> nt; vector<uint8_t> nm; unordered_map<uint64_t,char> seen; seen.reserve(M.t.size()*2);
  for(size_t i=0;i<M.t.size();i++){int a=r[M.t[i][0]],b=r[M.t[i][1]],c=r[M.t[i][2]];if(a==b||b==c||a==c)continue;
    int s[3]={a,b,c};sort(s,s+3);uint64_t h=((uint64_t)s[0]*1000003ULL^(uint64_t)s[1])*1000003ULL^(uint64_t)s[2];h=h*31+((uint64_t)s[1]<<40);
    if(seen.count(h))continue;seen[h]=1;nt.push_back({a,b,c});nm.push_back(M.m[i]);}
  M.p.swap(np);M.t.swap(nt);M.m.swap(nm);
}
static void normals(Mesh&M){
  M.n.assign(M.p.size(),{});
  for(auto&t:M.t){V3 a=M.p[t[0]],b=M.p[t[1]],c=M.p[t[2]];V3 f=unit(cross(b-a,c-a));
    V3 e[3]={unit(b-a),unit(c-b),unit(a-c)};
    double w0=acos(max(-1.0,min(1.0,dot(e[0],e[2]*-1)))),w1=acos(max(-1.0,min(1.0,dot(e[1],e[0]*-1)))),w2=acos(max(-1.0,min(1.0,dot(e[2],e[1]*-1))));
    M.n[t[0]]=M.n[t[0]]+f*w0;M.n[t[1]]=M.n[t[1]]+f*w1;M.n[t[2]]=M.n[t[2]]+f*w2;}
  for(auto&n:M.n)n=unit(n);
}
static double meanEdge(const Mesh&M){double s=0;for(auto&t:M.t)for(int k=0;k<3;k++)s+=len(M.p[t[k]]-M.p[t[(k+1)%3]]);return M.t.empty()?0:s/(3*M.t.size());}
// Taubin smoothing: removes faceting/noise without shrinking.
static void taubin(Mesh&M,double strength,int it){
  vector<vector<int>> adj(M.p.size());unordered_map<uint64_t,int> ec;
  for(auto&t:M.t)for(int k=0;k<3;k++){int a=t[k],b=t[(k+1)%3];ec[((uint64_t)min(a,b)<<32)|(uint32_t)max(a,b)]++;}
  vector<char> bd(M.p.size(),0);for(auto&e:ec){int a=e.first>>32,b=(uint32_t)e.first;adj[a].push_back(b);adj[b].push_back(a);if(e.second!=2)bd[a]=bd[b]=1;}
  auto pass=[&](double l){vector<V3> q=M.p;for(size_t i=0;i<M.p.size();i++){if(bd[i]||adj[i].empty())continue;V3 s;for(int j:adj[i])s=s+M.p[j];q[i]=M.p[i]+(s*(1.0/adj[i].size())-M.p[i])*l;}M.p.swap(q);};
  for(int i=0;i<it;i++){pass(strength);pass(-strength*1.06);}
}
static void subdivide(Mesh&M){
  normals(M);unordered_map<uint64_t,int> mid;mid.reserve(M.t.size()*2);vector<V3> p=M.p;
  auto mp=[&](int a,int b){uint64_t k=((uint64_t)min(a,b)<<32)|(uint32_t)max(a,b);auto it=mid.find(k);if(it!=mid.end())return it->second;
    V3 A=M.p[a],B=M.p[b],na=M.n[a],nb=M.n[b],d=B-A;V3 off=(na*dot(d,na)-nb*dot(d,nb))*(1.0/8);double lim=len(d)*0.18,lo=len(off);if(lo>lim)off=off*(lim/lo);
    int id=p.size();p.push_back((A+B)*0.5-off);mid.emplace(k,id);return id;};
  vector<array<int,3>> t;vector<uint8_t> m;t.reserve(M.t.size()*4);
  for(size_t i=0;i<M.t.size();i++){int a=M.t[i][0],b=M.t[i][1],c=M.t[i][2];int ab=mp(a,b),bc=mp(b,c),ca=mp(c,a);
    t.push_back({a,ab,ca});t.push_back({ab,b,bc});t.push_back({ca,bc,c});t.push_back({ab,bc,ca});for(int k=0;k<4;k++)m.push_back(M.m[i]);}
  M.p.swap(p);M.t.swap(t);M.m.swap(m);
}
struct Q{double a[10]={0};void plane(double x,double y,double z,double d,double w){a[0]+=w*x*x;a[1]+=w*x*y;a[2]+=w*x*z;a[3]+=w*x*d;a[4]+=w*y*y;a[5]+=w*y*z;a[6]+=w*y*d;a[7]+=w*z*z;a[8]+=w*z*d;a[9]+=w*d*d;}
  void add(const Q&o){for(int i=0;i<10;i++)a[i]+=o.a[i];}
  double at(V3 v)const{return a[0]*v.x*v.x+2*a[1]*v.x*v.y+2*a[2]*v.x*v.z+2*a[3]*v.x+a[4]*v.y*v.y+2*a[5]*v.y*v.z+2*a[6]*v.y+a[7]*v.z*v.z+2*a[8]*v.z+a[9];}};
static void simplify(Mesh&M,int target,double maxErr){
  int nv=M.p.size(),nt=M.t.size();if(nt<=target&&maxErr<=0)return;
  vector<Q> q(nv);vector<double> W(nv,0);vector<vector<int>> vt(nv);vector<char> dead(nt,0),vdead(nv,0);
  for(int i=0;i<nt;i++){auto&t=M.t[i];V3 a=M.p[t[0]],b=M.p[t[1]],c=M.p[t[2]];V3 n=cross(b-a,c-a);double ar=len(n)*0.5;n=unit(n);double d=-dot(n,a);for(int k=0;k<3;k++){q[t[k]].plane(n.x,n.y,n.z,d,ar);W[t[k]]+=ar;vt[t[k]].push_back(i);}}
  unordered_map<uint64_t,array<int,2>> em;em.reserve(nt*2);unordered_map<uint64_t,int> ec;ec.reserve(nt*2);
  auto key=[](int a,int b){return((uint64_t)min(a,b)<<32)|(uint32_t)max(a,b);};
  for(int i=0;i<nt;i++)for(int k=0;k<3;k++){uint64_t e=key(M.t[i][k],M.t[i][(k+1)%3]);int c=ec[e]++;if(c==0)em[e]={i,-1};else if(c==1)em[e][1]=i;}
  vector<char> border(nv,0);
  for(auto&e:ec){int a=e.first>>32,b=(uint32_t)e.first;auto f=em[e.first];bool bnd=e.second!=2,seam=!bnd&&M.m[f[0]]!=M.m[f[1]];if(!bnd&&!seam)continue;
    V3 d=M.p[b]-M.p[a];double w=dot(d,d)*(bnd?20:8);for(int s=0;s<(seam?2:1);s++){auto&t=M.t[f[s]];V3 n=unit(cross(M.p[t[1]]-M.p[t[0]],M.p[t[2]]-M.p[t[0]]));V3 pn=unit(cross(d,n));double D=-dot(pn,M.p[a]);q[a].plane(pn.x,pn.y,pn.z,D,w);q[b].plane(pn.x,pn.y,pn.z,D,w);}
    if(bnd){border[a]=border[b]=1;}else{if(!border[a])border[a]=2;if(!border[b])border[b]=2;}}
  struct E{double c;int a,b;uint32_t s;bool operator<(const E&o)const{return c>o.c;}};
  vector<uint32_t> stamp(nv,0);priority_queue<E> pq;
  auto push=[&](int a,int b){ // collapse a -> b
    if(border[a]&&!border[b])return;Q s=q[a];s.add(q[b]);double c=max(0.0,s.at(M.p[b]))/max(1e-12,W[a]+W[b]);double nd=1-dot(M.n[a],M.n[b]);double L=len(M.p[a]-M.p[b]);c+=nd*L*L*0.06;pq.push({c,a,b,stamp[a]+stamp[b]});};
  for(auto&e:ec){int a=e.first>>32,b=(uint32_t)e.first;push(a,b);push(b,a);}
  int alive=nt;double lim=maxErr*maxErr;
  while(!pq.empty()&&alive>target){E e=pq.top();pq.pop();int a=e.a,b=e.b;if(vdead[a]||vdead[b]||e.s!=stamp[a]+stamp[b])continue;if(e.c>lim)break;
    // link condition
    vector<int> na,nb;for(int f:vt[a])if(!dead[f])for(int k:M.t[f])if(k!=a)na.push_back(k);for(int f:vt[b])if(!dead[f])for(int k:M.t[f])if(k!=b)nb.push_back(k);
    sort(na.begin(),na.end());na.erase(unique(na.begin(),na.end()),na.end());sort(nb.begin(),nb.end());nb.erase(unique(nb.begin(),nb.end()),nb.end());
    vector<int> com;set_intersection(na.begin(),na.end(),nb.begin(),nb.end(),back_inserter(com));int shared=0;for(int f:vt[a])if(!dead[f]&&(M.t[f][0]==b||M.t[f][1]==b||M.t[f][2]==b))shared++;
    if((int)com.size()>shared||shared==0||shared>2)continue;if(border[a]==1&&shared!=1)continue;
    bool bad=false;for(int f:vt[a]){if(dead[f])continue;auto t=M.t[f];if(t[0]==b||t[1]==b||t[2]==b)continue;V3 P[3],R[3];for(int k=0;k<3;k++){P[k]=M.p[t[k]];R[k]=t[k]==a?M.p[b]:P[k];}V3 n0=cross(P[1]-P[0],P[2]-P[0]),n1=cross(R[1]-R[0],R[2]-R[0]);double l0=len(n0),l1=len(n1);if(l1<1e-14||dot(n0,n1)<0.35*l0*l1){bad=true;break;}
      double mx=max({len(R[1]-R[0]),len(R[2]-R[1]),len(R[0]-R[2])});if(l1/(mx*mx)<0.02&&l1/(mx*mx)<0.5*l0/(pow(max({len(P[1]-P[0]),len(P[2]-P[1]),len(P[0]-P[2])}),2))){bad=true;break;}}
    if(bad)continue;
    for(int f:vt[a]){if(dead[f])continue;auto&t=M.t[f];if(t[0]==b||t[1]==b||t[2]==b){dead[f]=1;alive--;}else{for(int k=0;k<3;k++)if(t[k]==a)t[k]=b;vt[b].push_back(f);}}
    vdead[a]=1;q[b].add(q[a]);W[b]+=W[a];stamp[b]+=1000003;vt[a].clear();vt[a].shrink_to_fit();
    vector<int> live;for(int f:vt[b])if(!dead[f])live.push_back(f);vt[b].swap(live);
    vector<int> ring;for(int f:vt[b])for(int k:M.t[f])if(k!=b)ring.push_back(k);sort(ring.begin(),ring.end());ring.erase(unique(ring.begin(),ring.end()),ring.end());for(int r:ring){push(b,r);push(r,b);}
  }
  vector<int> r(nv,-1);Mesh O;for(int i=0;i<nt;i++){if(dead[i])continue;array<int,3> t;for(int k=0;k<3;k++){int v=M.t[i][k];if(r[v]<0){r[v]=O.p.size();O.p.push_back(M.p[v]);O.n.push_back(M.n[v]);}t[k]=r[v];}O.t.push_back(t);O.m.push_back(M.m[i]);}
  M=move(O);
}
// Split vertices per material, then order triangles for the GPU cache (tipsify-like) and vertices by first use.
static void finish(Mesh&M){
  unordered_map<uint64_t,int> mp;Mesh O;for(size_t i=0;i<M.t.size();i++){array<int,3> t;for(int k=0;k<3;k++){uint64_t key=((uint64_t)M.t[i][k]<<8)|M.m[i];auto it=mp.find(key);if(it==mp.end()){t[k]=O.p.size();mp.emplace(key,t[k]);O.p.push_back(M.p[M.t[i][k]]);O.n.push_back(M.n[M.t[i][k]]);O.vm.push_back(M.m[i]);}else t[k]=it->second;}O.t.push_back(t);}
  int nv=O.p.size(),nt=O.t.size();vector<vector<int>> vt(nv);vector<int> live(nv,0);for(int i=0;i<nt;i++)for(int k:O.t[i]){vt[k].push_back(i);live[k]++;}
  vector<int> cache(nv,-1000);vector<char> done(nt,0);vector<array<int,3>> ord;ord.reserve(nt);vector<int> dst;int s=0,cur=0;const int K=16;int f=nv?0:-1;
  while(f>=0){vector<int> cand;for(int t:vt[f])if(!done[t]){done[t]=1;ord.push_back(O.t[t]);for(int v:O.t[t]){dst.push_back(v);cand.push_back(v);live[v]--;if(s-cache[v]>K)cache[v]=s++;}}
    int best=-1,bp=-1;for(int v:cand)if(live[v]>0){int p=0;if(s-cache[v]+2*live[v]<=K)p=s-cache[v];if(p>bp){bp=p;best=v;}}
    if(best<0){while(!dst.empty()){int d=dst.back();dst.pop_back();if(live[d]>0){best=d;break;}}while(best<0&&cur<nv){if(live[cur]>0)best=cur;cur++;}}f=best;}
  vector<int> r(nv,-1);Mesh F;for(auto t:ord){for(int k=0;k<3;k++){int v=t[k];if(r[v]<0){r[v]=F.p.size();F.p.push_back(O.p[v]);F.n.push_back(O.n[v]);F.vm.push_back(O.vm[v]);}t[k]=r[v];}F.t.push_back(t);}
  M=move(F);
}
struct BVH{struct N{V3 lo,hi;int l=-1,r=-1,s=0,c=0;};vector<N> n;vector<int> id;const Mesh&M;
  BVH(const Mesh&M):M(M){id.resize(M.t.size());vector<V3> c(M.t.size());for(size_t i=0;i<id.size();i++){id[i]=i;c[i]=(M.p[M.t[i][0]]+M.p[M.t[i][1]]+M.p[M.t[i][2]])*(1/3.0);}n.reserve(id.size()*2);build(0,id.size(),c);}
  int build(int s,int e,vector<V3>&c){int k=n.size();n.push_back({});V3 lo{1e9,1e9,1e9},hi{-1e9,-1e9,-1e9},cl=lo,ch=hi;for(int i=s;i<e;i++){for(int v:M.t[id[i]]){V3 p=M.p[v];lo={min(lo.x,p.x),min(lo.y,p.y),min(lo.z,p.z)};hi={max(hi.x,p.x),max(hi.y,p.y),max(hi.z,p.z)};}V3 q=c[id[i]];cl={min(cl.x,q.x),min(cl.y,q.y),min(cl.z,q.z)};ch={max(ch.x,q.x),max(ch.y,q.y),max(ch.z,q.z)};}
    n[k].lo=lo;n[k].hi=hi;if(e-s<=4){n[k].s=s;n[k].c=e-s;return k;}V3 d=ch-cl;int ax=d.x>d.y?(d.x>d.z?0:2):(d.y>d.z?1:2);auto g=[&](int i){return ax==0?c[i].x:ax==1?c[i].y:c[i].z;};int m=(s+e)/2;nth_element(id.begin()+s,id.begin()+m,id.begin()+e,[&](int a,int b){return g(a)<g(b);});int l=build(s,m,c),r=build(m,e,c);n[k].l=l;n[k].r=r;return k;}
  double hit(V3 o,V3 d,double tm)const{V3 inv{1/(fabs(d.x)<1e-12?1e-12:d.x),1/(fabs(d.y)<1e-12?1e-12:d.y),1/(fabs(d.z)<1e-12?1e-12:d.z)};int st[64],sp=0;st[sp++]=0;double best=tm;while(sp){const N&q=n[st[--sp]];double a=(q.lo.x-o.x)*inv.x,b=(q.hi.x-o.x)*inv.x,t0=min(a,b),t1=max(a,b);a=(q.lo.y-o.y)*inv.y;b=(q.hi.y-o.y)*inv.y;t0=max(t0,min(a,b));t1=min(t1,max(a,b));a=(q.lo.z-o.z)*inv.z;b=(q.hi.z-o.z)*inv.z;t0=max(t0,min(a,b));t1=min(t1,max(a,b));if(t1<max(0.0,t0)||t0>best)continue;
    if(q.l<0){for(int i=q.s;i<q.s+q.c;i++){auto&t=M.t[id[i]];V3 A=M.p[t[0]],e1=M.p[t[1]]-A,e2=M.p[t[2]]-A,h=cross(d,e2);double de=dot(e1,h);if(fabs(de)<1e-14)continue;double f=1/de;V3 s=o-A;double u=f*dot(s,h);if(u<0||u>1)continue;V3 qv=cross(s,e1);double v=f*dot(d,qv);if(v<0||u+v>1)continue;double tt=f*dot(e2,qv);if(tt>1e-4&&tt<best)best=tt;}}else{st[sp++]=q.l;st[sp++]=q.r;}}return best;}};
static void bakeAO(Mesh&M,double maxd){M.ao.assign(M.p.size(),255);if(maxd<=0||M.t.size()<60)return;V3 lo{1e9,1e9,1e9},hi{-1e9,-1e9,-1e9};for(auto&p:M.p){lo={min(lo.x,p.x),min(lo.y,p.y),min(lo.z,p.z)};hi={max(hi.x,p.x),max(hi.y,p.y),max(hi.z,p.z)};}maxd=min(maxd,len(hi-lo)*0.35);BVH b(M);const int R=48;
  for(size_t i=0;i<M.p.size();i++){V3 n=M.n[i];V3 u=unit(fabs(n.x)<0.8?cross(n,{1,0,0}):cross(n,{0,1,0})),w=cross(n,u);double occ=0;double ph=(i*2654435761u%1024)/1024.0;for(int k=0;k<R;k++){double r=sqrt((k+0.5)/R),a=6.283185307*(k*0.61803398875+ph);V3 d=unit(u*(r*cos(a))+w*(r*sin(a))+n*sqrt(max(0.0,1-r*r)));double t=b.hit(M.p[i]+n*(maxd*0.012),d,maxd);if(t<maxd){double f=1-t/maxd;occ+=f*(2-f)*0.5+f*0.5;}}
    double ao=1-min(1.0,occ/R*1.05);M.ao[i]=(uint8_t)lround(255*max(0.0,ao));}
  vector<float> a(M.ao.begin(),M.ao.end()),b2;vector<float> w;for(int it=0;it<3;it++){b2=a;w.assign(a.size(),1.f);for(auto&t:M.t)for(int k=0;k<3;k++){int i=t[k],j=t[(k+1)%3];b2[i]+=a[j];w[i]+=1;b2[j]+=a[i];w[j]+=1;}for(size_t i=0;i<a.size();i++)a[i]=b2[i]/w[i];}for(size_t i=0;i<a.size();i++)M.ao[i]=(uint8_t)lround(a[i]);}
int main(int argc,char**argv){
  FILE*f=fopen(argv[1],"rb");uint32_t np;fread(&np,4,1,f);vector<Part> P(np);
  for(auto&p:P){uint32_t h[2];fread(h,4,2,f);fread(&p.edge,4,1,f);fread(&p.err,4,1,f);fread(&p.target,4,1,f);fread(&p.maxIter,4,1,f);fread(&p.smooth,4,1,f);fread(&p.ao,4,1,f);vector<float> v(h[0]*3);vector<uint32_t> t(h[1]*3);p.M.m.resize(h[1]);fread(v.data(),4,v.size(),f);fread(t.data(),4,t.size(),f);fread(p.M.m.data(),1,h[1],f);
    p.M.p.resize(h[0]);for(uint32_t i=0;i<h[0];i++)p.M.p[i]={v[i*3],v[i*3+1],v[i*3+2]};p.M.t.resize(h[1]);for(uint32_t i=0;i<h[1];i++)p.M.t[i]={(int)t[i*3],(int)t[i*3+1],(int)t[i*3+2]};}
  fclose(f);atomic<int> next(0);vector<thread> th;int nth=max(1u,thread::hardware_concurrency());
  for(int k=0;k<nth;k++)th.emplace_back([&]{int i;while((i=next++)<(int)P.size()){auto&p=P[i];weld(p.M,1e-4);for(int it=0;it<p.maxIter&&meanEdge(p.M)>p.edge;it++)subdivide(p.M);if(p.smooth>0)taubin(p.M,p.smooth,5);normals(p.M);simplify(p.M,max(p.target,8),p.err);finish(p.M);bakeAO(p.M,p.ao);}});
  for(auto&t:th)t.join();
  f=fopen(argv[2],"wb");fwrite(&np,4,1,f);for(auto&p:P){uint32_t h[2]={(uint32_t)p.M.p.size(),(uint32_t)p.M.t.size()};fwrite(h,4,2,f);vector<float> v;vector<float> n;for(auto&a:p.M.p){v.push_back(a.x);v.push_back(a.y);v.push_back(a.z);}for(auto&a:p.M.n){n.push_back(a.x);n.push_back(a.y);n.push_back(a.z);}vector<uint32_t> t;for(auto&a:p.M.t)for(int k:a)t.push_back(k);fwrite(v.data(),4,v.size(),f);fwrite(n.data(),4,n.size(),f);fwrite(t.data(),4,t.size(),f);fwrite(p.M.vm.data(),1,h[0],f);fwrite(p.M.ao.data(),1,h[0],f);}
  fclose(f);
}
