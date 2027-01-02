"""Gives the war-mode princess a skeleton that moves like Unreal's plain figure (runs from outside, about half a minute).

    python figure/war_bones.py    -> ../sources/warrior/warrior_bones.glb, then battle/bring.py brings her into Unreal

Reads ../sources/warrior/ (not in git): war_mesh.npz (the owner's "elven warrior", double points joined), kind.npy (what every
triangle is: skin, hair, metal, leather, leaf ...), warcolour.npz (her colours, taken from the princess), newhead.npz (the
princess's face, fitted into hair and crown). All four are made by the scripts in ../sources/warrior/paint.
Saved/elf/mannequin.json holds the plain figure's bones (figure/elf_poses.py).

The sculpture is one piece: hair, hands and leaves are cut apart where they touch something that moves differently, and closed.
Her hair gets three chains of four bones on the back. The leaves of the skirt follow the hips above and the thighs below."""
import sys
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix, diags
from scipy.sparse.csgraph import connected_components

sys.path.insert(0, str(Path(__file__).resolve().parent))
import elf_bones as eb
from lighter import lighter
from monster_bones import close
from monster_shape import step

SOURCE = Path(__file__).resolve().parents[2] / "sources/warrior"
TALL = 170.0
MOST = {"War": 430000, "WarMetal": 170000, "ElfSkin": 50000}                                          # triangles in the game; "full" as an argument keeps all
SKIN, HAIR, METAL, LEATHER, LEAF, CLOTH, BOOT, SLEEVE, CUP, COLLAR = range(10)
# places measured on the sculpture, parts of its height: her left, up, forward
JOINTS = {"pelvis": (.0125, .548, .035), "spine_01": (.014, .575, .037), "spine_02": (.018, .610, .042), "spine_03": (.021, .655, .044), "spine_04": (.020, .705, .036), "spine_05": (.017, .755, .020),
          "neck_01": (.013, .815, .008), "neck_02": (.012, .840, .016), "head": (.011, .866, .025),
          "clavicle_r": (.003, .797, .018), "upperarm_r": (-.066, .785, .021), "lowerarm_r": (-.1155, .650, .020), "hand_r": (-.1445, .522, .049),
          "clavicle_l": (.027, .797, .012), "upperarm_l": (.089, .785, -.004), "lowerarm_l": (.1365, .650, -.019), "hand_l": (.1770, .522, .015),
          "thigh_r": (-.032, .530, .042), "calf_r": (-.0862, .325, .054), "foot_r": (-.1455, .108, .042), "ball_r": (-.166, .018, .092),
          "thigh_l": (.058, .530, .036), "calf_l": (.0995, .325, .030), "foot_l": (.1113, .108, .006), "ball_l": (.1195, .018, .062)}
FINGERS = {"index_r": [(-.150, .515, .060), (-.156, .485, .068), (-.149, .464, .067), (-.142, .452, .066)], "middle_r": [(-.150, .515, .055), (-.157, .482, .0565), (-.150, .462, .0565), (-.141, .451, .0565)],
           "ring_r": [(-.150, .515, .049), (-.156, .484, .047), (-.148, .465, .047), (-.138, .455, .047)], "pinky_r": [(-.149, .515, .044), (-.154, .487, .037), (-.145, .468, .037), (-.136, .460, .037)],
           "thumb_r": [(-.137, .505, .068), (-.129, .488, .073), (-.127, .474, .074)],
           "index_l": [(.186, .515, .040), (.192, .487, .041), (.187, .467, .041), (.179, .457, .041)], "middle_l": [(.186, .515, .034), (.191, .485, .029), (.185, .466, .029), (.176, .456, .029)],
           "ring_l": [(.186, .515, .028), (.190, .486, .020), (.183, .468, .020), (.174, .459, .020)], "pinky_l": [(.185, .515, .023), (.188, .489, .010), (.181, .472, .010), (.172, .465, .010)],
           "thumb_l": [(.170, .512, .042), (.166, .496, .045), (.165, .483, .046)]}
TIPS = {"index_r": (-.133, .438, .065), "middle_r": (-.130, .440, .0565), "ring_r": (-.127, .445, .047), "pinky_r": (-.126, .451, .037), "thumb_r": (-.127, .461, .075),
        "index_l": (.168, .447, .041), "middle_l": (.163, .448, .029), "ring_l": (.162, .451, .020), "pinky_l": (.161, .457, .010), "thumb_l": (.165, .470, .047), "hand_r": (-.155, .455, .0565), "hand_l": (.188, .458, .029),                     # without an end the hand would follow the forearm by half
        "ball_r": (-.170, .012, .133), "ball_l": (.123, .012, .104), "head": (.011, 1.0, .03)}
