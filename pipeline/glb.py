import json, struct, numpy as np
CT={5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4',5120:'i1',5122:'<i2'}; NC={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}
def load(path):
    b=open(path,'rb').read(); n=struct.unpack_from('<I',b,12)[0]; j=json.loads(b[20:20+n]); o=20+n; bl=struct.unpack_from('<I',b,o)[0]; bin=b[o+8:o+8+bl]
    def acc(i):
        a=j['accessors'][i]; v=j['bufferViews'][a['bufferView']]; d=np.dtype(CT[a['componentType']]); c=NC[a['type']]; off=v.get('byteOffset',0)+a.get('byteOffset',0); st=v.get('byteStride',0) or d.itemsize*c
        r=np.frombuffer(bin,'u1',a['count']*st if a['count'] else 0,off) if st==d.itemsize*c else np.lib.stride_tricks.as_strided(np.frombuffer(bin,'u1',(a['count']-1)*st+d.itemsize*c,off),(a['count'],d.itemsize*c),(st,1)).copy()
        return r.reshape(-1).view(d).reshape(a['count'],c) if st==d.itemsize*c else r.reshape(-1).view(d).reshape(a['count'],c)
    out=[]
    def mat(nd):
        if 'matrix' in nd: return np.array(nd['matrix']).reshape(4,4).T
        m=np.eye(4)
        if 'scale' in nd: m=np.diag(list(nd['scale'])+[1])@m
        if 'rotation' in nd:
            x,y,z,w=nd['rotation']; R=np.eye(4); R[:3,:3]=[[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]]; m=R@m
        if 'translation' in nd: T=np.eye(4); T[:3,3]=nd['translation']; m=T@m
        return m
    def walk(i,p,path):
        nd=j['nodes'][i]; m=p@mat(nd); nm=nd.get('name','')
        if 'mesh' in nd:
            for pr in j['meshes'][nd['mesh']]['primitives']:
                if 'extensions' in pr and 'KHR_draco_mesh_compression' in pr['extensions']: out.append((nm,None,None,'DRACO')); continue
                v=acc(pr['attributes']['POSITION']).astype(float); t=acc(pr['indices']).reshape(-1,3).astype(np.int64) if 'indices' in pr else np.arange(len(v)).reshape(-1,3)
                v=(np.c_[v,np.ones(len(v))]@m.T)[:,:3]; mt=j['materials'][pr['material']].get('name') if 'material' in pr else ''
                out.append((nm,v,t,mt))
        for c in nd.get('children',[]): walk(c,m,path+[nm])
    for r in j['scenes'][j.get('scene',0)]['nodes']: walk(r,np.eye(4),[])
    return out
if __name__=='__main__':
    import sys
    for p in sys.argv[1:]:
        for nm,v,t,mt in load(p): print(p.split('/')[-1],nm,mt,None if v is None else (len(t),np.round(v.min(0)*100,2).tolist(),np.round(v.max(0)*100,2).tolist()))
