"""Makes the weapons of the war-mode princess from the owner's files (runs from outside, a few seconds).

    python figure/war_arms.py    -> ../sources/warrior/sword.glb, crescent.glb, bow.glb, arrow.glb and Saved/warrior/arms.json; then battle/bring.py brings them into Unreal

Reads ../sources/warrior/
  forest.glb      the owner's "forest warrior princess": only her sword is taken, out of her hand. The part of the handle that her
                  fist hid is made new. The owner chose it on 2 January 2027 instead of the blue sword from blades.glb.
  blades.glb      a drawing sheet in 3D: a sword with a second blade fused to it, and thin side views. Only the second blade is
                  used, cut off and closed; the princess throws it.
  bow_model.glb   without colours. Its string is left out; the game draws it, so that it can be pulled.
Sword and bow are painted like the princess: pale steel, bronze, bark, green leather. A roughness above 1 means metal. Every weapon stands upright with the grip at zero; centimetres are only used in arms.json."""

import json
import struct
import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.sparse import coo_matrix, diags
from scipy.sparse.csgraph import connected_components

sys.path.insert(0, str(Path(__file__).resolve().parent))
HERE = Path(__file__).resolve().parents[1]
SOURCE = HERE.parent / "sources/warrior"
SEAM = np.array([(-.2095, .76), (-.2095, .737), (-.2105, .731), (-.2135, .722), (-.2165, .712), (-.2205, .702), (-.2260, .694), (-.2275, .684), (-.2275, .64)])      # between the two blades, x and height
LONG = dict(sword=170.0, crescent=118.0, bow=135.0)              # cm for the model's height of 1
GRIP = dict(crescent=(-.205, .68, 0), bow=(-.098, .5, 0))


def read(file):
    data = memoryview(file.read_bytes())
    size = struct.unpack("<I", data[12:16])[0]
    g, blob = json.loads(bytes(data[20:20 + size])), data[28 + size:]

    def get(i):
        a = g["accessors"][i]
        n, kind = {"SCALAR": 1, "VEC2": 2, "VEC3": 3}[a["type"]], {5126: "<f4", 5125: "<u4", 5123: "<u2"}[a["componentType"]]
        return np.frombuffer(blob, kind, a["count"] * n, g["bufferViews"][a["bufferView"]].get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, n)
    p = g["meshes"][0]["primitives"][0]
    has = p["attributes"]
    pictures = []
    for i in g.get("images", []):
        v = g["bufferViews"][i["bufferView"]]
        pictures.append(bytes(blob[v.get("byteOffset", 0):v.get("byteOffset", 0) + v["byteLength"]]))
    return get(has["POSITION"]), get(has["NORMAL"]), get(has["TEXCOORD_0"]) if "TEXCOORD_0" in has else None, get(p["indices"]).reshape(-1, 3), pictures


def joined(points):
    k = np.round(points / 2e-6).astype("i8") + 2 ** 20
    _, first, same = np.unique(k[:, 0] << 42 | k[:, 1] << 21 | k[:, 2], return_index=True, return_inverse=True)
    return first, same.ravel()


