"""Gives the owner's two monsters their skeletons (runs from outside, about a minute each).

    python figure/monster_bones.py [Ghoul] [Undead] [full]    -> ../sources/monsters/<name>_bones.glb, then figure/monster.py brings them into Unreal

Reads (none of it in git):
  ../sources/monsters/ghoul.glb, undead.glb     the owner's sculptures, one piece each
  ../sources/monsters/undead_colour.npz         colours for the points of the undead, which came without any, and what is chain or
                                                cloth; painted by the scripts in ../sources/monsters/paint
The surface stays as it is; figure/lighter.py takes away the triangles that nobody can see. Skeletons: figure/monster_shape.py, movements: figure/monster_moves.py."""
import json
import struct
import sys
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

sys.path.insert(0, str(Path(__file__).resolve().parent))
from elf_bones import place, write
from lighter import lighter
from monster_shape import MONSTERS, NAMES, PARENT, joints, weights

MOST = {"Ghoul": 220000, "Undead": 420000}                                          # triangles in the game; "full" as an argument keeps all
SOURCE = Path(__file__).resolve().parents[2] / "sources/monsters"


def read(file):
    data = memoryview(file.read_bytes())
    size = struct.unpack("<I", data[12:16])[0]
    g, blob = json.loads(bytes(data[20:20 + size])), data[28 + size:]

    def get(i, n):
        a = g["accessors"][i]
        v = g["bufferViews"][a["bufferView"]]
        return np.frombuffer(blob, {5126: "<f4", 5125: "<u4", 5123: "<u2"}[a["componentType"]], a["count"] * (n if a["type"] != "SCALAR" else 1), v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, n)
    p = g["meshes"][0]["primitives"][0]
    has = p["attributes"]
    points = get(has["POSITION"], 3)
    picture = None
    if g.get("images"):
        v = g["bufferViews"][g["images"][0]["bufferView"]]
        picture = bytes(blob[v.get("byteOffset", 0):v.get("byteOffset", 0) + v["byteLength"]])
    return points, get(has["NORMAL"], 3), get(has["TEXCOORD_0"], 2) if "TEXCOORD_0" in has else np.zeros((len(points), 2), "f4"), get(p["indices"], 3), picture


def close(cut, side, at):
    """Closes all sides of what was cut apart: every edge that lay on one side gets a triangle to the middle of its spot, and
    where the cut ends in the skin, the two ends are joined as well.
    Returns the triangles (a number beyond the points is a middle) and for each middle the points around it."""
    edges = np.concatenate([cut[:, [0, 1]], cut[:, [1, 2]], cut[:, [2, 0]]])
    edges = edges[side[edges[:, 0]] == side[edges[:, 1]]]
    if not len(edges):
        return np.zeros((0, 3), "i8"), []
    used, e = np.unique(edges, return_inverse=True)
    e = e.reshape(-1, 2)
    n, spot = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(used),) * 2), directed=False)
    flow = np.bincount(e[:, 0], minlength=len(used)) - np.bincount(e[:, 1], minlength=len(used))
    more = []
    for k in range(n):
        start, end = list(np.where((spot == k) & (flow > 0))[0]), np.where((spot == k) & (flow < 0))[0]
        for q in end:
            if start:
                s = min(start, key=lambda s: np.linalg.norm(at[used[s]] - at[used[q]]))
                start.remove(s)
                more.append((q, s))
    e = np.r_[e, np.array(more, e.dtype).reshape(-1, 2)]
    return np.c_[used[e], len(side) + spot[e[:, 0]]], [used[spot == k] for k in range(n)]


def main():
    wanted = [n for n in MONSTERS if n in sys.argv[1:]] or list(MONSTERS)
    for name in wanted:
        m = MONSTERS[name]
        points, normals, uv, faces, picture = read(SOURCE / f"{name.lower()}.glb")
        turned = lambda v: v[:, [0, 2, 1]]                                         # its left, forward, up
        x, y, z = np.round(points / 2e-6).astype("i8").T + 2 ** 20                    # one number for every place, much faster than comparing three
        _, first, same = np.unique(x << 42 | y << 21 | z, return_index=True, return_inverse=True)
        same = same.ravel()
        t = same[faces.astype("i8")]
        paint = np.load(SOURCE / "undead_colour.npz") if name == "Undead" else None
        shift = np.array([*m["middle"], 0])
        flat = turned(points[first]).astype("f8") - shift
        share, stays, side = weights(m, flat, t, None if paint is None else paint["kind"][first])
        caps, new = close(t[~stays], side, flat)
        new = [first[q] for q in new]                                                 # numbers of the file, not of the joined points
        keep = lambda v: np.r_[v, np.array([v[q].mean(0) for q in new]).reshape(-1, v.shape[1]).astype(v.dtype)] if len(new) else v
        points, normals, uv, share = (keep(v) for v in (points, normals, uv, share[same]))             # the middle of every closed spot is a new point
        corner = np.r_[first, len(same) + np.arange(len(new))]
        faces = np.r_[faces[stays], corner[caps].astype(faces.dtype)] if len(caps) else faces
        if paint is not None:                                                     # Unreal drops colours of points under Nanite, but not picture places: red, green; blue, roughness
            uv = keep(paint["colour"].astype("f4") / 255)
        print(f"{name}: {(~stays).sum()} triangles held parts together that move apart, {len(new)} spots closed")
        at, _ = joints(m)
        rest = np.array([place(np.eye(3), q * m["tall"]) for q in at])
        places, ways = (turned(points) - shift) * m["tall"], turned(normals)
        np.savez(SOURCE / f"{name.lower()}_share.npz", share=share.astype("f2"))              # for a look without Unreal
        if "full" not in sys.argv:
            used, faces = np.unique(lighter(places, ways, uv, faces, MOST[name]), return_inverse=True)
            faces, places, ways, uv, share = faces.reshape(-1, 3), places[used], ways[used], uv[used], share[used]
        write(SOURCE / f"{name.lower()}_bones.glb", [(name, None if picture is None else (picture, None, None), places, ways, uv, faces, share)], rest, NAMES, PARENT)
        print(f"{name}: {len(NAMES)} bones, {len(faces)} triangles, {m['tall']:.0f} cm tall")


if __name__ == "__main__":
    main()