HAIR_HIGH, HAIR_SIDE = (.850, .785, .720, .655, .595), dict(r=-.055, m=.014, l=.083)
HAIR_BACK = (-.045, -.062, -.085, -.105, -.118)


def limbs():
    arm, leg = ["clavicle", "upperarm", "lowerarm", "hand"], ["thigh", "calf", "foot", "ball"]
    out = {"trunk": ["pelvis"] + [f"spine_0{i}" for i in range(1, 6)] + ["neck_01", "neck_02", "head"]}
    for s in "rl":
        out |= {f"arm_{s}": [f"{n}_{s}" for n in arm], f"leg_{s}": [f"{n}_{s}" for n in leg]}
        for f in ("index", "middle", "ring", "pinky", "thumb"):
            out[f"{f}_{s}"] = ([] if f == "thumb" else [f"{f}_metacarpal_{s}"]) + [f"{f}_0{i}_{s}" for i in (1, 2, 3)]
    return out


def line(limb, names):
    """The joints of a limb and its far end."""
    at = dict(JOINTS)
    for f, places in FINGERS.items():
        at |= dict(zip(limbs()[f], places))
    points = [at[n] for n in names]
    far = TIPS.get(limb) or TIPS.get(names[-1])
    return np.array(points + [far if far else points[-1]])


def along(p, points, soft):
    """Shares of the bones on one line: the nearest place decides, two bones share every joint."""
    long = np.r_[0, np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))]
    far, where = [], []
    for a, b, s in zip(points[:-1], points[1:], long):
        d = b - a
        t = np.clip((p - a) @ d / (d @ d + 1e-12), 0, 1)
        far.append(np.linalg.norm(p - a - t[:, None] * d, axis=1))
        where.append(s + t * np.linalg.norm(d))
    far = np.array(far)
    near = np.exp((far.min(0) - far) / (.6 * soft))
    place = (near * np.array(where)).sum(0) / near.sum(0)
    w, left = np.zeros((len(p), len(points) - 1)), np.ones(len(p))
    for k in range(len(points) - 2):
        round_ = .6 * soft if k == 2 and len(points) == 5 else soft                    # the wrist bends in a shorter piece than the elbow
        over = step(place, long[k + 1] - round_, long[k + 1] + round_)
        w[:, k], left = left * (1 - over), left * over
    w[:, -1] = left
    return w, far.min(0)


