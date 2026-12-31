import sys; sys.path.insert(0,'brain'); from lib import *; import scipy.ndimage as nd
h=.04; lo,n=grid(h,(-4.6,156.4,-4.6),(0.2,166.4,5.0)); V=lambda nm:wind(np.vstack([t for _,t in tris([nm],'r')]),lo,n,h)!=0
L,P,G,C,T,B,M=[V(x) for x in('Lentiform nucleus','Putamen','Globus pallidus','Caudate nucleus','Thalamus','Base of peduncle','Midbrain')]; cm=h**3
print('malha "Lentiform nucleus" %.2f cm3; dentro do putame %.1f%%, do globo palido %.1f%%, do caudado %.1f%%, do talamo %.1f%%'%(L.sum()*cm,*(100*(L&X).sum()/L.sum() for X in(P,G,C,T))))
ctr=lambda X:(np.argwhere(X)[:,::-1]*h+lo).mean(0).round(2); print('centros x (direita negativa): caudado',ctr(C)[0],'talamo',ctr(T)[0],'malha',ctr(L)[0],'palido',ctr(G)[0],'putame',ctr(P)[0])
# order from the midline outwards on axial rows that cross the mesh
seq={}
A=np.zeros(L.shape,np.uint8)
for k,X in enumerate((C,T,L,G,P),1): A[X&(A==0)]=k
nm='-CTLGP'
for z in range(0,n[2],3):
    for y in range(0,n[1],3):
        r=A[z,y][::-1]; q=[nm[v] for v in r[r>0]]; s=''.join(c for i,c in enumerate(q) if i==0 or q[i-1]!=c)
        if 'L' in s and len(s)>1: seq[s]=seq.get(s,0)+1
print('ordem da linha media para fora:',sorted(seq.items(),key=lambda x:-x[1])[:12])
D=lambda X:nd.distance_transform_edt(~X)*h
print('extremo inferior da malha a %.2f cm da base do pedunculo'%D(B)[L].min(),'| y min',(np.argwhere(L)[:,1].min()*h+lo[1]).round(2),'base do pedunculo y max',(np.argwhere(B)[:,1].max()*h+lo[1]).round(2))
