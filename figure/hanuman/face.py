"""Step 2b: the face of a Vanara. A soft warp (radial functions) moves landmarks of the human head to their new places.
All landmarks are in millimetres and on the figure's left; they are mirrored. python face.py -> cache/face.npz + cache/head_look.npz"""
from mh import *
from tools import *

d = dict(np.load(CACHE / "shape.npz"))
v, f, names = d["v"], d["f"], list(d["names"])
J = dict(zip(d["jn"], d["jp"]))
n = normals(v, f)
SCALE = J["eye.L"][2] / 1.966 * 0.1                      # targets are in decimetres of the unscaled human; close enough for small ones
for k, a in {"mouth/mouth-upperlip-volume-decr": .8, "mouth/mouth-lowerlip-volume-decr": .7, "mouth/mouth-upperlip-height-decr": .5, "mouth/mouth-lowerlip-height-decr": .45,
             "mouth/mouth-cupidsbow-decr": .8, "mouth/mouth-philtrum-volume-incr": .5, "nose/nose-hump-decr": .5, "nose/nose-point-up": .5, "nose/nose-scale-vert-decr": .5,
             "nose/nose-flaring-incr": .4, "ears/l-ear-scale-incr": .5, "ears/r-ear-scale-incr": .5, "ears/l-ear-shape-round": .8, "ears/r-ear-shape-round": .8,
             "*eyes/{}-eye-scale-incr": .6, "*eyes/{}-eye-height2-incr": .3, "*eyes/{}-eye-height1-incr": .25, "*eyes/{}-eye-height3-incr": .3, "ears/l-ear-wing-incr": .5, "ears/r-ear-wing-incr": .5}.items():
    for side in ("l", "r") if k[0] == "*" else ("",):
        t = target(k.lstrip("*").format(side))[:BODY]
        v[:BODY] += np.stack([t[:, 0], -t[:, 2], t[:, 1]], 1) * 0.1 * 1.2 * a
V = v * 1000
# lips closed
g_ = np.exp(-((V[:, 2] - 1861.4) / 3.2) ** 2) * (np.abs(V[:, 0]) < 31) * (V[:, 1] < -232) * (V[:, 1] > -256) * (V[:, 2] > 1800)
V[:, 2] += np.where(V[:, 2] > 1861.4, -0.8, 0.8) * g_
v = V / 1000
n = normals(v, f)
front = (n[:, 1] < -0.05) & (V[:, 2] > 1790) & (V[:, 1] < -110)
sidew = (n[:, 0] > 0.2) & (V[:, 2] > 1790)


def fr(x, z):
    i = np.where(front & (np.abs(V[:, 0] - x) < 12) & (np.abs(V[:, 2] - z) < 12))[0]
    q = np.hypot(V[i, 0] - x, V[i, 2] - z) + 0.12 * (V[i, 1] - V[i, 1].min())
    return V[i[np.argmin(q)]]


def sd(y, z):
    i = np.where(sidew & (np.abs(V[:, 1] - y) < 14) & (np.abs(V[:, 2] - z) < 14))[0]
    q = np.hypot(V[i, 1] - y, V[i, 2] - z) + 0.12 * (V[i, 0].max() - V[i, 0])
    return V[i[np.argmin(q)]]


e = J["eye.L"] * 1000
corner = V[np.where(front)[0][np.argmin(np.linalg.norm(V[front] - [30.5, -234, 1861], axis=1))]]
EYE = np.array([-4.2, -5.0, 0.0])
PAIRS = [                                                # (where it is, where it goes)
    # profile, top to throat
    (V[881], (0, -128, 2096)), (V[1013], (0, -182, 2076)), (V[983], (0, -220, 2040)), (V[244], (0, -242, 2008)), (V[234], (0, -257, 1984)), (V[220], (0, -255, 1968)),
    (V[132], (0, -250.5, 1953)), (V[131], (0, -258, 1940)), (V[164], (0, -266, 1930)), (V[294], (0, -274, 1918)), (V[302], (0, -275.5, 1911.5)), (V[312], (0, -273, 1906)),
    (V[343], (0, -278, 1901)), (V[5072], (0, -291.5, 1892)), (V[362], (0, -299, 1878)), (V[455], (0, -299.5, 1874)), (V[474], (0, -291, 1865.1)), (V[523], (0, -290.5, 1865.5)),
    (V[495], (0, -295, 1857)), (V[492], (0, -291, 1848)), (V[491], (0, -285, 1842)), (V[733], (0, -283, 1830)), (V[5171], (0, -268, 1809)), (V[780], (0, -230, 1796)), (V[803], (0, -138, 1796)),
    # brow
    (fr(18, 1974), (17, -262, 1977)), (fr(38, 1977), (38, -259, 1981)), (fr(56, 1974), (60, -240, 1980)), (fr(70, 1965), (74, -206, 1973)),
    (fr(33, 1997), (32, -243, 1997)), (fr(45, 2040), (40, -205, 2036)), (sd(-160, 2010), (79, -157, 2008)), (sd(-150, 2050), (70, -148, 2052)),
    # eye, moved as one piece
    *[(e + q, e + q + EYE) for q in np.array([(0, 0, 0), (15, 5, -3), (-17, -13, -5), (0, -15, 5), (0, -13, -8), (0, 14, 0), (0, 0, 14)], float)],
    # nose wing, cheek, cheekbone
    (fr(19, 1899), (19.5, -257, 1911)), (fr(12, 1893), (12.5, -266, 1906)), (fr(12, 1925), (12, -252, 1934)), (fr(27, 1900), (30, -248, 1907)), (fr(32, 1925), (32, -238, 1928)),
    (fr(50, 1908), (52, -224, 1908)), (fr(48, 1932), (51, -232, 1932)), (fr(66, 1930), (74, -210, 1933)), (sd(-160, 1935), (93, -162, 1937)), (sd(-185, 1900), (74, -190, 1898)), (sd(-160, 1890), (86, -160, 1890)),
    # muzzle
    (corner, (38.5, -266, 1864.5)), (fr(15, 1873), (18, -296, 1875)), (fr(16, 1852), (18, -290, 1856)), (fr(22, 1884), (27, -282, 1892)), (fr(36, 1878), (46, -262, 1881)),
    (fr(45, 1860), (54, -243, 1862)), (fr(30, 1843), (37, -271, 1845)), (fr(26, 1826), (32, -263, 1822)), (fr(50, 1838), (54, -235, 1835)), (sd(-150, 1855), (83, -152, 1851)), (sd(-185, 1835), (64, -194, 1827)),
]
KEEP = [sd(-120, 1945) + [12, 0, 0], sd(-120, 1910), np.array([0, -15, 2000.]), np.array([75, -60, 2000.]), np.array([60, -80, 1880.]), np.array([0, -30, 1880.]), np.array([0, -120, 1770.]), np.array([90, -100, 1790.]),
        np.array([60, -120, 2060.]) , np.array([120, -20, 1850.]), np.array([0, 40, 1850.]), np.array([0, -60, 2095.])]
