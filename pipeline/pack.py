"""Run meshprep over parts and pack each layer into a compact gzip binary."""
import struct, subprocess, gzip, os
import numpy as np
STEP = 0.004  # cm per quantisation step
def run(parts, exe, tmp):
    with open(tmp+".in","wb") as f:
        f.write(struct.pack("<I", len(parts)))
        for p in parts:
            v, t, m = p["v"], p["t"], p["m"]
            f.write(struct.pack("<IIffiiff", len(v), len(t), p["edge"], p["err"], p["target"], p["iters"], p["smooth"], p.get("ao",0)))
            f.write(v.astype("<f4").tobytes()); f.write(t.astype("<u4").tobytes()); f.write(m.astype("u1").tobytes())
    subprocess.run([exe, tmp+".in", tmp+".out"], check=True)
    b = open(tmp+".out","rb").read(); o = 4
    for p in parts:
        nv, nt = struct.unpack_from("<II", b, o); o += 8
        p["v"] = np.frombuffer(b, "<f4", nv*3, o).reshape(-1,3); o += nv*12
        p["n"] = np.frombuffer(b, "<f4", nv*3, o).reshape(-1,3); o += nv*12
        p["t"] = np.frombuffer(b, "<u4", nt*3, o).reshape(-1,3); o += nt*12
        p["m"] = np.frombuffer(b, "u1", nv, o); o += nv
        p["ao"] = np.frombuffer(b, "u1", nv, o); o += nv
    os.remove(tmp+".in"); os.remove(tmp+".out")
def oct8(n):
    n = n / np.maximum(1e-9, np.abs(n).sum(1, keepdims=True)); xy = n[:,:2].copy(); neg = n[:,2] < 0
    s = np.where(xy >= 0, 1.0, -1.0); w = (1-np.abs(xy[:,::-1]))*s; xy[neg] = w[neg]
    return np.clip(np.round(xy*127), -127, 127).astype(np.int8)
def zz(d): return ((d << 1) ^ (d >> 31)).astype(np.uint32)
def varint(a):
    a = a.astype(np.uint32); out = np.zeros((len(a),5), np.uint8); n = np.ones(len(a), int); x = a.copy()
    for k in range(5):
        out[:,k] = x & 0x7f; x >>= 7; more = x > 0
        if not more.any(): break
        out[more,k] |= 0x80; n[more] += 1; x = np.where(more, x, 0)
    mask = np.arange(5)[None,:] < n[:,None]; return out[mask]
def hiwater(t):
    """codes = highest_seen+1 - index; 0 means a brand new vertex."""
    f = t.reshape(-1).astype(np.int64); hw = np.maximum.accumulate(f); prev = np.concatenate([[-1], hw[:-1]])
    return (prev + 1 - f).astype(np.uint32)
def pack_layer(parts, path):
    org = np.min([p["v"].min(0) for p in parts], 0)
    P, N, M, A, I, meta, vo, io = [], [], [], [], [], [], 0, 0
    for p in parts:
        q = np.round((p["v"]-org)/STEP).astype(np.int32); assert q.max() < 65536
        P.append(q); N.append(oct8(p["n"])); M.append(p["m"]); A.append(p["ao"] & 0xfc); I.append(p["t"].astype(np.int64)+vo)
        meta.append([vo, len(q), io, p["t"].size]); vo += len(q); io += p["t"].size
    P, N, M, A, I = map(np.concatenate, (P, N, M, A, I))
    d = np.diff(P, axis=0, prepend=np.zeros((1,3), np.int32)).astype(np.int16).astype(np.int32); z = zz(d)
    nd = np.diff(N.astype(np.int16), axis=0, prepend=np.zeros((1,2), np.int16)).astype(np.uint8)
    code = varint(hiwater(I))
    raw = b"".join([struct.pack("<III", vo, io, len(code))] + [(z[:,k] & 255).astype(np.uint8).tobytes() + (z[:,k] >> 8).astype(np.uint8).tobytes() for k in range(3)] + [nd[:,0].tobytes(), nd[:,1].tobytes(), M.tobytes(), A.tobytes(), code.tobytes()])
    # deltas wrap modulo 65536, so the zigzag code always fits in 16 bits
    assert (z < 65536).all()
    gz = gzip.compress(raw, 9, mtime=0); open(path, "wb").write(gz)
    return dict(origin=[float(x) for x in org], step=STEP, verts=int(vo), indices=int(io), bytes=len(gz)), meta
