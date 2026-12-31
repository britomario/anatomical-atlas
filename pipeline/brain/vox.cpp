// Winding number of closed meshes on a grid, by signed crossings of rays along x. in: nmesh, grid, then each mesh; out: int8 per mesh inside its own box
#include <cstdio>
#include <cstdlib>
#include <vector>
#include <cmath>
#include <algorithm>
#include <cstdint>
using namespace std; typedef double D;
int main(int c,char**a){ FILE*f=fopen(a[1],"rb"); int nt,n[3]; float lo[3],h; fread(&nt,4,1,f); fread(n,4,3,f); fread(lo,4,3,f); fread(&h,4,1,f); vector<float> T(9*(size_t)nt); fread(T.data(),4,T.size(),f); fclose(f);
 size_t X=n[0],Y=n[1],Z=n[2]; vector<vector<pair<float,int>>> R(Y*Z);
 // tiny shift keeps rays off vertices and edges
 const D ey=1.234567e-5*h*7,ez=2.345678e-5*h*7;
 for(int t=0;t<nt;t++){ D p[3][3]; for(int i=0;i<3;i++)for(int k=0;k<3;k++)p[i][k]=(T[9*t+3*i+k]-lo[k])/h; D ay=p[0][1],az=p[0][2],by=p[1][1],bz=p[1][2],cy=p[2][1],cz=p[2][2]; D A=(by-ay)*(cz-az)-(bz-az)*(cy-ay); if(fabs(A)<1e-14)continue; int s=A>0?1:-1;
  int y0=max(0,(int)floor(min({ay,by,cy}))),y1=min((int)Y-1,(int)ceil(max({ay,by,cy}))),z0=max(0,(int)floor(min({az,bz,cz}))),z1=min((int)Z-1,(int)ceil(max({az,bz,cz})));
  for(int z=z0;z<=z1;z++)for(int y=y0;y<=y1;y++){ D qy=y+ey,qz=z+ez; D u=((by-ay)*(qz-az)-(bz-az)*(qy-ay))/A, v=((qy-ay)*(cz-az)-(qz-az)*(cy-ay))/A; // u weight of c, v weight of b
    if(u<0||v<0||u+v>=1)continue; D x=p[0][0]*(1-u-v)+p[1][0]*v+p[2][0]*u; R[z*Y+y].push_back({(float)x,s}); } }
 vector<int8_t> W(X*Y*Z,0); for(size_t z=0;z<Z;z++)for(size_t y=0;y<Y;y++){ auto&r=R[z*Y+y]; if(r.empty())continue; sort(r.begin(),r.end()); int w=0; size_t i=r.size(); // from +x to -x
   int k=(int)r.size()-1; for(int x=X-1;x>=0;x--){ while(k>=0&&r[k].first>x){ w+=r[k].second; k--; } W[z*Y*X+y*X+x]=(int8_t)max(-100,min(100,w)); } }
 f=fopen(a[2],"wb"); fwrite(W.data(),1,W.size(),f); fclose(f); }