def write(file, name, points, normals, uv, faces, pictures):
    """A GLB with one thing; uv may have four columns (two sets), then it needs no pictures."""
    views, rows, blob = [], [], bytearray()

    def add(data, target=None):
        views.append(dict(buffer=0, byteOffset=len(blob), byteLength=len(data), **(dict(target=target) if target else {})))
        blob.extend(data + b"\0" * (-len(data) % 4))
        return len(views) - 1

    def row(a, kind, shape, target, **more):
        rows.append(dict(bufferView=add(a.tobytes(), target), componentType=kind, count=len(a) if shape != "SCALAR" else a.size, type=shape, **more))
        return len(rows) - 1
    points = points.astype("<f4")
    has = dict(POSITION=row(points, 5126, "VEC3", 34962, min=points.min(0).tolist(), max=points.max(0).tolist()), NORMAL=row(normals.astype("<f4"), 5126, "VEC3", 34962))
    for k in range(0, uv.shape[1], 2):
        has[f"TEXCOORD_{k // 2}"] = row(uv[:, k:k + 2].astype("<f4"), 5126, "VEC2", 34962)
    mesh = dict(name=name, primitives=[dict(attributes=has, indices=row(faces.astype("<u4"), 5125, "SCALAR", 34963), material=0)])
    g = dict(asset=dict(version="2.0"), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(name=name, mesh=0)], meshes=[mesh], accessors=rows, bufferViews=views, materials=[dict(name=name)])
    if pictures:
        g["images"] = [dict(name=name + n, bufferView=add(p), mimeType="image/png" if p[:4] == b"\x89PNG" else "image/jpeg") for n, p in zip(("Color", "Rough", "Normal"), pictures)]
        g["textures"] = [dict(source=i) for i in range(3)]
        g["materials"][0] |= dict(pbrMetallicRoughness=dict(baseColorTexture=dict(index=0), metallicRoughnessTexture=dict(index=1)), normalTexture=dict(index=2))
    g["buffers"] = [dict(byteLength=len(blob))]
    text = json.dumps(g).encode()
    text += b" " * (-len(text) % 4)
    file.write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(text) + len(blob)) + struct.pack("<I4s", len(text), b"JSON") + text + struct.pack("<I4s", len(blob), b"BIN\0") + blob)


def blades():
    points, normals, uv, faces, pictures = read(SOURCE / "blades.glb")
    first, same = joined(points)
    t = same[faces]
    _, piece = connected_components(coo_matrix((np.ones(2 * len(t)), (t[:, :2].ravel(), t[:, 1:].ravel())), shape=(len(first),) * 2), directed=False)
    piece = piece[t[:, 0]]
    faces = faces[piece == np.bincount(piece).argmax()]                                            # the rest are side views of the same things
    middle = points[faces].mean(1)
    high = middle[:, 1]
    second = (high > .642) & (middle[:, 0] > np.interp(-high, -SEAM[:, 1], SEAM[:, 0])) & ~((high > .745) & (middle[:, 0] < -.212) & (high < .895))
    second |= high > .895
    t = same[faces]
    edge = np.stack([t, np.roll(t, -1, 1)], -1)
    key = edge.min(-1).astype("i8") * len(first) + edge.max(-1)
    both = np.intersect1d(key[second], key[~second])                                               # edges where the two blades hang together
    print(f"second blade {second.sum()} triangles, it hung on the old sword at {len(both)} edges")
    for name, mine in (("crescent", second),):
        rim = np.isin(key, both) & mine[:, None]
        corner = np.stack([faces, np.roll(faces, -1, 1)], -1)[rim]                                     # open edges of this side, closed towards their middle
        p, n, u = points, normals, uv
        out = corner[:, 0]
        way = np.array([-1., .35, 0])
        new = lambda v, m: np.r_[v, v[corner[:, 0]], v[corner[:, 1]], [m]]
        p, u = new(p, p[out].mean(0)), new(u, u[out].mean(0))
        n = np.r_[n, np.tile(way / np.linalg.norm(way), (2 * len(corner) + 1, 1))]
        k = len(points) + np.arange(len(corner))
        cap = np.stack([k + len(corner), k, np.full(len(k), len(p) - 1)], 1)
        used, f = np.unique(np.r_[faces[mine], cap], return_inverse=True)
        write(SOURCE / f"{name}.glb", name.capitalize(), (p[used] - GRIP[name]) * LONG[name] / 100, n[used], u[used], f.reshape(-1, 3), pictures)


step = lambda v, a, b: (lambda u: u * u * (3 - 2 * u))(np.clip((v - a) / (b - a), 0, 1))
mix = lambda a, b, w: a + (b - a) * np.asarray(w)[:, None]