def shares(p, t, kind, names):
    """Weights of all bones for her points; which triangles stay; the side of every point for closing the cuts."""
    x, y, z = p.T
    n = len(p)
    count = np.zeros((n, 10), "i4")
    for k in range(3):
        np.add.at(count, (t[:, k], kind), 1)
    is_ = count.argmax(1)
    all_, own, far = limbs(), {}, {}
    for limb, bones in all_.items():
        soft = .020 if limb == "trunk" else .007 if limb[:3] not in ("arm", "leg") else .022
        own[limb], far[limb] = along(p, line(limb, bones), soft)
    groups = ["trunk", "arm_r", "arm_l", "leg_r", "leg_l", "hair", "skirt", "plate_r", "plate_l"]
    mid = .0125
    score = np.stack([far["trunk"] / .065, far["arm_r"] / .030, far["arm_l"] / .030, far["leg_r"] / .045, far["leg_l"] / .045] + [np.full(n, 9.)] * 4, 1)
    for hand in "rl":
        fingers = np.min([far[f"{f}_{hand}"] for f in ("index", "middle", "ring", "pinky", "thumb")], 0)
        score[:, 1 + "rl".index(hand)] = np.minimum(score[:, 1 + "rl".index(hand)], fingers / .012)
    only = lambda mask, *ok: score.__setitem__((mask[:, None] & ~np.isin(np.arange(9), ok)[None]), 9.)
    only(np.isin(is_, (CUP, COLLAR)), 0)
    only(is_ == SLEEVE, 1, 2)
    only(np.isin(is_, (CLOTH, BOOT)) & (y < .53), 3, 4)
    only((is_ == LEATHER) & (y > .58) & (np.abs(x - .02) < .07), 0)
    only((y > .80) & ~np.isin(is_, (METAL,)), 0)
    plate = (is_ == METAL) & (y > .735) & (y < .862) & (np.abs(x - .0135) > .052) & ~((z > .035) & (np.abs(x - .0135) < .075) & (y < .79))
    for mask, g in ((is_ == HAIR, 5), (is_ == LEAF, 6), (plate & (x < mid), 7), (plate & (x > mid), 8)):
        score[mask] = 9
        score[mask, g] = 0
    mine = score.argmin(1)
    a, b = np.r_[t[:, 0], t[:, 1], t[:, 2]], np.r_[t[:, 1], t[:, 2], t[:, 0]]
    #            trunk arms  arms  legs legs hair skirt plates
    side_of = np.array([0, 1, 2, 3, 3, 4, 5, 6, 7])
    for _ in range(8):
        g, h, top = side_of[mine[a]], side_of[mine[b]], np.maximum(y[a], y[b])
        lo, hi = np.minimum(g, h), np.maximum(g, h)
        pair = lambda i, j: (lo == i) & (hi == j)
        cut = (pair(0, 1) | pair(0, 2)) & (top < .742)                                # the arm hangs on the shoulder only
        cut |= pair(0, 4) & (top < .84) | pair(1, 4) | pair(2, 4) | pair(3, 4) | pair(4, 5) | pair(4, 6) | pair(4, 7)      # the hair hangs on the head only
        cut |= pair(1, 5) | pair(2, 5) | pair(3, 5) & (top < .56) | pair(1, 3) | pair(2, 3) | pair(1, 2)
        cut |= (pair(0, 6) | pair(0, 7)) & (z[a] < .0) & (top < .78)
        stays = ~cut.reshape(3, -1).any(0)
        whole = t[stays]
        _, piece = connected_components(coo_matrix((np.ones(2 * len(whole), "i1"), (whole[:, :2].ravel(), whole[:, 1:].ravel())), shape=(n, n)), directed=False)
        size = np.bincount(piece)
        loose = (piece != size.argmax()) & (size[piece] < 4000)
        here, there = np.r_[a[cut], b[cut]], np.r_[b[cut], a[cut]]
        pick = loose[here] & ~loose[there]
        if not pick.any():
            break
        order = np.argsort(piece[here[pick]], kind="stable")
        pieces, starts = np.unique(piece[here[pick]][order], return_index=True)
        new = np.array([np.bincount(v).argmax() for v in np.split(mine[there[pick]][order], starts[1:])])
        to = np.full(len(size), -1)
        to[pieces] = new
        mine = np.where(to[piece] >= 0, to[piece], mine)
    a, b = a[~cut], b[~cut]
    near = coo_matrix((np.ones(2 * len(a), "f4"), (np.r_[a, b], np.r_[b, a])), shape=(n, n)).tocsr()
    near = diags((1 / np.maximum(np.asarray(near.sum(1)).ravel(), 1)).astype("f4")) @ near
    part = np.zeros((n, 9), "f4")
    part[np.arange(n), mine] = 1
    for _ in range(60):
        part = .3 * part + .7 * (near @ part)
    col = {b_: i for i, b_ in enumerate(names)}
    w = np.zeros((n, len(names)), "f4")
    for g, limb in enumerate(("trunk", "arm_r", "arm_l", "leg_r", "leg_l")):
        v = own[limb]
        if limb[:3] == "arm":                                                       # below the wrist the fingers take over
            s = limb[-1]
            fingers = [f"{f}_{s}" for f in ("index", "middle", "ring", "pinky", "thumb")]
            d = np.stack([far[f] for f in fingers], 1)
            pick = np.exp((d.min(1, keepdims=True) - d) / .0016)
            pick /= pick.sum(1, keepdims=True)
            free = step(-y, -.506, -.486) * v[:, 3]
            thumb = step(far["thumb_" + s], .016, .010) * step(-y, -.512, -.497) * v[:, 3]
            free = np.maximum(free, thumb)
            for k, f in enumerate(fingers):
                for j, bone in enumerate(all_[f]):
                    w[:, col[bone]] += own[f][:, j] * pick[:, k] * free * part[:, g]
            v = v.copy()
            v[:, 3] *= 1 - free / np.maximum(v[:, 3], 1e-9) * v[:, 3]
        for j, bone in enumerate(all_[limb]):
            w[:, col[bone]] += v[:, j] * part[:, g]
        if limb[:3] == "arm":                                                       # turning the hand turns the forearm little by little, and the upper arm stays with the shoulder above
            for bone, end, near in ((f"upperarm_{s}", f"lowerarm_{s}", ("twist_01", "twist_02", "")), (f"lowerarm_{s}", f"hand_{s}", ("", "twist_02", "twist_01"))):
                a, b = np.array(JOINTS[bone]), np.array(JOINTS[end])
                t_ = np.clip(((p - a) @ (b - a) / ((b - a) @ (b - a)) - .08) / .80, 0, 1) * 2
                all_of = w[:, col[bone]] * (part[:, g] > 0)
                w[:, col[bone]] -= all_of
                for j, extra in enumerate(near):
                    w[:, col[bone[:-1] + extra + "_" + s if extra else bone]] += all_of * np.clip(1 - np.abs(t_ - j), 0, 1)
    # the hair: on the head above, on its chains below; the chains hang on the chest
    down = step(-y, -.872, -.828)
    sides = np.array(list(HAIR_SIDE.values()))
    across = np.stack([np.clip(1 - np.abs(np.interp(x, sides, range(3)) - k), 0, 1) for k in range(3)], 1)
    level = np.clip(np.interp(-y, -np.array(HAIR_HIGH), range(5)), .5, 3.5) - .5
    w[:, col["head"]] += (1 - down) * part[:, 5]
    for k, s in enumerate(HAIR_SIDE):
        for j in range(4):
            w[:, col[f"hair_{s}_0{j + 1}"]] += across[:, k] * np.clip(1 - np.abs(level - j), 0, 1) * down * part[:, 5]
    free = step(-y, -.605, -.470) * .88
    left = step(x, mid - .045, mid + .045)
    for bone, v in (("pelvis", 1 - free), ("thigh_l", free * left), ("thigh_r", free * (1 - left))):
        w[:, col[bone]] += v * part[:, 6]
    for k, s in ((7, "r"), (8, "l")):                                                # the shoulder plates go half with the arm
        low = step(-y, -.80, -.74) * .25
        for bone, v in ((f"clavicle_{s}", .50 - low), (f"upperarm_{s}", .50 + low)):
            w[:, col[bone]] += v * part[:, k]
    jaw = np.where((is_ == SKIN) & (np.abs(x - .0118) < .07), step(y, .836, .853), 0)[:, None]              # the skin under her chin goes with the face
    w = w * (1 - jaw)
    w[:, col["head"]] += jaw[:, 0] * part.sum(1)
    return w / np.maximum(w.sum(1, keepdims=True), 1e-9), stays, side_of[mine]


