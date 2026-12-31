"""Step 1: build, proportions and stance, on the coarse MakeHuman mesh (13,380 points).
python base.py -> cache/base_body.npz"""
from mh import *

HEIGHT = 2.10
BUILD = {                                   # MakeHuman's own shape targets
    "macrodetails/caucasian-male-young": .30, "macrodetails/african-male-young": .30, "macrodetails/asian-male-young": .40,
    "macrodetails/universal-male-young-maxmuscle-averageweight": .72, "macrodetails/universal-male-young-maxmuscle-maxweight": .28,
    "torso/torso-muscle-dorsi-incr": .8, "torso/torso-muscle-pectoral-incr": .7, "torso/torso-vshape-incr": .7, "torso/torso-scale-depth-incr": .25,
    "*arms/{}-upperarm-shoulder-muscle-incr": .9, "*arms/{}-upperarm-muscle-incr": .9, "*arms/{}-lowerarm-muscle-incr": 1.0,
    "*arms/{}-lowerarm-scale-horiz-incr": .35, "*arms/{}-lowerarm-scale-depth-incr": .35,
    "*hands/{}-hand-scale-incr": .55, "*hands/{}-hand-fingers-diameter-incr": .9,
    "*legs/{}-upperleg-muscle-incr": .8, "*legs/{}-lowerleg-muscle-incr": .9, "*feet/{}-foot-scale-incr": .25, "*feet/{}-foot-scale-horiz-incr": .5,
    "neck/neck-scale-horiz-incr": .9, "neck/neck-scale-depth-incr": .7, "neck/neck-scale-vert-decr": .8, "stomach/stomach-tone-incr": .8,
}


def step(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def rot(axis, deg):
    a = np.asarray(axis, float); a = a / np.linalg.norm(a); t = np.radians(deg)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + np.sin(t) * K + (1 - np.cos(t)) * K @ K


class Rig:
    """MakeHuman's default bones; turns are given in world axes, parents carry their children."""
    def __init__(self, p):
        self.bones = json.load(open(MPFB / "rigs/standard/rig.default.json"))
        self.bones = self.bones.get("bones", self.bones)
        j = joints(p)
        def at(h):
            s = h["strategy"]
            if s == "CUBE": return j[h["cube_name"].replace("joint-", "")]
            if s == "VERTEX": return p[h["vertex_index"]]
            return p[h["vertex_indices"]].mean(0)
        self.head = {k: at(b["head"]) for k, b in self.bones.items()}
        self.tail = {k: at(b["tail"]) for k, b in self.bones.items()}
        self.names, self.w = weights()

    def order(self):
        done = []
        def go(k):
            if k in done or k not in self.bones: return
            go(self.bones[k].get("parent") or ""); done.append(k)
        for k in self.bones: go(k)
        return done

    def pose(self, p, turns, moves={}):
        M = {}
        for k in self.order():
            par = self.bones[k].get("parent") or ""
            R0, t0 = M.get(par, (np.eye(3), np.zeros(3)))
            R = turns.get(k, np.eye(3)); h = self.head[k]
            # local: x -> R (x-h) + h + move ; then the parent
            R1 = R0 @ R; t1 = R0 @ (h - R @ h + np.asarray(moves.get(k, (0, 0, 0)))) + t0
            M[k] = (R1, t1)
        out = np.zeros_like(p[:BODY])
        for i, n in enumerate(self.names):
            w = self.w[:, i]; s = w > 0
            if s.any():
                R, t = M.get(n, (np.eye(3), np.zeros(3)))
                out[s] += w[s, None] * (p[:BODY][s] @ R.T + t)
        self.at = {k: M[k][0] @ self.head[k] + M[k][1] for k in M}
        self.end = {k: M[k][0] @ self.tail[k] + M[k][1] for k in M}
        self.M = M
        return out


def both(d):
    o = {}
    for k, r in d.items():
        o[k + ".L"] = r
        m = np.diag([-1.0, 1, 1]); o[k + ".R"] = m @ r @ m
    return o


def build():
    v, vt, f, ft = base()
    for k, x in BUILD.items():
        for s in (("l", "r") if k[0] == "*" else ("",)):
            v = v + target(k.lstrip("*").format(s)) * x
    p = turn(v)
    p[:, 2] -= p[:BODY, 2].min()
    p *= HEIGHT / p[:BODY, 2].max()
    rig = Rig(p)
    # arms hang down, slightly bent, a little away from the body
    a, b = rig.head["upperarm01.L"], rig.head["lowerarm01.L"]
    c = rig.head["wrist.L"]
    want_u = np.array([np.sin(np.radians(21)), 0.03, -np.cos(np.radians(21))]); want_u /= np.linalg.norm(want_u)
    def between(x, y):
        x = x / np.linalg.norm(x); y = y / np.linalg.norm(y); ax = np.cross(x, y); s = np.linalg.norm(ax)
        return rot(ax, np.degrees(np.arctan2(s, x @ y))) if s > 1e-9 else np.eye(3)
    up = b - a
    # part of the way is taken by the collar bone, so that the shoulder keeps its form
    sh = rot((0, 1, 0), 7) @ rot((0, 0, 1), 0)
    Ru = between(sh @ up, want_u)
    half = rot((1, 0, 0), 0)
    low = Ru @ sh @ (c - b)
    want_l = np.array([np.sin(np.radians(13)), -0.33, -np.cos(np.radians(13))])
    Rl = between(low, want_l)
    axis_l = want_l / np.linalg.norm(want_l)
    # turns are local (before the parents), so world turns are brought back
    P = sh
    tu = P.T @ Ru @ P
    P2 = P @ tu
    tl = P2.T @ (rot(axis_l, 24) @ Rl) @ P2
    t = {"clavicle": sh, "upperarm01": tu, "lowerarm01": tl}
    turns = both(t)
    # relaxed fingers
    for s, sg in ((".L", 1), (".R", -1)):
        for i, (r1, r2, r3) in enumerate(((0, 8, 14), (10, 22, 14), (15, 26, 16), (19, 28, 17), (22, 30, 18))):
            k = f"finger{i + 1}-"
            for n, deg in ((1, r1), (2, r2), (3, r3)):
                h = f"{k}{n}{s}"
                d = rig.tail[h] - rig.head[h]
                # curl axis: across the palm
                across = rig.head["finger2-1" + s] - rig.head["finger5-1" + s]
                ax = np.cross(np.cross(d, across), d) if i else np.cross(np.cross(d, across), d) * 0.5 + 0
                if deg: turns[h] = rot(ax, deg * sg * CURL)
        turns["wrist" + s] = np.eye(3)
    q = rig.pose(p, turns)
    return p, q, rig, f[(f < BODY).all(1)], ft[(f < BODY).all(1)], vt


CURL = -1

if __name__ == "__main__":
    p, q, rig, f, ft, vt = build()
    q[:, 2] -= q[:, 2].min()
    J = {k: rig.at[k] for k in rig.at}
    np.savez(CACHE / "base_body.npz", v=q, f=f, ft=ft, vt=vt, w=rig.w, names=np.array(rig.names),
             jn=np.array(list(J)), jp=np.array(list(J.values())), je=np.array([rig.end[k] for k in J]), head=(rig.at["eye.L"] * [0, 1, 1]))
    for k in ("eye.L", "clavicle.L", "upperarm01.L", "lowerarm01.L", "wrist.L", "finger3-3.L", "upperleg01.L", "lowerleg01.L", "foot.L", "neck01", "head"):
        print(k, J[k].round(3))
    print(q.min(0).round(3), q.max(0).round(3))
