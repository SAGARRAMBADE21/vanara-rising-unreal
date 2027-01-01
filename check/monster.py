"""Looks for torn or webbed skin: triangles of a monster that a movement stretches (runs from outside, about half a minute).

    python check/monster.py Undead Smash:.42 Roar:.5     the monster, then movements with the part of their time (0-1)

Reads ../sources/monsters/<name>_bones.glb and the movements of figure/monster_moves.py. Prints, for every spot, how many triangles
are longer than 3 cm and 5 times their rest length, where it is on the resting figure (cm) and on which bones it hangs."""
import json
import struct
import sys
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial.transform import Rotation

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "figure"))
import monster_moves
from monster_bones import SOURCE
from monster_shape import MONSTERS, NAMES, PARENT, joints


def model(file):
    data = memoryview(file.read_bytes())
    size = struct.unpack("<I", data[12:16])[0]
    g, blob = json.loads(bytes(data[20:20 + size])), data[28 + size:]

    def get(i):
        a = g["accessors"][i]
        n, kind = {"VEC3": 3, "VEC4": 4, "SCALAR": 1}[a["type"]], {5126: "<f4", 5125: "<u4", 5123: "<u2", 5121: "u1"}[a["componentType"]]
        return np.frombuffer(blob, kind, a["count"] * n, g["bufferViews"][a["bufferView"]].get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, n)
    p = g["meshes"][0]["primitives"][0]
    has = p["attributes"]
    share = get(has["WEIGHTS_0"]).astype("f4")
    return get(has["POSITION"])[:, [0, 2, 1]] * 100, get(has["JOINTS_0"]), share / share.sum(1, keepdims=True), get(p["indices"]).reshape(-1, 3)


def bent(p, bone, share, at, pose):
    """The points in one pose: each follows its bones."""
    move = np.zeros((len(NAMES), 3, 4))
    place, turn = [None] * len(NAMES), [None] * len(NAMES)
    for i, up in enumerate(PARENT):
        own = Rotation.from_quat(pose[i, 3:])
        place[i], turn[i] = (pose[i, :3], own) if up < 0 else (place[up] + turn[up].apply(pose[i, :3]), turn[up] * own)
        move[i, :, :3] = turn[i].as_matrix()
        move[i, :, 3] = place[i] - move[i, :, :3] @ at[i]
    full = np.einsum("nk,nkij->nij", share, move[bone])
    return np.einsum("nij,nj->ni", full[:, :, :3], p) + full[:, :, 3]


def main():
    name = sys.argv[1]
    m = MONSTERS[name]
    p, bone, share, faces = model(SOURCE / f"{name.lower()}_bones.glb")
    at = joints(m)[0] * m["tall"]
    longest = lambda q: np.max([np.linalg.norm(q[faces[:, i]] - q[faces[:, i - 1]], axis=1) for i in range(3)], axis=0)
    rest = longest(p)
    moves = getattr(monster_moves, name.lower())()[0]
    for wish in sys.argv[2:]:
        move, part = wish.split(":")
        poses = moves[move][0]
        now = longest(bent(p, bone, share, at, poses[int(float(part) * (len(poses) - 1))]))
        bad = faces[(now > 3) & (now > 5 * rest)]
        print(f"{name} {wish}: {len(bad)} triangles stretched, longest {now.max():.0f} cm")
        if not len(bad):
            continue
        _, spot = connected_components(coo_matrix((np.ones(2 * len(bad)), (bad[:, :2].ravel(), bad[:, 1:].ravel())), shape=(len(p),) * 2), directed=False)
        spot = spot[bad[:, 0]]
        for s in sorted(np.unique(spot), key=lambda s: -(spot == s).sum())[:12]:
            u = np.unique(bad[spot == s])
            weight = np.bincount(bone[u].ravel(), share[u].ravel(), len(NAMES)) / len(u)
            print("  ", (spot == s).sum(), "at", p[u].mean(0).round().astype(int), "from", p[u].min(0).round().astype(int), "to", p[u].max(0).round().astype(int), {NAMES[i]: float(weight[i].round(2)) for i in np.argsort(-weight)[:4]})


if __name__ == "__main__":
    main()