def relief(p, t, size):
    """Directions of the surface, and how much every point is a ridge or a hollow. size: mm for one unit."""
    vn = np.zeros_like(p)
    flat = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
    for k in range(3):
        np.add.at(vn, t[:, k], flat)
    vn /= np.linalg.norm(vn, axis=1, keepdims=True) + 1e-12
    e = np.r_[t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]
    near = coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(len(p),) * 2).tocsr()
    near = diags(1 / np.maximum(np.asarray(near.sum(1)).ravel(), 1)) @ near

    def soft(v, n):
        for _ in range(n):
            v = .3 * v + .7 * (near @ v)
        return v
    fine, wide = ((soft(p, 6) - p) * vn).sum(1) * size, ((soft(p, 40) - p) * vn).sum(1) * size
    return vn, soft, step(-(fine - soft(fine, 12)), .08, .5), np.clip(step(fine, .05, .5) * .6 + step(wide, .2, 2) * .6, 0, 1)


def grain(p, cell, long, seed):
    g = gaussian_filter(np.random.default_rng(seed).standard_normal((64, 24, 64)), .7, mode="wrap")
    return map_coordinates(g / g.std(), np.stack([p[:, 0] / cell % 64, p[:, 1] / long % 24, p[:, 2] / cell % 64]), order=1, mode="wrap")