def skeleton():
    """All bones in the plain figure's rest pose; the boots stay flat on their heels."""
    _, _, _, _, _, names, parent = eb.read_tripo()
    eb.TALL, eb.FINGERS, eb.HEAD_UP = TALL, FINGERS, 8
    eb.unreal = lambda p: np.asarray(p, "f8")[..., [0, 2, 1]] * TALL
    joints = np.array([JOINTS.get(n, (0, 0, 0)) for n in names], "f8")
    at = {n: i for i, n in enumerate(names)}
    for n in names:                                                                  # helpers lie on the bone they belong to
        if "twist" in n:
            bone, s = n.split("_twist")[0], n[-1]
            nxt = {"upperarm": "lowerarm", "lowerarm": "hand", "thigh": "calf", "calf": "foot"}[bone]
            part = (.33 if "01" in n else .66)
            joints[at[n]] = joints[at[f"{bone}_{s}"]] * (1 - part) + joints[at[f"{nxt}_{s}"]] * part
    for a, b in (("ik_foot_l", "foot_l"), ("ik_foot_r", "foot_r"), ("ik_hand_gun", "hand_r"), ("ik_hand_l", "hand_l"), ("ik_hand_r", "hand_r")):
        if a in at:
            joints[at[a]] = joints[at[b]]
    eb.TOES_UP = {"foot_l": 0, "foot_r": 0}
    for s in "lr":                                                                   # the sole stays level
        best = []
        for up in range(-75, 76, 3):
            eb.TOES_UP[f"foot_{s}"] = up
            rest, bring, _ = eb.make_bones(joints, names, parent)
            i = at[f"foot_{s}"]
            m = (rest[i] @ bring[i])[:3, :3]
            best.append(((m @ [0, 0, 1.])[2] / np.linalg.norm(m @ [0, 0, 1.]), up))
        eb.TOES_UP[f"foot_{s}"] = max(best)[1]
    print("turn of the feet", eb.TOES_UP)
    rest, bring, x = eb.make_bones(joints, names, parent)
    return list(names), np.array(parent), rest, bring, x


