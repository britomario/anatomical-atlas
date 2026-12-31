"""Minimal reader for FBX 7.4 binary files: node tree with decoded arrays."""
import struct, zlib
import numpy as np

class Node:
    __slots__ = ("name", "props", "kids")
    def __init__(self, name, props, kids):
        self.name, self.props, self.kids = name, props, kids
    def get(self, name):
        for k in self.kids:
            if k.name == name:
                return k
    def all(self, name):
        return [k for k in self.kids if k.name == name]

ARR = {b"f": ("<f4", 4), b"d": ("<f8", 8), b"l": ("<i8", 8), b"i": ("<i4", 4), b"b": ("<u1", 1)}

def _props(buf, p, n):
    out = []
    for _ in range(n):
        t = buf[p:p+1]; p += 1
        if t == b"Y": out.append(struct.unpack_from("<h", buf, p)[0]); p += 2
        elif t == b"C": out.append(bool(buf[p])); p += 1
        elif t == b"I": out.append(struct.unpack_from("<i", buf, p)[0]); p += 4
        elif t == b"F": out.append(struct.unpack_from("<f", buf, p)[0]); p += 4
        elif t == b"D": out.append(struct.unpack_from("<d", buf, p)[0]); p += 8
        elif t == b"L": out.append(struct.unpack_from("<q", buf, p)[0]); p += 8
        elif t in ARR:
            cnt, enc, clen = struct.unpack_from("<III", buf, p); p += 12
            dt, sz = ARR[t]
            raw = buf[p:p+clen] if enc else buf[p:p+cnt*sz]
            p += clen if enc else cnt*sz
            if enc: raw = zlib.decompress(raw)
            out.append(np.frombuffer(raw, dtype=dt, count=cnt))
        elif t in (b"S", b"R"):
            ln = struct.unpack_from("<I", buf, p)[0]; p += 4
            raw = buf[p:p+ln]; p += ln
            out.append(raw if t == b"R" else raw.decode("utf-8", "replace"))
        else:
            raise ValueError(t)
    return out, p

def _node(buf, p):
    end, nprops, plen, nlen = struct.unpack_from("<IIIB", buf, p)
    if end == 0: return None, p + 13
    p += 13
    name = buf[p:p+nlen].decode(); p += nlen
    props, _ = _props(buf, p, nprops); p += plen
    kids = []
    while p < end:
        k, p = _node(buf, p)
        if k is None: break
        kids.append(k)
    return Node(name, props, kids), end

def load(path):
    buf = open(path, "rb").read()
    assert buf[:18] == b"Kaydara FBX Binary"
    ver = struct.unpack_from("<I", buf, 23)[0]
    assert ver < 7500, ver
    p, roots = 27, []
    while True:
        k, p = _node(buf, p)
        if k is None: break
        roots.append(k)
    return Node("root", [ver], roots)
