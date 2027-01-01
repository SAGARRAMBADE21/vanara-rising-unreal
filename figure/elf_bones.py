"""Gives the elf from Tripo Studio a skeleton that moves like Unreal's plain figure (runs from outside, about half a minute).

    python figure/elf_bones.py         -> ../sources/elf/elf_bones.glb, then figure/elf.py brings it into Unreal
    python figure/elf_bones.py light   the same with 300,000 faces instead of 1.69 million

Reads (none of it in git):
  ../sources/elf/elf_free.npz          her full surface, left leg cut free from the dress; "train" marks the long cloth
  ../sources/elf/elf_light.npz         the same with 300,000 faces
  ../sources/elf/elf_rigged_tripo.glb  Tripo's skeleton, made on a copy without the train (20 credits, do not order it again)
  ../sources/elf/tex0.jpeg, tex1.jpeg, tex2.png   colour, roughness, relief
  ../sources/elf/face.npz, face_*, skin_color.png   her face, from the owner's bust "ethereal elf girl"; made by the
                                       scripts in ../sources/elf/girl. "gone" names the faces of the old blank head
  Saved/elf/mannequin.json             the plain figure's bones, from figure/elf_poses.py
  meshoptimizer.dll                    from Blender's folder, unpacks Tripo's file

What it does: takes Tripo's joints and weights, puts the finger bones where the fingers are, makes both legs and
both arms equally long, sets the feet flat, stands her in the plain figure's rest pose and hangs the train on
8 chains of 4 bones from the hips. The face hangs on the head, the new neck goes over from her own neck to the head. All places inside are Unreal's: centimetres, she looks along +y, her left is +x."""
import ctypes
import io
import json
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parents[1]
SOURCE = HERE.parent / "sources/elf"
UNPACKER = HERE.parent / "tools/blender/blender-5.3.1-windows-x64/blender.shared/meshoptimizer.dll"

TALL = 172.0                              # cm for the model's height of 1, on tiptoe
MOVED = np.array([.11612, .00221, .14442])           # Tripo centred its copy; this brings it back onto the model
HEAD_UP = 10                              # degrees; without it she looks at the ground
TOES_UP = {"foot_l": 16, "foot_r": 5}     # degrees; she was modelled on tiptoe
MATTE = .5                                # Tripo made the train as smooth as glass (0.08); nothing on her is smoother than this
LIFT = 1.5                                # cm, until the soles touch the floor
FINGERS = {                               # measured on the mesh: x, height, z of the model, from the palm to the tip
    "index_r": [(-.052, .520, .124), (-.079, .484, .123), (-.083, .470, .122), (-.084, .458, .122)],
    "middle_r": [(-.051, .520, .119), (-.075, .480, .115), (-.075, .466, .113), (-.074, .454, .113)],
    "ring_r": [(-.050, .520, .114), (-.070, .480, .108), (-.067, .467, .107), (-.066, .457, .107)],
    "pinky_r": [(-.049, .520, .109), (-.063, .484, .100), (-.059, .472, .102), (-.055, .465, .104)],
    "thumb_r": [(-.050, .503, .133), (-.057, .484, .133), (-.061, .472, .131)],
    "index_l": [(.280, .525, .148), (.304, .488, .167), (.307, .475, .170), (.307, .466, .171)],
    "middle_l": [(.281, .525, .143), (.308, .488, .160), (.311, .474, .162), (.311, .465, .163)],
    "ring_l": [(.281, .525, .138), (.310, .488, .152), (.313, .476, .154), (.313, .468, .154)],
    "pinky_l": [(.280, .525, .133), (.309, .491, .142), (.313, .479, .145), (.313, .472, .146)],
    "thumb_l": [(.273, .508, .155), (.277, .496, .160), (.280, .485, .164)]}
CHEST = dict(more=3.0, at=[(12.3, 36.5, 127), (22.5, 36.5, 127)], fade=(6.0, 10.0, 5.5))      # cm: how much fuller than in the model, where, and how softly it ends
TRAIN_TURN = np.radians([-112, -82, -52, -22, 10, 44, 78, 110])      # directions of the chains: 0 is behind her, + is her left
TRAIN_HIGH = np.array([.42, .31, .20, .10, .012]) * TALL             # heights of the joints; the last one is only the end
TRAIN_TOP, TRAIN_FREE = .405 * TALL, .33 * TALL                      # between these the cloth changes from the skirt to the chains
MIDDLE = np.array([.106, .162]) * TALL

