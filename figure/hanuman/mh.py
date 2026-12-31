"""Reads the free (CC0) MakeHuman base mesh, its shape targets and its bone weights, and subdivides meshes.
Coordinates here are Blender's: x = the figure's left, -y = front, z = up, metres."""
import gzip, json, os
from pathlib import Path
import numpy as np
import scipy.sparse as sp

HERE = Path(__file__).resolve().parent
WORK = Path(os.environ.get("HANUMAN_WORK", HERE.parents[2] / "sources" / "hanuman_new"))
CACHE = WORK / "cache"
MPFB = Path(os.environ["APPDATA"]) / "Blender Foundation/Blender/5.3/extensions/blender_org/mpfb/data"
BODY = 13380          # the first vertices are the body, the rest are helpers


def turn(p):
    return np.stack([p[..., 0], -p[..., 2], p[..., 1]], -1) * 0.1


def base():
    f = CACHE / "base.npz"
    if not f.exists():
        v, vt, faces, uvs = [], [], [], []
        for line in open(MPFB / "3dobjs/base.obj"):
            t = line.split()
            if not t:
                continue
            if t[0] == "v":
                v.append([float(x) for x in t[1:4]])
            elif t[0] == "vt":
                vt.append([float(x) for x in t[1:3]])
            elif t[0] == "f":
                c = [x.split("/") for x in t[1:]]
                if len(c) == 3:
                    c.append(c[2])
                faces.append([int(x[0]) - 1 for x in c])
                uvs.append([int(x[1]) - 1 for x in c])
        np.savez(f, v=np.array(v), vt=np.array(vt), f=np.array(faces), ft=np.array(uvs))
    d = np.load(f)
    return d["v"], d["vt"], d["f"], d["ft"]


def target(name, count=19158):
    """Offsets of one shape target, in MakeHuman's own axes and decimetres."""
    out = np.zeros((count, 3))
    with gzip.open(MPFB / "targets" / (name + ".target.gz"), "rt") as h:
        for line in h:
            t = line.split()
            if len(t) == 4 and not line.startswith("#"):
                out[int(t[0])] = [float(x) for x in t[1:]]
    return out


def joints(v):
    g = json.load(open(MPFB / "mesh_metadata/basemesh_vertex_groups.json"))
    out = {}
    for k, r in g.items():
        if k.startswith("joint-"):
            out[k[6:]] = v[r[0][0]:r[0][1] + 1].mean(0)
    return out


def weights():
    d = json.load(open(MPFB / "rigs/standard/weights.default.json"))["weights"]
    names = list(d)
    w = np.zeros((BODY, len(names)), np.float32)
    for j, n in enumerate(names):
        for i, x in d[n]:
            if i < BODY:
                w[i, j] = x
    w /= np.maximum(w.sum(1, keepdims=True), 1e-9)
    return names, w


def mirror_index(v):
    """For each vertex the vertex on the other side."""
    from scipy.spatial import cKDTree
    d, i = cKDTree(v).query(v * [-1, 1, 1])
    return i


def subdivide(f, n, smooth=True):
    """One step of Catmull-Clark (or plain halving) as a matrix: new = S @ old. Quads only."""
    m = len(f)
    a = f.reshape(-1)
    b = np.roll(f, -1, 1).reshape(-1)
    lo, hi = np.minimum(a, b), np.maximum(a, b)
    key = lo.astype(np.int64) * n + hi
    u, inv, cnt = np.unique(key, return_inverse=True, return_counts=True)
    e = len(u)
    eu, ev = (u // n).astype(int), (u % n).astype(int)
    fe = inv.reshape(-1, 4)
    F = sp.csr_matrix((np.full(4 * m, 0.25), (np.repeat(np.arange(m), 4), a)), (m, n))
    mid = sp.csr_matrix((np.full(2 * e, 0.5), (np.tile(np.arange(e), 2), np.r_[eu, ev])), (e, n))
    if smooth:
        inner = cnt == 2
        EF = sp.csr_matrix((np.full(4 * m, 0.5), (inv, np.repeat(np.arange(m), 4))), (e, m))
        E = sp.diags(np.where(inner, 0.5, 1.0)) @ mid + sp.diags(np.where(inner, 0.5, 0.0)) @ (EF @ F)
        VF = sp.csr_matrix((np.ones(4 * m), (a, np.repeat(np.arange(m), 4))), (n, m))
        val = np.asarray(VF.sum(1)).ravel()
        VE = sp.csr_matrix((np.ones(2 * e), (np.r_[eu, ev], np.tile(np.arange(e), 2))), (n, e))
        ne = np.asarray(VE.sum(1)).ravel()
        k = np.maximum(val, 1)
        V = sp.diags(1 / k ** 2) @ VF @ F + sp.diags(2 / (k * np.maximum(ne, 1))) @ VE @ mid + sp.diags((k - 3) / k)
        rim = np.zeros(n, bool)
        rim[eu[~inner]] = rim[ev[~inner]] = True
        if rim.any():
            bad = np.where(~inner)[0]
            R = sp.csr_matrix((np.full(2 * len(bad), 0.25), (np.r_[eu[bad], ev[bad]], np.tile(bad, 2))), (n, e)) @ mid + sp.identity(n) * 0.5
            V = sp.diags((~rim).astype(float)) @ V + sp.diags(rim.astype(float)) @ R
        V = sp.diags((val > 0).astype(float)) @ V + sp.diags((val == 0).astype(float))
    else:
        E, V = mid, sp.identity(n)
    S = sp.vstack([V, E, F]).tocsr()
    c = n + e + np.arange(m)
    q = np.stack([np.stack([f[:, i], n + fe[:, i], c, n + fe[:, i - 1]], 1) for i in range(4)], 1).reshape(-1, 4)
    return S, q


def normals(v, f):
    a = np.cross(v[f[:, 2]] - v[f[:, 0]], v[f[:, 3]] - v[f[:, 1]])
    n = np.zeros_like(v)
    for i in range(3):
        n[:, i] = np.bincount(f.reshape(-1), np.repeat(a[:, i], 4), len(v))
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def laplace(f, n):
    """Average of the neighbours, as a matrix."""
    a, b = f.reshape(-1), np.roll(f, -1, 1).reshape(-1)
    A = sp.csr_matrix((np.ones(len(a) * 2), (np.r_[a, b], np.r_[b, a])), (n, n))
    A.data[:] = 1
    d = np.asarray(A.sum(1)).ravel()
    return sp.diags(1 / np.maximum(d, 1)) @ A
