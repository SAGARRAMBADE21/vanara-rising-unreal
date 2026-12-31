"""Step 5: the whole figure on the finest mesh: face details, veins, sinews. python detail.py -> cache/body.npz"""
from mh import *
from tools import *
from head import detail

d = np.load(CACHE / "muscles.npz")
S, f = subdivide(d["f"], len(d["v"]))
v = S @ d["v"].astype(float)
names = list(d["names"])
w = np.asarray(S @ d["w"], np.float32); along = S @ d["along"]
J = dict(zip(d["jn"], d["jp"]))
s = Skin(v, f)
detail(s, d["eye"], float(d["eyer"]))
grp = lambda *a: w[:, [i for i, n in enumerate(names) if n.startswith(a)]].sum(1)
arm = np.where((grp("upperarm", "lowerarm", "wrist", "metacarpal", "finger") > 0.5) & (s.v[:, 0] > 0))[0]


def frame(a, b, front=(0, -1.0, 0), out=(1.0, 0, 0)):
    A, C = J[a], J[b]; u = C - A; l = np.linalg.norm(u); u = u / l
    fr = np.array(front) - u * (np.array(front) @ u); fr /= np.linalg.norm(fr)
    ou = np.array(out) - u * (np.array(out) @ u) - fr * (np.array(out) @ fr); ou /= np.linalg.norm(ou)
    return A, u, l, fr, ou


FR = {"up": frame("upperarm01.L", "lowerarm01.L"), "lo": frame("lowerarm01.L", "wrist.L"), "ha": frame("wrist.L", "finger3-1.L")}


def on(limb, t, ang):
    A, u, l, fr, ou = FR[limb]
    r = s.v[arm] - A; tt = r @ u; q = r - tt[:, None] * u
    da = (np.degrees(np.arctan2(q @ ou, q @ fr)) - ang + 180) % 360 - 180
    e = ((tt - t * l) / 0.006) ** 2 + (da / 5) ** 2 + (np.linalg.norm(q, axis=1) / 0.12) ** 2
    return s.v[arm[np.argmin(e)]]


H = np.zeros(len(s.v))
VEINS = [  # (limb, t, angle), width, height
    ([("up", .35, 40), ("up", .55, 34), ("up", .78, 30), ("up", .97, 22), ("lo", .12, 2), ("lo", .30, 350), ("lo", .48, 356), ("lo", .66, 340)], .0030, .0016),
    ([("up", .97, 22), ("lo", .06, 330), ("lo", .20, 318), ("lo", .42, 325), ("lo", .60, 312), ("lo", .82, 318)], .0026, .0013),
    ([("lo", .30, 350), ("lo", .40, 20), ("lo", .58, 32), ("lo", .78, 40), ("lo", .94, 62)], .0028, .0015),
    ([("lo", .48, 80), ("lo", .64, 70), ("lo", .80, 84), ("lo", .97, 88)], .0026, .0012),
    ([("lo", .94, 62), ("ha", .20, 70), ("ha", .50, 80), ("ha", .78, 66)], .0026, .0015), ([("lo", .97, 88), ("ha", .28, 100), ("ha", .52, 92), ("ha", .80, 108)], .0024, .0014),
]
for pts, wd, hi in VEINS:
    p = np.array([on(*q) for q in pts])
    c = curve(p, 24); rng = np.random.default_rng(int(wd * 1e5))
    H = np.maximum(H, s.belly(p, wd * 1.5, hi, edge=1.0, ends=.15, depth=.008))
s.raise_(H, 2); s.refresh(3)
# fine unevenness of the flesh, so that nothing looks turned on a lathe
rng = np.random.default_rng(1)
nz = rng.normal(0, 1, len(s.v))
for _ in range(60): nz = s.L @ nz
nz /= nz.std()
head = grp("head", "jaw", "eye", "levator", "oculi", "orbicularis", "oris", "risorius", "special", "temporalis")
s.v += s.ns * (nz * 0.00022 * np.clip(1 - head, 0, 1))[:, None]
s.refresh(2)
np.savez(CACHE / "body.npz", v=s.v.astype(np.float32), f=f.astype(np.int32), w=w, along=along.astype(np.float32), n=s.n.astype(np.float32),
         **{k: d[k] for k in ("names", "jn", "jp", "tail", "tailr", "eye", "eyer", "head", "ft", "vt", "f0")})
from head import ball
E, R = d["eye"], float(d["eyer"])
p1, q1 = ball(E, R); p2, q2 = ball(E * [-1, 1, 1], R)
np.savez(CACHE / "body_look.npz", **{"body:v": s.v.astype(np.float32), "body:f": f, "eyes:v": np.r_[p1, p2], "eyes:f": np.r_[q1, q2 + len(p1)]}, head=d["head"])
print(len(s.v), "points", len(f), "quads")
