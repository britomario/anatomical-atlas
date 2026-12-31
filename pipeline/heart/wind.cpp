// generalized winding number of a triangle soup on a regular grid: wind in.bin out.bin
#include <cstdio>
#include <cstdint>
#include <cmath>
#include <vector>
#include <thread>
#include <atomic>
using namespace std;
int main(int c,char**a){FILE*f=fopen(a[1],"rb");uint32_t nt;int32_t n[3];float o[3],h;fread(&nt,4,1,f);fread(n,4,3,f);fread(o,4,3,f);fread(&h,4,1,f);vector<float> t(nt*9);fread(t.data(),4,nt*9,f);fclose(f);
 size_t N=(size_t)n[0]*n[1]*n[2];vector<float> w(N);atomic<int> next(0);vector<thread> T;
 for(int k=0;k<(int)thread::hardware_concurrency();k++)T.emplace_back([&]{int z;while((z=next++)<n[2])for(int y=0;y<n[1];y++)for(int x=0;x<n[0];x++){double px=o[0]+x*h,py=o[1]+y*h,pz=o[2]+z*h,s=0;const float*q=t.data();
  for(uint32_t i=0;i<nt;i++,q+=9){double ax=q[0]-px,ay=q[1]-py,az=q[2]-pz,bx=q[3]-px,by=q[4]-py,bz=q[5]-pz,cx=q[6]-px,cy=q[7]-py,cz=q[8]-pz;double la=sqrt(ax*ax+ay*ay+az*az),lb=sqrt(bx*bx+by*by+bz*bz),lc=sqrt(cx*cx+cy*cy+cz*cz);
   double d=ax*(by*cz-bz*cy)-ay*(bx*cz-bz*cx)+az*(bx*cy-by*cx);double e=la*lb*lc+(ax*bx+ay*by+az*bz)*lc+(bx*cx+by*cy+bz*cz)*la+(cx*ax+cy*ay+cz*az)*lb;s+=atan2(d,e);}
  w[((size_t)z*n[1]+y)*n[0]+x]=(float)(s/(2*M_PI));}});
 for(auto&x:T)x.join();f=fopen(a[2],"wb");fwrite(w.data(),4,N,f);fclose(f);}