def sword():
    """Out of her hand: blade, guard and a stump of the handle below the fist, the rest of the handle and the pommel above it."""
    points, _, _, faces, _ = read(SOURCE / "forest.glb")
    first, same = joined(points)
    p, t = points[first].astype("f8"), same[faces]
    q = p[t].mean(1)
    near = (q[:, 0] < -.02) & (q[:, 1] < .62) & (q[:, 1] > .05) & (q[:, 2] > -.02)
    t, q = t[near], q[near]
    blade = (q[:, 0] < -.11 - (.44 - q[:, 1]) * .41) & (q[:, 1] < .43)                             # free of the cloak
    c = q[blade]
    way, across, _ = np.linalg.svd(c - c.mean(0), full_matrices=False)[2]
    hold = np.array([.0475, .0595]) / np.hypot(.0475, .0595)                                     # the handle as seen from the front
    s = (q[:, :2] - [-.122, .478]) @ hold
    off = np.abs((q[:, :2] - [-.122, .478]) @ [hold[1], -hold[0]])
    low, high = (s > -.012) & (s < .0005) & (off < .0125) & (q[:, 2] > .03) & (q[:, 2] < .08), (s > .064) & (s < .080) & (off < .0125)
    a, b = q[low].mean(0), (lambda v: (v.min(0) + v.max(0)) / 2)(q[high & (q[:, 2] > .01) & (q[:, 2] < .07)])
    axis = (b - a) / np.linalg.norm(b - a)                                                         # from the blade to the pommel
    along = (q - a) @ axis
    far = np.linalg.norm(q - a - along[:, None] * axis, axis=1)
    end = (b - a) @ axis
    below = (along < .004) & ((far < .065) | blade) & ((along < .002) | (far < .0135))
    above = (along > end - .004) & (far < np.where(along < end + .016, .0125, .030)) & (along < end + .075)
    mine = below | above
    link = t[mine]
    _, piece = connected_components(coo_matrix((np.ones(2 * len(link)), (link[:, :2].ravel(), link[:, 1:].ravel())), shape=(len(p),) * 2), directed=False)
    size = np.bincount(piece[link[:, 0]])
    close = np.full(len(size), 9.)
    np.minimum.at(close, piece[link[:, 0]], far[mine])
    good = (size[piece[link[:, 0]]] > 1500) & (close[piece[link[:, 0]]] < .0105)                      # crumbs of hand and armour go
    link = link[good]
    used, f = np.unique(link, return_inverse=True)
    f = f.reshape(-1, 3)
    up = -axis
    right = across - up * (across @ up)                                                             # its back; the edge lies on the other side
    right /= np.linalg.norm(right)
    turn = np.stack([right, up, np.cross(right, up)])
    fist = a + axis * end * .52
    v = (p[used] - fist) @ turn.T
    r0, r1 = (np.median(np.linalg.norm(((q - fist) @ turn.T)[m & (np.abs(along - at) < .004)][:, [0, 2]] - np.median(((q - fist) @ turn.T)[m & (np.abs(along - at) < .004)][:, [0, 2]], 0), axis=1)) for m, at in ((below, 0), (above, end)))
    y0, y1 = (a - fist) @ turn[1] + .012, (b - fist) @ turn[1] - .0125                             # the new handle reaches a little into both parts
    ends = [np.median(v[(np.abs(v[:, 1] - y) < .006) & (np.hypot(v[:, 0], v[:, 2]) < .014)][:, [0, 2]], 0) for y in ((a - fist) @ turn[1], (b - fist) @ turn[1])]
    rows, sides = 150, 48
    u, w = np.meshgrid(np.linspace(0, 1, rows), np.linspace(0, 2 * np.pi, sides, endpoint=False), indexing="ij")
    wrap = np.abs(((u * 11 + w / (2 * np.pi)) % 1) - .5) * 2                                         # a band of leather wound around it
    r = (r0 * (1 - u) + r1 * u) * (1.0 + .09 * np.sin(np.pi * u)) + .0007 * (1 - wrap ** 6) - .0003
    tube = np.stack([ends[0][0] * (1 - u) + ends[1][0] * u + r * np.cos(w), y0 * (1 - u) + y1 * u, ends[0][1] * (1 - u) + ends[1][1] * u + r * np.sin(w)], -1).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(rows - 1), np.arange(sides), indexing="ij")
    c0, c1, c2, c3 = i * sides + j, i * sides + (j + 1) % sides, (i + 1) * sides + j, (i + 1) * sides + (j + 1) % sides
    skin = np.concatenate([np.stack([c0, c1, c2], -1).reshape(-1, 3), np.stack([c1, c3, c2], -1).reshape(-1, 3)])
    full = lambda n, *c: np.tile(np.array(c, float), (n, 1))
    n = len(v)
    vn, soft, ridge, hollow = relief(v, f, 1700)
    high = v[:, 1]
    guard, tip = (a - fist) @ turn[1], high.max()
    steel = mix(full(n, 186, 196, 190), full(n, 112, 130, 120), hollow)
    steel = mix(steel, full(n, 236, 242, 232), np.clip(ridge + .35 * step(high, tip - .05, tip), 0, 1))
    steel *= (1 + .025 * grain(v, .0012, .02, 3))[:, None]
    bronze = mix(mix(full(n, 138, 112, 66), full(n, 56, 72, 38), hollow), full(n, 218, 192, 128), .95 * ridge)
    vine = step(-high, -(guard + .085), -(guard + .045))                                             # the vines run out on the blade
    vine = np.clip(vine + .9 * ridge * step(-high, -(guard + .125), -(guard + .06)), 0, 1)
    colour = soft(mix(steel, bronze, np.where(high < 0, 1, vine)), 1)
    rough = np.where(high < 0, .36, .22 + .16 * vine) + .12 * hollow
    tn, _, _, _ = relief(tube, skin, 1700)
    band = (1 - wrap ** 4).reshape(-1)
    leather = mix(full(len(tube), 30, 46, 26), full(len(tube), 74, 98, 54), band) * (1 + .05 * grain(tube, .0015, .004, 9))[:, None]
    uv = np.r_[np.c_[np.clip(colour / 255, 0, 1), 1.02 + np.clip(rough, .05, .9)], np.c_[np.clip(leather / 255, 0, 1), np.full(len(tube), .68)]]
    write(SOURCE / "sword.glb", "Sword", np.r_[v, tube] * LONG["sword"] / 100, np.r_[vn, tn], uv, np.r_[f, skin + n], None)
    cm = LONG["sword"]
    print(f"sword: {len(f)} triangles out of her hand, {len(skin)} new for the handle; {tip * cm:.0f} cm of blade and guard above the fist, {-high.min() * cm:.0f} cm below")
    top = v[high > tip - .004].mean(0)
    return [[0, round(float((guard + .03) * cm), 1), 0], (top * cm).round(1).tolist()]


