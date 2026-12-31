"""The unicorn's skeleton and which point hangs on which bone. Used by figure/unicorn_bones.py and figure/unicorn_moves.py, not run by itself.

The owner's model is a sculpture of a prancing horse with a mane and a tail of leaves. Places here are parts of its height
(1 = tip of the horn): x to its left, y forward, z up, origin on the ground in the middle of the trunk. All joints were
measured on the model."""
import numpy as np

TALL = 262.0                                       # cm for the height of 1; the back is then 155 cm high
MIDDLE, FORWARD = np.array([-.039, .061]), np.array([.729, .684])          # of the trunk, in the file's own x and z
HIPS, CHEST = np.array([.052, -.22]), np.array([.018, .20])                # the trunk is a little askew; this line becomes straight

JOINTS = {                                         # name: (parent, place), before the trunk is made straight
    "root": (None, (.035, 0, 0)), "pelvis": ("root", (.051, -.21, .49)), "spine_01": ("pelvis", (.045, -.12, .505)), "spine_02": ("spine_01", (.033, .0, .50)),
    "spine_03": ("spine_02", (.022, .11, .50)), "saddle": ("spine_02", (.040, -.075, .60)), "neck_01": ("spine_03", (.015, .195, .56)), "neck_02": ("neck_01", (.006, .235, .66)),
    "neck_03": ("neck_02", (-.004, .255, .75)), "head": ("neck_03", (-.010, .272, .82)), "mane_l": ("neck_02", (.075, .16, .70)), "mane_r": ("neck_02", (-.070, .16, .70)),
    "tail_01": ("pelvis", (.057, -.29, .515)), "tail_02": ("tail_01", (.066, -.345, .465)), "tail_03": ("tail_02", (.064, -.385, .37)), "tail_04": ("tail_03", (.066, -.41, .26)), "tail_05": ("tail_04", (.060, -.41, .15)),
    "thigh_l": ("pelvis", (.108, -.20, .47)), "shin_l": ("thigh_l", (.136, -.130, .395)), "cannon_hl": ("shin_l", (.104, -.230, .210)), "hoof_hl": ("cannon_hl", (.092, -.264, .090)),
    "thigh_r": ("pelvis", (-.008, -.20, .47)), "shin_r": ("thigh_r", (.002, -.085, .430)), "cannon_hr": ("shin_r", (.008, -.138, .245)), "hoof_hr": ("cannon_hr", (.002, -.025, .180)),
    "arm_l": ("spine_03", (.085, .265, .50)), "forearm_l": ("arm_l", (.098, .215, .460)), "cannon_fl": ("forearm_l", (.115, .400, .425)), "hoof_fl": ("cannon_fl", (.131, .392, .320)),
    "arm_r": ("spine_03", (-.050, .235, .49)), "forearm_r": ("arm_r", (-.070, .185, .430)), "cannon_fr": ("forearm_r", (-.048, .322, .290)), "hoof_fr": ("cannon_fr", (-.027, .334, .205))}
ENDS = {"head": (-.032, .372, .665), "tail_05": (.050, -.40, .05), "hoof_hl": (.097, -.262, .0), "hoof_hr": (.0, .040, .110), "hoof_fl": (.117, .412, .212), "hoof_fr": (-.024, .372, .130),
        "mane_l": (.09, .10, .50), "mane_r": (-.10, .10, .50), "saddle": (.040, -.075, .66)}
NAMES = list(JOINTS)
PARENT = np.array([-1 if p is None else NAMES.index(p) for p, _ in JOINTS.values()])
LEGS = {"hl": ("thigh_l", "shin_l", "cannon_hl", "hoof_hl"), "hr": ("thigh_r", "shin_r", "cannon_hr", "hoof_hr"),
        "fl": ("arm_l", "forearm_l", "cannon_fl", "hoof_fl"), "fr": ("arm_r", "forearm_r", "cannon_fr", "hoof_fr")}

step = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x) - a) / (b - a), 0, 1))
_along = (CHEST - HIPS) / np.linalg.norm(CHEST - HIPS)
_center = (CHEST + HIPS) / 2


def straight(p):
    """Turns the trunk so that it points along y, and puts its middle on x = 0, y = 0."""
    p = np.asarray(p, "f8")
    q = p[..., :2] - _center
    return np.stack([q[..., 0] * _along[1] - q[..., 1] * _along[0], q @ _along, p[..., 2]], -1)


def from_file(p, places=True):
    """Points (or directions) of the owner's file, whose height is 1, in the unicorn's own space."""
    side = np.array([FORWARD[1], -FORWARD[0]])
    q = p[:, [0, 2]] - (MIDDLE if places else 0)
    q = np.stack([q @ side, q @ FORWARD / (FORWARD @ FORWARD) ** .5, p[:, 1]], 1)
    return straight(q) if places else straight(q + np.r_[_center, 0]) 


def joints():
    """Places of all joints and of the far end of every bone, straight."""
    at = straight([p for _, p in JOINTS.values()])
    end = at.copy()
    for i, n in enumerate(NAMES):
        kids = [k for k in range(len(NAMES)) if PARENT[k] == i and NAMES[k] not in ("saddle", "mane_l", "mane_r", "tail_01") and not NAMES[k].startswith(("thigh", "arm"))]
        end[i] = straight(ENDS[n]) if n in ENDS else at[kids[0]] if kids else at[i]
    at[0, :2] = end[0, :2] = 0
    return at, end


