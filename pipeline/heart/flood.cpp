// marker watershed by height (Meyer flooding), 6-neighbours: flood nx ny nz height.f32 markers.u8 out.u8 ; height >= 1e8 is a barrier
#include <cstdio>
#include <cstdlib>
#include <vector>
#include <queue>
using namespace std;
int main(int c,char**a){int n[3]={atoi(a[1]),atoi(a[2]),atoi(a[3])};size_t N=(size_t)n[0]*n[1]*n[2];vector<float> h(N);vector<unsigned char> m(N);
 FILE*f=fopen(a[4],"rb");fread(h.data(),4,N,f);fclose(f);f=fopen(a[5],"rb");fread(m.data(),1,N,f);fclose(f);
 struct Q{float h;unsigned long o;size_t i;bool operator<(const Q&b)const{return h>b.h||(h==b.h&&o>b.o);}};priority_queue<Q> q;unsigned long o=0;for(size_t i=0;i<N;i++)if(m[i])q.push({h[i],o++,i});
 long d[3]={1,n[0],(long)n[0]*n[1]};
 while(!q.empty()){Q t=q.top();q.pop();int x=t.i%n[0],y=t.i/n[0]%n[1],z=t.i/d[2];int p[3]={x,y,z};for(int k=0;k<3;k++)for(int s=-1;s<2;s+=2){if(p[k]+s<0||p[k]+s>=n[k])continue;size_t j=t.i+s*d[k];if(m[j]||h[j]>=1e8)continue;m[j]=m[t.i];q.push({max(h[j],t.h),o++,j});}}
 f=fopen(a[6],"wb");fwrite(m.data(),1,N,f);fclose(f);}