def main():
    mesh = np.load(SOURCE / "war_mesh.npz")
    head, paint = np.load(SOURCE / "newhead.npz"), np.load(SOURCE / "warcolour.npz")
    p, t, normals = mesh["p"].astype("f8"), mesh["t"], mesh["vn"]
    kind, kill = np.load(SOURCE / "kind.npy").astype(int), head["kill"]
    q = p[t].mean(1)
    kind[(kind == LEAF) & (q[:, 2] < -.055) & (q[:, 1] > .585)] = HAIR                                     # the tips of her hair touch the skirt
    names, parent, rest, bring, x = skeleton()
    chest = names.index("spine_05")
    new, places, above = [], [], []
    for s, side in HAIR_SIDE.items():
        for j in range(4):
            a, b = (eb.unreal(np.array([side if k else .5 * (side + .014), HAIR_HIGH[k], HAIR_BACK[k]])) for k in (j, j + 1))
            a, b = ((rest[chest] @ bring[chest] @ np.r_[q, 1])[:3] for q in (a, b))                     # the chest carries them into the rest pose
            way = eb.unit(b - a)
            right = eb.unit(np.cross(way, [0, 1, 0]))
            new.append(f"hair_{s}_0{j + 1}")
            places.append(eb.place(np.stack([way, right, np.cross(way, right)], 1), a))
            above.append(chest if j == 0 else len(names) + len(new) - 2)                 # the link before
    whole = names + new
    w, stays, side = shares(p, t, kind, whole)
    faces, metal, kinds = t[stays & ~kill], paint["metal"][stays & ~kill], None
    caps, spots = close(t[~stays & ~kill], side, p)
    print(f"{(~stays).sum()} triangles held parts together that move apart, {len(spots)} spots closed")
    grow = lambda v: np.r_[v, np.array([v[q].mean(0) for q in spots]).reshape(-1, v.shape[1])] if len(spots) else v
    colour = grow(paint["c"])
    p, normals, w = grow(p), grow(normals), grow(w)
    cap_metal = np.zeros(len(caps), bool)
    faces, metal = np.r_[faces, caps], np.r_[metal, cap_metal]
    hang = bring[chest]
    full = np.concatenate([rest, places])
    back = np.array([np.linalg.inv(full[len(names) + k]) @ rest[chest] @ hang for k in range(len(new))])
    carry = full @ np.concatenate([bring, back])
    put = lambda q, n, v: (lambda r: (r[0], (lambda m: m / np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-9))(np.einsum("vij,vj->vi", np.linalg.inv(r[1]).transpose(0, 2, 1), n[:, [0, 2, 1]]))))(eb.carry(v.astype("f8"), carry, eb.unreal(q)))
    points, normals = put(p, normals, w)
    parts = []
    for name, mine in (("War", ~metal), ("WarMetal", metal)):
        used, f = np.unique(faces[mine], return_inverse=True)
        parts.append((name, None, points[used], normals[used], colour[used], f.reshape(-1, 3), w[used]))
    for name, key, pictures in (("ElfFace", "face", (b"", b"", None)), ("ElfSkin", "skin", (b"", b"", None))):
        v = np.zeros((len(head[f"{key}_P"]), len(whole)))
        v[:, whole.index("head")] = 1
        q, n = put(head[f"{key}_P"].astype("f8"), head[f"{key}_N"].astype("f8"), v)
        parts.append((name, None, q, n, head[f"{key}_U"], head[f"{key}_I"], v))
    if "full" not in sys.argv:
        for k, (name, pictures, q, n, look, f, v) in enumerate(parts):
            used, f = np.unique(lighter(q, n, look, f, MOST.get(name, 10 ** 9)), return_inverse=True)
            parts[k] = (name, pictures, q[used], n[used], look[used], f.reshape(-1, 3), v[used])
    low = min(part[2][:, 2].min() for part in parts)
    for part in parts:                                                                                    # the heels stand on the floor
        part[2][:, 2] -= low
    for i in range(len(full)):
        full[i][2, 3] -= low if whole[i] != "root" and not whole[i].startswith("ik_foot_root") else 0
    eb.write(SOURCE / "warrior_bones.glb", parts, full, whole, np.r_[parent, above])
    np.savez(SOURCE / "warrior_rest.npz", names=np.array(whole), parent=np.r_[parent, above], rest=full, **{f"{a}{i}": v for i, part in enumerate(parts) for a, v in zip("pncfw", (part[2].astype("f4"), part[3].astype("f4"), part[4].astype("f4"), part[5], part[6].astype("f2")))})
    print(f"{len(whole)} bones, {sum(len(q[5]) for q in parts)} triangles, {max(q[2][:, 2].max() for q in parts):.1f} cm tall, moved by {-low:.1f} cm to stand")


if __name__ == "__main__":
    main()