A, B = [], []
for a, b in PAIRS + [(k, k) for k in KEEP]:
    a, b = np.asarray(a, float), np.asarray(b, float)
    if abs(b[0]) < 1e-6 and abs(a[0]) < 2: a = a * [0, 1, 1]
    A.append(a); B.append(b)
    if abs(b[0]) > 1e-6 or abs(a[0]) > 2: A.append(a * [-1, 1, 1]); B.append(b * [-1, 1, 1])
A, B = np.array(A), np.array(B)
C2 = 14.0 ** 2
phi = lambda r2: np.sqrt(r2 + C2)
K = phi(((A[:, None] - A[None]) ** 2).sum(-1))
m = len(A)
P = np.c_[np.ones(m), A / 100]
sysm = np.block([[K - np.eye(m) * 1.2, P], [P.T, np.zeros((4, 4))]])           # a little give, so that the form stays soft
sol = np.linalg.solve(sysm, np.vstack([B - A, np.zeros((4, 3))]))


def warp(x):
    return (phi(((x[:, None] - A[None]) ** 2).sum(-1)) @ sol[:m]) + np.c_[np.ones(len(x)), x / 100] @ sol[m:]


wh = d["w"][:, [i for i, k in enumerate(names) if k.startswith(("head", "jaw", "eye", "levator", "oculi", "orbicularis", "oris", "risorius", "special", "temporalis", "tongue"))]].sum(1)
L = laplace(f, len(v))
g = np.clip(wh * 1.3, 0, 1)
for _ in range(3): g = L @ g
i = np.where(g > 1e-4)[0]
V[i] += warp(V[i]) * g[i, None]
eye = e + warp(e[None])[0]
# the lids rest on the eyeball: a ball is laid through the lid edges, then the lids are laid on the ball
RIM = np.r_[7773:7793, 11718, 11719]
R = 17.2
for _ in range(60):
    q = V[RIM] - eye; r = np.linalg.norm(q, axis=1)
    eye = eye + (q / r[:, None] * (r - R - 0.3)[:, None]).mean(0)
print("lid gaps", (np.linalg.norm(V[RIM] - eye, axis=1) - R).round(1))
mir = mirror_index(v[:BODY])
W1 = laplace(f, len(V)); W1.data[:] = 1
for side in (1, -1):
    c = eye * [side, 1, 1]
    q = V - c; r = np.linalg.norm(q, axis=1); u = q / r[:, None]
    nn = normals(V, f)
    inner = ((nn * u).sum(1) < -0.1) & (r < R + 10) & (V[:, 1] < c[1] + 5)          # inside of the lids: on the ball
    edge = ((W1 @ inner.astype(float)) > 0) & ~inner & (V[:, 1] < c[1] + 1) & (r < R + 6)   # the lid edge: a lid's thickness above it
    if side == 1: print("inner", inner.sum(), "edge", edge.sum(), "edge height", (r[edge] - R).round(1))
    V[inner] = c + u[inner] * (R - 0.15)
    V[edge] = c + u[edge] * (R + 0.9 + 0.4 * np.maximum(r[edge] - R - 0.9, 0))[:, None]
print("eye", eye.round(2))
d["v"] = V / 1000
d["eye"] = eye / 1000; d["eyer"] = R / 1000
d["head"] = eye / 1000 * [0, 1, 1] + [0, 0, -0.01]
np.savez(CACHE / "face.npz", **d)