def bow():
    points, _, _, faces, _ = read(SOURCE / "bow_model.glb")
    first, same = joined(points)
    p, t = points[first].astype("f8"), same[faces]
    x, y, z = p.T
    string = (x > .098) & (np.abs(y - .5) < .405) & (np.abs(z) < .012)
    rope = string[t].all(1)
    vn, soft, ridge, hollow = relief(p, t, 1500)
    full = lambda *c: np.tile(np.array(c, float), (len(p), 1))
    wood = mix(full(112, 88, 56), full(54, 42, 26), hollow)
    wood = mix(wood, full(84, 104, 54), .55 * step(np.abs(y - .5), .22, .47)) * (1 + .09 * grain(p, .003, .05, 4))[:, None]           # greener towards the tips
    wood = mix(wood, full(204, 190, 142), .9 * ridge)
    bronze = mix(mix(full(138, 112, 66), full(56, 72, 38), hollow), full(218, 192, 128), .9 * ridge)
    grip = mix(mix(full(58, 84, 46), full(28, 44, 24), hollow), full(168, 170, 116), .8 * ridge)
    metal = (np.hypot(x + .098, np.abs(y - .5) - .17) < .024) | (np.abs(y - .5) < .035)
    hold = (np.abs(y - .5) < .14) & ~metal
    c = np.where(metal[:, None], bronze, np.where(hold[:, None], grip, wood))
    uv = np.c_[np.clip(soft(c, 1) / 255, 0, 1), np.where(metal, 1.38, np.where(hold, .7, .55))]
    write(SOURCE / "bow.glb", "Bow", (p - GRIP["bow"]) * LONG["bow"] / 100, vn, uv, t[~rope], None)
    ends = np.array([[p[string][:, 0].mean(), v, 0] for v in (.904, .096)])
    return [((q - GRIP["bow"]) * LONG["bow"]).round(2).tolist() for q in ends], int(rope.sum())


def arrow():
    """A slim shaft with a steel leaf as its point and three green leaves as feathers; it flies along its own up axis, the point at zero."""
    points, faces, colour = [], [], []

    def add(p, f, c, rough):
        faces.extend((np.array(f) + sum(map(len, points))).tolist())
        points.append(np.array(p, "f8"))
        colour.append(np.tile([*np.array(c) / 255, rough], (len(p), 1)))
    ring = lambda y, r, n=10: [(r * np.cos(a), y, r * np.sin(a)) for a in np.linspace(0, 2 * np.pi, n, endpoint=False)]
    n = 10
    add(ring(-78, .38) + ring(-7, .38), [q for i in range(n) for q in ((i, n + i, (i + 1) % n), ((i + 1) % n, n + i, n + (i + 1) % n))], (122, 96, 60), .6)
    w = np.array([(0, 0, 0), (1.5, -4.2, 0), (0, -9, 0), (-1.5, -4.2, 0), (0, -4.2, .45), (0, -4.2, -.45)])
    add(w, [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (0, 5, 1), (1, 5, 2), (2, 5, 3), (3, 5, 0)], (214, 224, 212), 1.22)
    for a in np.radians([90, 210, 330]):
        d = np.array([np.cos(a), 0, np.sin(a)])
        add([d * .3 + [0, -62, 0], d * 2.6 + [0, -68, 0], d * 2.9 + [0, -76, 0], d * .3 + [0, -74, 0]], [(0, 1, 2), (0, 2, 3), (2, 1, 0), (3, 2, 0)], (84, 124, 54), .7)
    p, f, c = np.concatenate(points), np.array(faces), np.concatenate(colour)
    flat = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]])                                # every triangle with points of its own: sharp edges
    flat /= np.linalg.norm(flat, axis=1, keepdims=True) + 1e-9
    write(SOURCE / "arrow.glb", "Arrow", p[f].reshape(-1, 3) / 100, np.repeat(flat, 3, 0), c[f].reshape(-1, 4), np.arange(len(f) * 3).reshape(-1, 3), None)


if __name__ == "__main__":
    blades()
    arrow()
    edge = sword()
    ends, n = bow()
    (HERE / "Saved/warrior").mkdir(parents=True, exist_ok=True)
    (HERE / "Saved/warrior/arms.json").write_text(json.dumps(dict(string=ends, sword=edge)))        # right, up, front; cm from the grip
    print("bow: string of", n, "triangles left out, its ends", ends, "; sword edge from", *edge)