unreal = lambda p: np.asarray(p, "f8")[..., [0, 2, 1]] * TALL
unit = lambda v: v / np.linalg.norm(v)


# --- small tools -------------------------------------------------------------------------------------------------

def turn_of(q):
    x, y, z, w = np.asarray(q, "f8") / np.linalg.norm(q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def quaternion(r):
    k = np.array([[r[0, 0] - r[1, 1] - r[2, 2], 0, 0, 0], [r[0, 1] + r[1, 0], r[1, 1] - r[0, 0] - r[2, 2], 0, 0],
                  [r[0, 2] + r[2, 0], r[1, 2] + r[2, 1], r[2, 2] - r[0, 0] - r[1, 1], 0],
                  [r[2, 1] - r[1, 2], r[0, 2] - r[2, 0], r[1, 0] - r[0, 1], np.trace(r)]]) / 3
    v = np.linalg.eigh(k)[1][:, -1]
    return v if v[3] >= 0 else -v


def tilt(degrees):
    """Turns the face or the toes up."""
    c, s = np.cos(np.radians(degrees)), np.sin(np.radians(degrees))
    return np.array([[1, 0, 0], [0, c, s], [0, -s, c]])


def shortest(a, b):
    a, b = unit(a), unit(b)
    v = np.cross(a, b)
    k = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + k + k @ k / (1 + a @ b)


def by_two(a1, a2, b1, b2):
    """The turn that brings a1 onto b1 and the plane a1-a2 onto b1-b2: for knees and hands."""
    frame = lambda u, v: np.stack([unit(u), unit(np.cross(u, v)), unit(np.cross(unit(u), unit(np.cross(u, v))))], 1)
    return frame(b1, b2) @ frame(a1, a2).T


def place(turn, at):
    m = np.eye(4)
    m[:3, :3], m[:3, 3] = turn, at
    return m


def carry(weights, matrices, points):
    b = np.einsum("vb,bij->vij", weights, matrices[:, :3])
    return np.einsum("vij,vj->vi", b[:, :, :3], points) + b[:, :, 3], b[:, :, :3]


# --- reading -----------------------------------------------------------------------------------------------------

def read_tripo():
    """Points, faces, weights and joints of Tripo's file, whose data is packed with meshoptimizer."""
    data = (SOURCE / "elf_rigged_tripo.glb").read_bytes()
    size = struct.unpack("<I", data[12:16])[0]
    g, blob = json.loads(data[20:20 + size]), data[28 + size:]
    dll = ctypes.CDLL(str(UNPACKER))
    kinds, wide = {5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}, {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}

    def view(i):
        v = g["bufferViews"][i]
        packed = v.get("extensions", {}).get("EXT_meshopt_compression") or v.get("extensions", {}).get("KHR_meshopt_compression")
        if not packed:
            at = v.get("byteOffset", 0)
            return blob[at:at + v["byteLength"]], v.get("byteStride")
        n, step, at = packed["count"], packed["byteStride"], packed.get("byteOffset", 0)
        part, out = blob[at:at + packed["byteLength"]], ctypes.create_string_buffer(n * step)
        name = {"ATTRIBUTES": "VertexBuffer", "TRIANGLES": "IndexBuffer", "INDICES": "IndexSequence"}[packed["mode"]]
        bad = getattr(dll, f"meshopt_decode{name}")(out, ctypes.c_size_t(n), ctypes.c_size_t(step), part, ctypes.c_size_t(len(part)))
        if bad:
            raise SystemExit(f"Tripo's file cannot be unpacked: {bad}")
        way = {"OCTAHEDRAL": "Oct", "QUATERNION": "Quat", "EXPONENTIAL": "Exp"}.get(packed.get("filter"))
        if way:
            getattr(dll, f"meshopt_decodeFilter{way}")(out, ctypes.c_size_t(n), ctypes.c_size_t(step))
        return out.raw, step

    def get(i):
        a = g["accessors"][i]
        raw, step = view(a["bufferView"])
        kind, n = np.dtype(kinds[a["componentType"]]), wide[a["type"]]
        step = step or kind.itemsize * n
        rows = np.frombuffer(raw, "u1", offset=a.get("byteOffset", 0), count=(a["count"] - 1) * step + kind.itemsize * n)
        rows = np.lib.stride_tricks.as_strided(rows, (a["count"], kind.itemsize * n), (step, 1)).copy().view(kind)
        if a.get("normalized"):
            rows = rows / np.iinfo(kind).max
        return rows

    part, skin, nodes = g["meshes"][0]["primitives"][0], g["skins"][0], g["nodes"]
    up = {c: i for i, x in enumerate(nodes) for c in x.get("children", [])}
    joints = skin["joints"]

    def parent(i):
        i = up.get(i)
        while i is not None and i not in joints:
            i = up.get(i)
        return -1 if i is None else joints.index(i)
    has = part["attributes"]
    points = get(has["POSITION"]).astype("f8") + MOVED
    held = np.linalg.inv(get(skin["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1).astype("f8"))
    share = get(has["WEIGHTS_0"]).astype("f4")
    return (points, get(part["indices"]).reshape(-1, 3), get(has["JOINTS_0"]).astype("i4"), share / share.sum(1, keepdims=True),
            held[:, :3, 3] + MOVED, [nodes[i]["name"] for i in joints], np.array([parent(i) for i in joints]))


# --- her bones ---------------------------------------------------------------------------------------------------

def next_bones():
    """Which bone each bone points at."""
    to = {"neck_01": "neck_02", "neck_02": "head", "spine_05": "neck_01"} | {f"spine_0{i}": f"spine_0{i + 1}" for i in (1, 2, 3, 4)}
    for s in "lr":
        for a, b in (("clavicle", "upperarm"), ("upperarm", "lowerarm"), ("lowerarm", "hand"), ("calf", "foot"), ("foot", "ball")):
            to[f"{a}_{s}"] = f"{b}_{s}"
        for f in ("index", "middle", "ring", "pinky", "thumb"):
            to |= {f"{f}_metacarpal_{s}": f"{f}_01_{s}", f"{f}_01_{s}": f"{f}_02_{s}", f"{f}_02_{s}": f"{f}_03_{s}"}
    return to


def make_bones(joints, names, parent):
    """Her bones as modelled and in the plain figure's rest pose, and how much each part has to be stretched."""
    plain = json.loads((HERE / "Saved/elf/mannequin.json").read_text())
    world = np.array([plain["ref"]["world"][plain["names"].index(n)] for n in names])
    rest, stand = np.array([turn_of(q[3:7]) for q in world]), world[:, :3]
    at, count, to = {n: i for i, n in enumerate(names)}, len(names), next_bones()
    x = unreal(joints)
    for key, line in FINGERS.items():
        finger, s = key.split("_")
        bones = [f"{finger}_0{i}_{s}" for i in (1, 2, 3)]
        for n, p in zip(bones if finger == "thumb" else [f"{finger}_metacarpal_{s}"] + bones, line):
            x[at[n]] = unreal(p)

    depth = lambda i: 0 if parent[i] < 0 else 1 + depth(parent[i])
    order = sorted(range(count), key=depth)
    turned = np.tile(np.eye(3), (count, 1, 1))              # how far each bone is turned away from the rest pose
    for i in order:
        n, s = names[i], names[i][-1]
        above = turned[parent[i]] if parent[i] >= 0 else np.eye(3)
        was = lambda a, b: above @ (stand[at[b]] - stand[at[a]])
        now = lambda a, b: x[at[b]] - x[at[a]]
        if n == "head":
            turned[i] = tilt(HEAD_UP)
        elif n in ("pelvis", "root") or n.startswith("ik_"):
            pass
        elif n in ("thigh_l", "thigh_r"):
            c, f = f"calf_{s}", f"foot_{s}"
            turned[i] = by_two(was(n, c), was(c, f), now(n, c), now(c, f)) @ above
        elif n in ("hand_l", "hand_r"):
            a, b, c = (f"{q}_01_{s}" for q in ("middle", "index", "pinky"))
            turned[i] = by_two(was(n, a), was(c, b), now(n, a), now(c, b)) @ above
        else:
            turned[i] = shortest(was(n, to[n]), now(n, to[n])) @ above if n in to else above
        if n in TOES_UP:
            turned[i] = turned[i] @ tilt(TOES_UP[n])
    model = turned @ rest

    step, long = np.zeros((count, 3)), np.ones(count)
    for i in range(count):
        if parent[i] >= 0:
            step[i] = model[parent[i]].T @ (x[i] - x[parent[i]])
    length = lambda a, b: np.linalg.norm(x[at[a]] - x[at[b]])
    for a, b in (("thigh", "calf"), ("calf", "foot"), ("foot", "ball"), ("upperarm", "lowerarm"), ("lowerarm", "hand")):
        both = (length(a + "_l", b + "_l") + length(a + "_r", b + "_r")) / 2          # the legs were 6 cm apart
        for s in "lr":
            long[at[f"{a}_{s}"]] = both / length(f"{a}_{s}", f"{b}_{s}")
    for i, n in enumerate(names):
        p = parent[i]
        if "twist" in n:
            long[i] = long[p]
        if p >= 0 and ("twist" in n or to.get(names[p]) == n):
            step[i] *= long[p]
    for a in ("calf", "foot", "ball", "upperarm", "lowerarm", "hand"):               # and at the same place on both sides
        l, r = at[a + "_l"], at[a + "_r"]
        even = (np.abs(step[l]) + np.abs(step[r])) / 2
        for i in (l, r):
            step[i] = np.where(np.abs(step[i]) > 1e-6, np.sign(step[i]), 0) * even

    own = np.array([rest[i] if parent[i] < 0 else rest[parent[i]].T @ rest[i] for i in range(count)])

    def put():
        g = np.zeros((count, 4, 4))
        for i in order:
            m = place(own[i], step[i])
            g[i] = m if parent[i] < 0 else g[parent[i]] @ m
        return g
    hips, ball = at["pelvis"], at["ball_l"]
    step[at["root"]], step[hips] = 0, stand[hips]
    step[hips][2] -= put()[ball][2, 3] - stand[ball][2] - LIFT
    for a, b in (("ik_foot_l", "foot_l"), ("ik_foot_r", "foot_r"), ("ik_hand_gun", "hand_r"), ("ik_hand_l", "hand_l"), ("ik_hand_r", "hand_r")):
        g = put()
        step[at[a]] = (np.linalg.inv(g[parent[at[a]]]) @ g[at[b]])[:3, 3]
    bring = np.array([np.diag([long[i], 1, 1, 1]) @ np.linalg.inv(place(model[i], x[i])) for i in range(count)])
    return put(), bring, x


def take_weights(points, normals, there, faces, joint, share, count):
    """Weights from Tripo's copy, by place and by direction of the surface, so that thin cloth does not mix up its two sides."""
    flat = np.cross(there[faces[:, 1]] - there[faces[:, 0]], there[faces[:, 2]] - there[faces[:, 0]])
    out = np.zeros_like(there)
    for k in range(3):
        np.add.at(out, faces[:, k], flat)
    out /= np.linalg.norm(out, axis=1)[:, None] + 1e-12
    full = np.zeros((len(there), count), "f4")
    np.add.at(full, (np.arange(len(there))[:, None], joint), share)
    far, near = cKDTree(np.hstack([there, out * .012])).query(np.hstack([points, normals * .012]), k=4)
    w = 1 / (far + 1e-4) ** 2
    return np.einsum("vk,vkb->vb", w / w.sum(1, keepdims=True), full[near])


# --- the train ---------------------------------------------------------------------------------------------------

def hang_train(points, normals, weights, train, rest, bring, joints, names):
    hips = names.index("pelvis")
    q = points[:, :2] - MIDDLE
    way, wide, high = np.arctan2(q[:, 0], -q[:, 1]), np.hypot(*q.T), points[:, 2]
    line = np.zeros((8, 5, 3))
    for k, a in enumerate(TRAIN_TURN):
        for j, y in enumerate(TRAIN_HIGH):
            s = np.where(train & (abs(high - min(y, .385 * TALL)) < .03 * TALL))[0]
            off = abs(way[s] - a)
            s = s[off <= max(np.radians(14), np.sort(off)[60])]              # the hem does not go all the way round
            r = np.median(wide[s]) if j < 4 else np.percentile(wide[s], 70)
            line[k, j] = [MIDDLE[0] + r * np.sin(a), MIDDLE[1] - r * np.cos(a), y]

    # in the rest pose the hips are lower than in the model: the train gets shorter and still ends on the floor
    move = rest[hips][:3, 3] - joints[hips]
    low = (TRAIN_TOP + move[2]) / TRAIN_TOP
    down = lambda p: np.concatenate([p[..., :2] + move[:2], np.where(p[..., 2:] < TRAIN_TOP, p[..., 2:] * low, p[..., 2:] + move[2])], -1)
    free = np.where(train, np.clip((TRAIN_TOP - high) / (TRAIN_TOP - TRAIN_FREE), 0, 1), 0)
    free = free * free * (3 - 2 * free)
    weights = weights.astype("f8")
    all_bones = rest @ bring
    body, turn = carry(weights.astype("f4"), all_bones.astype("f4"), points)
    body, body_n = body.astype("f8"), np.einsum("vij,vj->vi", turn, normals)
    body_n /= np.linalg.norm(body_n, axis=1)[:, None] + 1e-9
    top = np.where(train & (free < 1))[0]                                    # its top takes the weights of the skirt it hangs on
    skirt = ~train & (high > TRAIN_TOP * .985) & (high < TRAIN_TOP * 1.05) & (wide > .085 * TALL)
    near = cKDTree(np.c_[way[skirt] * 15, wide[skirt]]).query(np.c_[way[top] * 15, np.minimum(wide[top], .135 * TALL)], k=6)[1]
    weights[top] = weights[skirt][near].mean(1)
    weights[free >= 1] = 0
    body[top] = carry(weights[top], all_bones, points[top])[0]
    free = free[:, None]
    long_n = normals / np.array([1, 1, low])
    long_n /= np.linalg.norm(long_n, axis=1)[:, None] + 1e-9
    points = body * (1 - free) + down(points) * free
    normals = body_n * (1 - free) + long_n * free

    line, new, places, above = down(line), [], [], []
    for k in range(8):
        for j in range(4):
            along = unit(line[k, j + 1] - line[k, j])
            side = unit(np.cross([np.sin(TRAIN_TURN[k]), -np.cos(TRAIN_TURN[k]), 0], along))
            above.append(hips if j == 0 else len(names) + len(new) - 1)
            new.append(f"train_{'abcdefgh'[k]}_0{j + 1}")
            places.append(place(np.stack([along, side, np.cross(along, side)], 1), line[k, j]))
    across = np.interp(way, TRAIN_TURN, np.arange(8))
    along = np.clip(np.interp(-high, -TRAIN_HIGH, np.arange(5)), .5, 3.5) - .5
    hold = lambda v, i: np.clip(1 - abs(v - i), 0, 1)
    chain = np.stack([hold(across, k) * hold(along, j) for k in range(8) for j in range(4)], 1)
    return points, normals, np.hstack([weights * (1 - free), chain * free]), new, places, above


# --- writing -----------------------------------------------------------------------------------------------------

def picture(name):
    if isinstance(name, bytes):           # a finished picture, from figure/unicorn_bones.py
        return name
    if name is None:                      # the closing skin has no roughness or relief of its own: even and matt
        out = io.BytesIO()
        Image.new("RGB", (8, 8), (255, 158, 0)).save(out, "PNG")
        return out.getvalue()
    if name != "tex1.jpeg":
        return (SOURCE / name).read_bytes()
    red, rough, metal = Image.open(SOURCE / name).convert("RGB").split()
    rough = rough.point([round(255 * MATTE + v * (1 - MATTE)) for v in range(256)])
    out = io.BytesIO()
    Image.merge("RGB", (red, rough, metal)).save(out, "JPEG", quality=95)
    return out.getvalue()


def write(file, parts, rest, names, parent):
    """A GLB; Unreal swaps y and z when it reads one, so they are swapped here first.
    A part is (material, its pictures or None, points, normals, uv, faces, weights). The uv may have two columns more: a second set."""
    swap = np.eye(4)[[0, 2, 1, 3]]
    bones = swap @ rest @ swap
    bones[:, :3, 3] /= 100
    back = np.linalg.inv(bones)
    nodes = []
    for i, n in enumerate(names):
        m = bones[i] if parent[i] < 0 else back[parent[i]] @ bones[i]
        kids = [int(c) for c in np.where(parent == i)[0]]
        nodes.append(dict(name=n, translation=m[:3, 3].tolist(), rotation=quaternion(m[:3, :3]).tolist(), **(dict(children=kids) if kids else {})))
    nodes.append(dict(name=file.stem, mesh=0, skin=0))
    views, blob, rows, images, materials, pieces = [], bytearray(), [], [], [], []

    def add(data, target=None):
        views.append(dict(buffer=0, byteOffset=len(blob), byteLength=len(data), **(dict(target=target) if target else {})))
        blob.extend(data + b"\0" * (-len(data) % 4))
        return len(views) - 1

    def row(data, kind, n, shape, target=None, **more):
        rows.append(dict(bufferView=add(data, target), componentType=kind, count=n, type=shape, **more))
        return len(rows) - 1

    def image(name, source):
        data = picture(source)
        images.append(dict(name=name, bufferView=add(data), mimeType="image/png" if data[:4] == b"\x89PNG" else "image/jpeg"))
        return dict(index=len(images) - 1)

    for material, pictures, points, normals, uv, faces, weights in parts:
        joint, share = np.zeros((len(weights), 4), "u1"), np.zeros((len(weights), 4), "u2")
        for at in range(0, len(weights), 200000):                  # in pieces: saves memory while Unreal is open
            part = weights[at:at + 200000]
            best = np.argsort(-part, 1)[:, :4]
            some = np.take_along_axis(part, best, 1).astype("f8")
            some = np.round(some / some.sum(1, keepdims=True) * 65535).astype(int)
            some[:, 0] += 65535 - some.sum(1)
            joint[at:at + 200000], share[at:at + 200000] = best, some
        normals = normals / (np.linalg.norm(normals, axis=1)[:, None] + 1e-9)
        p, n = (points[:, [0, 2, 1]] / 100).astype("<f4"), len(points)
        has = dict(POSITION=row(p.tobytes(), 5126, n, "VEC3", 34962, min=p.min(0).tolist(), max=p.max(0).tolist()),
                   NORMAL=row(normals[:, [0, 2, 1]].astype("<f4").tobytes(), 5126, n, "VEC3", 34962),
                   **{f"TEXCOORD_{k // 2}": row(uv[:, k:k + 2].astype("<f4").tobytes(), 5126, n, "VEC2", 34962) for k in range(0, uv.shape[1], 2)},
                   JOINTS_0=row(joint.astype("u1").tobytes(), 5121, n, "VEC4", 34962),
                   WEIGHTS_0=row(share.astype("<u2").tobytes(), 5123, n, "VEC4", 34962, normalized=True))
        pieces.append(dict(attributes=has, indices=row(faces.astype("<u4").tobytes(), 5125, faces.size, "SCALAR", 34963), material=len(materials)))
        if pictures is None:
            materials.append(dict(name=material))
            continue
        look = dict(baseColorTexture=image(material + "Color", pictures[0]), metallicRoughnessTexture=image(material + "Rough", pictures[1]))
        materials.append(dict(name=material, pbrMetallicRoughness=look, **(dict(normalTexture=image(material + "Normal", pictures[2])) if pictures[2] else {})))
    root = names.index("root")
    held = row(back.transpose(0, 2, 1).astype("<f4").tobytes(), 5126, len(names), "MAT4")
    g = dict(asset=dict(version="2.0"), scene=0, scenes=[dict(nodes=[root, len(names)])], nodes=nodes,
             skins=[dict(joints=list(range(len(names))), inverseBindMatrices=held, skeleton=root)], meshes=[dict(name=file.stem, primitives=pieces)],
             materials=materials, textures=[dict(source=i) for i in range(len(images))], images=images, accessors=rows, bufferViews=views,
             buffers=[dict(byteLength=len(blob))])
    text = json.dumps(g).encode()
    text += b" " * (-len(text) % 4)
    with open(file, "wb") as out:
        out.write(struct.pack("<4sII", b"glTF", 2, 28 + len(text) + len(blob)) + struct.pack("<I4s", len(text), b"JSON") + text + struct.pack("<I4s", len(blob), b"BIN\0"))
        out.write(blob)


def finer(mesh, faces):
    """Splits the chosen triangles into four and rounds them a little by the direction of the surface; triangles beside them are
    split where they touch, so that no gap opens. Returns the mesh and, for every new triangle, the one it came from."""
    p, n, uv, tri, train = (mesh[k] for k in ("P", "N", "U", "I", "train"))
    tri = tri.astype("i8")
    edge = np.stack([tri, np.roll(tri, -1, 1)], -1)                                  # triangle, side, two points
    low, high = edge.min(-1), edge.max(-1)
    key = low * len(p) + high
    # points that lie on the same place belong together, though the picture has a seam there
    _, same = np.unique(np.round(p / 2e-6).astype("i8"), axis=0, return_inverse=True)
    same = same.ravel()
    place = np.minimum(same[edge[..., 0]], same[edge[..., 1]]) * (same.max() + 1) + np.maximum(same[edge[..., 0]], same[edge[..., 1]])
    split = np.isin(place, np.unique(place[faces]))
    cut, where = np.unique(key[split], return_inverse=True)
    a, b = cut // len(p), cut % len(p)
    ground = np.zeros((same.max() + 1, 3))
    np.add.at(ground, same, n)
    ground = (ground / (np.linalg.norm(ground, axis=1)[:, None] + 1e-12))[same]      # one direction per place, so both sides of a seam move alike
    middle = (p[a] + p[b]) / 2
    onto = lambda i: middle - ((middle - p[i]) * ground[i]).sum(1)[:, None] * ground[i]
    smooth = (ground[a] * ground[b]).sum(1) > .5                                      # sharp hems stay sharp
    round_ = np.where(smooth[:, None], middle * .4 + (onto(a) + onto(b)) * .3, middle)
    seam = np.abs(uv[a] - uv[b]).max(1) > .5
    new = np.full(tri.shape, -1)
    new[split] = where.ravel() + len(p)
    out, parent = [tri[~split.any(1)]], [np.where(~split.any(1))[0]]
    for turn in range(3):
        t, m = np.roll(tri, -turn, 1), np.roll(new, -turn, 1)
        s = m >= 0
        one, two = s[:, 0] & ~s[:, 1] & ~s[:, 2], s[:, 0] & s[:, 1] & ~s[:, 2]
        rows = lambda k, *corners: (out.append(np.stack([c[k] for c in corners], 1)), parent.append(np.where(k)[0]))
        rows(one, t[:, 0], m[:, 0], t[:, 2]), rows(one, m[:, 0], t[:, 1], t[:, 2])
        rows(two, t[:, 0], m[:, 0], t[:, 2]), rows(two, m[:, 0], m[:, 1], t[:, 2]), rows(two, m[:, 0], t[:, 1], m[:, 1])
    all_ = (new >= 0).all(1)
    t, m = tri[all_], new[all_]
    for corners in ((t[:, 0], m[:, 0], m[:, 2]), (m[:, 0], t[:, 1], m[:, 1]), (m[:, 2], m[:, 1], t[:, 2]), (m[:, 0], m[:, 1], m[:, 2])):
        out.append(np.stack(corners, 1)), parent.append(np.where(all_)[0])
    direction = n[a] + n[b]
    direction = direction / (np.linalg.norm(direction, axis=1)[:, None] + 1e-12)
    if seam.any():
        print(f"{seam.sum()} new points lie on a wrap of the picture")
    return dict(P=np.r_[p, round_].astype("f4"), N=np.r_[n, direction].astype("f4"), U=np.r_[uv, (uv[a] + uv[b]) / 2].astype("f4"),
                I=np.concatenate(out).astype("u4"), train=np.r_[train, train[a] & train[b]]), np.concatenate(parent)


def calm(points, faces, weights):
    """Single points that hang on another bone than all their neighbours make thin spikes when she moves: they take over what their neighbours have."""
    from scipy.sparse import coo_matrix, diags
    _, same = np.unique(np.round(points / 2e-4).astype("i8"), axis=0, return_inverse=True)
    t = same.ravel()[faces.astype("i8")]
    a, b = np.concatenate([t[:, 0], t[:, 1], t[:, 2]]), np.concatenate([t[:, 1], t[:, 2], t[:, 0]])
    n = same.max() + 1
    near = coo_matrix((np.ones(2 * len(a), "f4"), (np.r_[a, b], np.r_[b, a])), shape=(n, n)).tocsr()
    near.data[:] = 1
    near = diags((1 / np.maximum(np.asarray(near.sum(1)).ravel(), 1)).astype("f4")) @ near
    first = np.zeros(n, "i8")
    first[same.ravel()] = np.arange(len(points))
    w, changed = weights[first].astype("f4"), np.zeros(n, bool)
    for _ in range(12):
        round_ = near @ w
        odd = np.abs(round_ - w).sum(1) > .55
        if not odd.any():
            break
        w[odd] = round_[odd]
        changed |= odd
    hit = changed[same.ravel()]
    weights[hit] = w[same.ravel()[hit]]
    print(f"{hit.sum()} points hung on the wrong bone")
    return weights


def fuller_chest(points, normals, weights, names):
    """The owner wanted the chest a little fuller. The front of the bodice moves outward as one piece, leaves and all, so that
    nothing cuts through anything else. What hangs on the arms, the neck or the head stays where it is."""
    trunk = np.clip(weights[:, [names.index(f"spine_0{i}") for i in (2, 3, 4, 5)]].sum(1), 0, 1)
    way = unit(np.array([0, 1, .08]))

    def far(p):
        return CHEST["more"] * trunk * np.max([np.exp(-(((p - np.array(m)) / CHEST["fade"]) ** 2).sum(1)) for m in CHEST["at"]], 0)
    here, step = far(points), .1
    slope = np.stack([(far(points + step * a) - here) / step for a in np.eye(3)], 1)
    turned = normals - slope * (normals @ way / (1 + slope @ way))[:, None]                 # the surface looks another way too
    return points + here[:, None] * way, turned / (np.linalg.norm(turned, axis=1)[:, None] + 1e-9), here


def put_on_face(face, own_neck, weights, bones, names):
    """The face with eyes and lashes, and the skin that closes it, in the rest pose. Everything hangs on the head;
    the neck takes the weights of the old neck at the collar and changes to the head on its way up."""
    out = []
    tree = cKDTree(own_neck)
    for part in ("face", "skin"):
        p, n, on = (face[f"{part}_{k}"].astype("f8") for k in ("P", "N", "head"))
        w = np.zeros((len(p), weights.shape[1]))
        low = on < 1
        if low.any():
            far, near = tree.query(p[low], k=12)
            share = 1 / (far + 1e-4) ** 2
            w[low] = np.einsum("vk,vkb->vb", share / share.sum(1, keepdims=True), weights[near]) * (1 - on[low])[:, None]
        w[:, names.index("head")] += on
        points, turn = carry(w, bones, unreal(p))
        out.append((points, np.einsum("vij,vj->vi", turn, n[:, [0, 2, 1]]), face[f"{part}_U"], face[f"{part}_I"], w))
    return out


def main():
    there, copy_faces, joint, share, joints, names, parent = read_tripo()
    mesh = np.load(SOURCE / ("elf_light.npz" if "light" in sys.argv else "elf_free.npz"))
    mesh = {k: mesh[k] for k in mesh.files}
    whole_head = "light" not in sys.argv                 # the face was fitted to the full surface
    face = np.load(SOURCE / "face.npz") if whole_head else None
    gone = face["gone"] if whole_head else None
    if whole_head:                                       # the owner wanted more triangles in the long skirt: its were twice as wide as those of the body
        mesh, came = finer(mesh, mesh["train"][mesh["I"].astype("i8")].all(1))
        gone = gone[came]
    rest, bring, x = make_bones(joints, names, parent)
    weights = take_weights(mesh["P"], mesh["N"], there, copy_faces, joint, share, len(names))
    weights = calm(mesh["P"] * TALL, mesh["I"], weights)
    parts = []
    if whole_head:
        old = np.unique(mesh["I"][gone])                 # her old neck and head say how the new neck moves
        parts = put_on_face(face, mesh["P"][old], weights[old], rest @ bring, names)
        mesh["I"] = mesh["I"][~gone]
    points, normals, more = fuller_chest(unreal(mesh["P"]), mesh["N"][:, [0, 2, 1]].astype("f8"), weights, names)
    print(f"chest: {(more > .1).sum()} points moved, at most {more.max():.1f} cm")
    points, normals, weights, new, places, above = hang_train(points, normals, weights, mesh["train"], rest, bring, x, names)
    names, parent, rest = names + new, np.r_[parent, above], np.concatenate([rest, places])
    used, faces = np.unique(mesh["I"], return_inverse=True)
    whole = [("Elf", ("tex0.jpeg", "tex1.jpeg", "tex2.png"), points[used], normals[used], mesh["U"][used], faces.reshape(-1, 3), weights[used])]
    looks = [("ElfFace", ("face_color.jpg", "face_rough.jpg", "face_normal.png")), ("ElfSkin", ("skin_color.png", None, None))]
    for look, (p, n, uv, i, w) in zip(looks, parts):
        whole.append((*look, p, n, uv, i, np.hstack([w, np.zeros((len(w), len(new)))])))
    write(SOURCE / "elf_bones.glb", whole, rest, names, parent)
    print(f"{len(names)} bones, {sum(len(p[5]) for p in whole)} faces, {points[:, 2].max():.1f} cm tall, lowest point {points[:, 2].min():.1f} cm")


if __name__ == "__main__":
    main()
