"""Resolve an FBX scene: models with hierarchy, world transforms and geometry."""
import os, sys, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fbx

def rot(rx, ry, rz):
    x, y, z = map(math.radians, (rx, ry, rz))
    cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
    X = np.array([[1,0,0],[0,cx,-sx],[0,sx,cx]]); Y = np.array([[cy,0,sy],[0,1,0],[-sy,0,cy]]); Z = np.array([[cz,-sz,0],[sz,cz,0],[0,0,1]])
    return Z @ Y @ X

class Obj: pass

def load(path):
    r = fbx.load(path)
    objs = r.get("Objects")
    M, G, Mat = {}, {}, {}
    for m in objs.all("Model"):
        o = Obj(); o.id = m.props[0]; o.name = m.props[1].split("\x00")[0]; o.type = m.props[2]
        o.parent = None; o.kids = []; o.geo = None; o.mats = []
        p = {}
        P = m.get("Properties70")
        if P:
            for k in P.kids: p[k.props[0]] = k.props[4:]
        def v(n, d): return np.array(p.get(n, d)[:3], float)
        T, R, S = v("Lcl Translation",(0,0,0)), v("Lcl Rotation",(0,0,0)), v("Lcl Scaling",(1,1,1))
        PR = v("PreRotation",(0,0,0))
        L = np.eye(4); L[:3,:3] = rot(*PR) @ rot(*R) @ np.diag(S); L[:3,3] = T
        o.local = L
        gt, gr, gs = v("GeometricTranslation",(0,0,0)), v("GeometricRotation",(0,0,0)), v("GeometricScaling",(1,1,1))
        GM = np.eye(4); GM[:3,:3] = rot(*gr) @ np.diag(gs); GM[:3,3] = gt
        o.geom_m = GM
        M[o.id] = o
    for g in objs.all("Geometry"):
        if g.get("Vertices") is None or g.get("PolygonVertexIndex") is None: continue
        G[g.props[0]] = g
    for m in objs.all("Material"): Mat[m.props[0]] = m
    for c in r.get("Connections").kids:
        if c.props[0] != "OO": continue
        a, b = c.props[1], c.props[2]
        if a in M and b in M: M[a].parent = M[b]; M[b].kids.append(M[a])
        elif a in G and b in M: M[b].geo = G[a]
        elif a in Mat and b in M: M[b].mats.append(Mat[a].props[1].split("\x00")[0])
    def world(o):
        if not hasattr(o, "world"):
            o.world = (world(o.parent) if o.parent else np.eye(4)) @ o.local
        return o.world
    for o in M.values(): world(o)
    return list(M.values())

def mesh(o):
    """World-space vertices and triangulated indices."""
    g = o.geo
    v = np.asarray(g.get("Vertices").props[0], float).reshape(-1, 3)
    W = o.world @ o.geom_m
    v = v @ W[:3,:3].T + W[:3,3]
    idx = np.asarray(g.get("PolygonVertexIndex").props[0], np.int64)
    ends = np.where(idx < 0)[0]
    tris = []
    lens = np.diff(np.concatenate([[-1], ends]))
    starts = ends - lens + 1
    pos = np.where(idx < 0, -idx - 1, idx)
    for n in np.unique(lens):
        if n < 3: continue
        s = starts[lens == n]
        for k in range(1, n - 1):
            tris.append(np.stack([pos[s], pos[s + k], pos[s + k + 1]], 1))
    t = np.concatenate(tris) if tris else np.zeros((0,3), np.int64)
    if np.linalg.det(W[:3,:3]) < 0: t = t[:, ::-1]
    return v, t
