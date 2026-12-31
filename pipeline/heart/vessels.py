"""Great vessels, trachea and bronchi as solid masks, so that drawn nerves go around them."""
import sys,struct,subprocess; sys.path.insert(0,'heart'); from build import *
# great vessels, trachea and bronchi around the heart as a solid mask on their own grid
names=('ascending-aorta','aortic-arch','pulmonary-trunk','bifurcation-of-pulmonary-trunk','right-pulmonary-artery','left-pulmonary-artery','superior-vena-cava','inferior-vena-cava','right-superior-pulmonary-vein','right-inferior-pulmonary-vein','left-superior-pulmonary-vein','left-inferior-pulmonary-vein','brachiocephalic-trunk','left-common-carotid-artery','left-subclavian-artery','trachea','right-main-bronchus','left-main-bronchus')
g0=np.array([-4.6,121.8,-5.2]); H2=.1; n=np.array([142,198,146]); out={}
for s in names:
    p=B.get(ID.get(s)); 
    if p is None: print('falta',s); continue
    T=p['v'][p['t']].astype('<f4'); open('heart/in.bin','wb').write(struct.pack('<I3i3ff',len(T),*n.tolist(),*g0,H2)+T.tobytes()); subprocess.run(['heart/wind','heart/in.bin','heart/out.bin'],check=True); W=np.abs(np.fromfile('heart/out.bin','<f4')).reshape(n[2],n[1],n[0]); out[s]=np.packbits(W>.5); print(s,len(T),int((W>.5).sum()))
np.savez('heart/vessels.npz',g0=g0,h=H2,n=n,**out)
