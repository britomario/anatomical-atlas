"""Positions and frames shared by the scripts of the heart."""
import sys,json,pickle,numpy as np,scipy.ndimage as nd; sys.path.insert(0,'heart')
z=np.load('heart/labels.npz'); ws=z['ws']; f=np.load('heart/field.npz'); lo=f['lo']; h=float(f['h']); N=json.load(open('heart/neck.json')); PT=np.load('heart/parts.npz')['P']
S=json.load(open('work/structures.json')); H=pickle.load(open('work/hi.pkl','rb')); ID={e['slug']:i for i,e in S.items()}; B={p['id']:p for p in H}
def cells(m): return np.argwhere(m)[:,::-1]*h+lo
def frame(k):
    c,n=np.array(N[k][1]),np.array(N[k][2]); n/=np.linalg.norm(n); u=np.cross([0,1,0],n); u/=np.linalg.norm(u); v=np.cross(n,u); return c,n,u,v
def contour(k,m=180):
    """Annulus: distance from the centre of the orifice to the wall for each angle in the neck plane."""
    c,n,u,v=frame(k); t=np.arange(m)*2*np.pi/m; r=np.arange(0,3,.02); w=z['S'].astype(np.float32); out=[]
    for a in t:
        d=np.cos(a)*u+np.sin(a)*v; p=c+r[:,None]*d; q=((p-lo)/h)[:,::-1].T; s=nd.map_coordinates(w,q,order=1); i=np.argmax(s>.5); out.append(r[i] if s[i]>.5 else np.nan)
    return t,np.array(out)
if __name__=='__main__':
    np.set_printoptions(precision=2,suppress=True)
    for k in ('tric','mit'):
        t,r=contour(k); print(k,'c',frame(k)[0],'n',frame(k)[1],'u',frame(k)[2],'v',frame(k)[3]); print(' raio por 20 graus',r[::10])
    C=pickle.load(open('heart/cords.pkl','rb'))
    for nm,k in (('inf','tric'),('sep','tric'),('post','mit')):
        c,n,u,v=frame(k); V=C[nm]['leaf'][0]-c; d=V@n; m=d<np.percentile(d,35); a=np.degrees(np.arctan2(V[m]@v,V[m]@u))%360; hst=np.histogram(a,np.arange(0,361,20))[0]; print(nm,'angulos',hst,'d',d.min().round(2),d.max().round(2))
        V=C[nm]['cords'][0]; tip=V[np.argsort((V-c)@n)[-12:]]; print('   pontas',tip.mean(0))
    lv=cells(ws==5); q=lv-lv.mean(0); ax=np.linalg.svd(q[::20],full_matrices=False)[2][0]; m0=frame('mit')[0]; ax*=np.sign((lv.mean(0)-m0)@ax); s=(lv-lv.mean(0))@ax; print('VE centro',lv.mean(0),'eixo',ax,'apice cav',lv[np.argmax(s)],'valva',m0)
    rv=cells(ws==3); print('VD centro',rv.mean(0),'min',rv.min(0),'max',rv.max(0))
    for nm in ('interventricular-septum','inferior-papillary-muscle-of-left-ventricle'):
        p=cells(PT==5) if nm[0]=='i' and 'septum' in nm else B[ID[nm]]['v']; print(nm,'centro',p.mean(0))
    for s in ('superior-vena-cava','inferior-vena-cava','coronary-sinus','ascending-aorta','pulmonary-trunk','arch-of-aorta','vagus-nerve','sympathetic-trunk','left-recurrent-laryngeal-nerve'):
        for p in H:
            if S[p['id']]['slug']==s: print(s,p['side'],p['v'].min(0),p['v'].max(0))