def parts(p, green):
    """Which points surely belong to one leg or to the tail. Below the belly the five hang apart: they are followed from
    one small cube of points to the next. p: straight places."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    low = np.where(p[:, 2] < .30)[0]
    cubes, cube = np.unique(np.floor(p[low] / .007).astype("i8"), axis=0, return_inverse=True)
    code = lambda c: (c[:, 0] + 4096) * 2 ** 26 + (c[:, 1] + 4096) * 2 ** 13 + c[:, 2]
    keys = code(cubes)
    order = np.argsort(keys)
    links = []
    for way in ((1, 0, 0), (0, 1, 0), (0, 0, 1), (1, 1, 0), (1, -1, 0), (1, 0, 1), (1, 0, -1), (0, 1, 1), (0, 1, -1)):
        want = code(cubes + np.array(way))
        at = np.clip(np.searchsorted(keys, want, sorter=order), 0, len(keys) - 1)
        hit = keys[order[at]] == want
        links.append(np.stack([np.where(hit)[0], order[at[hit]]]))
    a, b = np.concatenate(links, 1)
    piece = connected_components(coo_matrix((np.ones(len(a)), (a, b)), shape=(len(keys),) * 2))[1][cube.ravel()]
    out = np.full(len(p), "", dtype="<U4")
    for k in np.argsort(-np.bincount(piece))[:5]:
        i = low[piece == k]
        x, y, _ = p[i].mean(0)
        out[i] = "tail" if y < -.33 else ("f" if y > 0 else "h") + ("l" if x > 0 else "r")
    x, y, z = p.T
    loose = out == ""
    out[loose & (y < -.30) & (z < .50)] = "tail"
    out[loose & (y > .262) & (z < .485 + .25 * (y - .262)) & (x > .035)] = "fl"         # the raised foreleg sticks out in front of the chest
    known, alone = np.where((out != "") & (z < .32))[0][::12], np.where((out == "") & (z < .30))[0]
    if len(alone):                                                                        # single leaves and flowers go with what is next to them
        from scipy.spatial import cKDTree
        out[alone] = out[known[cKDTree(p[known]).query(p[alone])[1]]]
    return out


def chain(p, names, at, end, soft):
    """Weights along a row of bones: the nearest place on the line decides, and around each joint two bones share."""
    line = np.array([at[NAMES.index(n)] for n in names] + [end[NAMES.index(names[-1])]])
    long = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    best, where = np.full(len(p), 9e9), np.zeros(len(p))
    for a, b, s in zip(line[:-1], line[1:], long):
        d = b - a
        t = np.clip((p - a) @ d / (d @ d), 0, 1)
        far = ((p - a - t[:, None] * d) ** 2).sum(1)
        near = far < best
        best[near], where[near] = far[near], s + t[near] * np.linalg.norm(d)
    w = np.zeros((len(p), len(names)))
    left = np.ones(len(p))
    for k in range(len(names) - 1):
        over = step(where, long[k + 1] - soft, long[k + 1] + soft)
        w[:, k] = left * (1 - over)
        left = left * over
    w[:, -1] = left
    return w, np.sqrt(best)


def weights(p, green, leg):
    """Shares of all bones. p: straight places; green: leaves; leg: "hl", "hr", "fl", "fr", "tail" or "" for points that surely belong to one."""
    at, end = joints()
    out = np.zeros((len(p), len(NAMES)), "f4")
    col = lambda names: [NAMES.index(n) for n in names]
    x, y, z = p.T
    # trunk, neck and head
    trunk, _ = chain(p, ["pelvis", "spine_01", "spine_02", "spine_03"], at, end, .05)
    neck, _ = chain(p, ["neck_01", "neck_02", "neck_03", "head"], at, end, .035)
    a, b = at[NAMES.index("head")], end[NAMES.index("head")]
    t = np.clip((p - a) @ (b - a) / ((b - a) @ (b - a)), -.25, 1.1)
    off = np.linalg.norm(p - a - t[:, None] * (b - a), axis=1)
    skull = np.maximum.reduce([step(-off, -.085, -.050) * step(z, .60, .64), step(y, .27, .31) * step(z, .61, .66), step(z, .80, .84) * step(y, .23, .27)])
    neck = neck * (1 - skull[:, None])
    neck[:, 3] += skull
    # the neck begins on a slanting line from the withers to the chest; the mane hangs over it
    up = step(z + .55 * (y - .12), .515, .60) * step(y, -.16, -.06)
    leaves = green & (y > -.16) & (z > .40) & (leg == "")
    up = np.where(leaves, np.maximum(up, step(z, .40, .50)), up)
    out[:, col(["pelvis", "spine_01", "spine_02", "spine_03"])] = trunk * (1 - up)[:, None]
    out[:, col(["neck_01", "neck_02", "neck_03", "head"])] = neck * up[:, None]
    # loose leaves at the sides of the neck
    for side, s in (("mane_l", 1), ("mane_r", -1)):
        loose = np.where(leaves, step(x * s, .045, .10) * step(-z, -.80, -.66) * (1 - skull) * .75, 0)
        out *= (1 - loose)[:, None]
        out[:, NAMES.index(side)] += loose
    # legs: they grow out of the trunk, softly at the top; below the belly each point knows its leg
    for name, bones in LEGS.items():
        w, _ = chain(p, bones, at, end, .022)
        hind, s = name[0] == "h", 1 if name[1] == "l" else -1
        if hind:
            grow = (1 - step(z, .37, .50)) * step(-y, .03, .11)
        else:
            grow = (1 - step(z, .41, .52)) * step(y, .07, .15)
        grow = np.where(leaves, 0, grow * step(x * s, -.012, .012))
        grow = np.where(leg == name, 1, np.where(leg == "", grow, 0))
        out *= (1 - grow)[:, None]
        out[:, col(bones)] += w * grow[:, None]
    # tail
    w, _ = chain(p, [f"tail_0{i}" for i in range(1, 6)], at, end, .035)
    grow = np.where(leg == "tail", 1, np.where(green & (leg == ""), step(-y, .255, .285) * step(z, .28, .30), 0))
    out *= (1 - grow)[:, None]
    out[:, col([f"tail_0{i}" for i in range(1, 6)])] += w * grow[:, None]
    return out / out.sum(1, keepdims=True)
