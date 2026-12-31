"""Step 2 helpers for make.py. Build indexed surfaces and save the mesh groups in Saved/ForestQueen."""
import json
from pathlib import Path
from collections import defaultdict

import numpy as np
from numpy import pi, sin, cos, exp, sqrt
from scipy.interpolate import CubicSpline, PchipInterpolator

OUT = Path(__file__).resolve().parents[2] / 'Saved/ForestQueen'
MPFB = {
    'Skin': 'skins/toigo_light_skin_with_natural_makeup/young_lightskinned_female_diffuse4.png',
    'Iris': 'eyes/materials/bluegreen_eye.png',
    'Brows': 'eyebrows/eyebrow009/eyebrow009.png',
    'Lashes': 'eyelashes/eyelashes03/eyelashes03.png',
}
# Colour in sRGB, metalness, roughness.
FINISH = {
    'Skin': ('ffffff', 0, .48), 'Iris': ('ffffff', 0, .2),
    'Brows': ('694637', 0, .62), 'Lashes': ('332322', 0, .6),
    'Silk': ('f7e7c8', .08, .43), 'Satin': ('b6cba4', .15, .42),
    'Pine': ('11473f', .16, .42), 'Jade': ('24755b', .26, .34),
    'Moss': ('71904e', .36, .38), 'Velvet': ('092f30', .08, .52),
    'Gold': ('edb863', .84, .27), 'Gilt': ('ffe2a0', .78, .23),
    'Bronze': ('ab662d', .76, .32), 'Opal': ('c7fff3', .28, .2),
    'Beryl': ('0bba94', .43, .18),
    'Honey': ('c38b50', .12, .43), 'Pearl': ('fbe0aa', .12, .36),
    'Flax': ('eac186', .10, .38), 'Root': ('946337', .10, .47),
}
groups = defaultdict(list)
def add(group, mat, vertices, faces, uv=None, flat=False):
    v = np.asarray(vertices).reshape(-1, 3)
    f = np.asarray(faces, dtype=np.int32)
    assert np.isfinite(v).all() and f.min() >= 0 and f.max() < len(v)
    if uv is None:
        uv = v[:, [0, 2]][f] * .04
    groups[group].append((mat, v, f, np.reshape(uv, (-1, 2)), flat))

def write():
    data = {}
    for group, items in groups.items():
        vo, fo, co, uo, mo, so = [], [], [], [], [], []
        offset = 0
        for mat, verts, faces, uv, flat in items:
            vo.append(verts)
            fo.append(faces.ravel() + offset)
            co.append(np.full(len(faces), faces.shape[1], dtype=np.int32))
            mo.append(np.full(len(faces), list(FINISH).index(mat), dtype=np.int32))
            so.append(np.full(len(faces), not flat))
            uo.append(uv)
            offset += len(verts)
        for k, a in zip(('v', 'f', 'c', 'uv', 'm', 'smooth'), (vo, fo, co, uo, mo, so)):
            data[group + '_' + k] = np.concatenate(a)
        print(group, offset, 'vertices')
    np.savez(OUT / 'shape.npz', **data)
    (OUT / 'palette.json').write_text(json.dumps(dict(groups=list(groups), materials=FINISH, textures=MPFB), indent=2))

def unit(a):
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1.e-9)

def line(p, n=32):
    p = np.array(p, float)
    return CubicSpline(np.linspace(0, 1, len(p)), p, bc_type='natural')(np.linspace(0, 1, n))

def grid(g, m, points, closed=False, flip=False):
    h, w, _ = points.shape
    i = np.arange((h-1)*w).reshape(h-1, w)
    j = np.roll(i, -1, axis=1)
    if not closed:
        i, j = i[:, :-1], j[:, :-1]
    f = np.stack((i,j,j+w,i+w), axis=-1).reshape(-1,4)
    if flip:
        f = f[:, ::-1]
    uv = np.stack(np.meshgrid(np.linspace(0, 1, w), np.linspace(0, 1, h)), -1).reshape(-1, 2)
    u = uv[f]
    if closed:
        mask = np.ptp(u[:,:,0], axis=1) > .8
        u[mask,:,0] = np.where(u[mask,:,0] == 0, 1, u[mask,:,0])
    add(g, m, points, f, u)

def tube(g, m, p, r, n=24, sides=7, ratio=1., axis=(0,-1,0)):
    a = line(p, n) if n else np.array(p)
    t = unit(np.gradient(a, axis=0))
    # Parallel transport avoids twists on hanging cords and curling branches.
    start = np.cross(axis, t[0])
    if np.linalg.norm(start) < .05:
        start = np.cross([0,0,1], t[0])
    x = np.empty_like(t)
    x[0] = unit(start)
    for i in range(1, len(t)):
        v = t[i-1] + t[i]
        x[i] = x[i-1] - v*(v@x[i-1])/max(v@t[i], 1e-6)
    y = np.cross(t,x)
    if np.ndim(r):
        r = np.interp(np.linspace(0,1,len(t)), np.linspace(0,1,len(r)), r)[:,None,None]
    ang = np.arange(sides)*2*pi/sides
    v = a[:,None,:] + r*(cos(ang)[:,None]*x[:,None,:] + ratio*sin(ang)[:,None]*y[:,None,:])
    grid(g,m,v,True)
    return v

def jewel(g, p, size, m='Beryl', trim=True):
    p = np.array(p)
    a = np.arange(8)*pi/4
    def cut(r, depth):
        rings = np.array([np.stack((sin(a)*r*s, np.full_like(a,d+depth), cos(a)*s), -1)
                          for s,d in ((.12,.68),(.97,.14),(1,-.1),(.58,-.83),(.045,-1))])
        return p + rings*np.array(size)*[1,1,r]
    if trim:
        rim = cut(1.24,.40)
        grid(g, 'Gold', rim, True, True)
        tube(g, 'Gilt', np.vstack((rim[2],rim[2,0])), size[0]*.12, 0, 6)
    gem = cut(1, -.12)
    i = np.arange(32)
    j = i//8*8 + (i+1)%8
    add(g, m, gem, np.stack((i, i+8, j+8, j), -1), flat=True)
    add(g, m, gem, [[j+32,i+32,32] for i,j in zip(range(1,7), range(2,8))], flat=True)

def leaf(g, p, width, m='Jade', edge=True, normal=(0,-1,0), n=13, rib=True):
    """A folded lanceolate blade. The midrib and turned edges follow its curved surface."""
    a = line(p,n)
    t = unit(np.gradient(a,axis=0))
    u = unit(np.cross(t, normal))
    b = unit(np.cross(u,t))
    s = np.linspace(.0001,.9999,n)
    w = width * sin(pi*s)**.74 * (.7 + .6*s)
    x = np.array([-1,-.62,-.13,0,.13,.62,1])
    v = (a[:,None] + (w[:,None]*x)[:,:,None]*u[:,None] +
         (w[:,None]*(.24*(1-abs(x))**2+.07*x**2))[:,:,None]*b[:,None])
    grid(g, m, v)
    if edge:
        for i in (0, -1):
            tube(g, 'Gold', v[:,i], [.028, min(.11,width*.085),.02], 0, 5)
    if rib:
        tube(g, 'Gilt' if edge else 'Gold', v[:,3], [min(.13,width*.125),min(.082,width*.08),.012], 0, 5)
    return v

