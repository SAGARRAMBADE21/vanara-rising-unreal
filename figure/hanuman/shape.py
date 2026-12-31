"""Step 2: from a strong man to a Vanara, still on the coarse mesh: mass of shoulders and neck, low head, tail grown out of the lower back.
python shape.py -> cache/shape.npz"""
from mh import *
from tools import *

d = np.load(CACHE / "base_body.npz")
v, f, ft, vt, w, names = d["v"], d["f"], d["ft"], d["vt"], d["w"], list(d["names"])
J = dict(zip(d["jn"], d["jp"])); JE = dict(zip(d["jn"], d["je"]))
L = laplace(f, len(v))
group = lambda *starts: w[:, [i for i, n in enumerate(names) if n.startswith(starts)]].sum(1)


def soft(x, k):
    for _ in range(k): x = L @ x
    return x


FACE = ("head", "jaw", "eye", "levator", "oculi", "orbicularis", "oris", "risorius", "special", "temporalis", "tongue")
ARM = ("upperarm", "lowerarm", "wrist", "finger", "metacarpal")
whead = group(*FACE)
warm = group(*ARM)
wleg = group("upperleg", "lowerleg", "foot", "toe")


def carry(p, move=False):
    """All large moves in one place, so that joints can follow the skin."""
    return p


# --- trunk: deeper chest, broader yoke, narrower waist and hips
z, x, y = v[:, 2], v[:, 0], v[:, 1]
trunk = 1 - soft(np.clip(warm, 0, 1), 3)
trunk = trunk * (1 - soft(whead, 2))
chest = step(z, 1.33, 1.52) * (1 - step(z, 1.70, 1.80)) * trunk
waist = np.exp(-((z - 1.30) / 0.085) ** 2) * trunk
hips = np.exp(-((z - 1.10) / 0.10) ** 2) * trunk
yc = 0.5 * (-0.17 + 0.09)
v[:, 0] += x * (0.05 * chest - 0.07 * waist - 0.05 * hips)
v[:, 1] += (y + 0.035) * (0.10 * chest - 0.06 * waist)
arm = soft(np.clip(warm + group("shoulder01") * 0.7 + group("clavicle") * 0.35, 0, 1), 3)
v[:, 0] += np.sign(x) * arm * 0.018
v[:, 1] += arm * -0.004

# --- head low and forward
low = np.array([0, -0.050, -0.066])
k = whead + group("neck03") * 0.85 + group("neck02") * 0.6 + group("neck01") * 0.3
k = soft(np.clip(k, 0, 1), 3) * (1 - whead) + whead * 1.0
v += k[:, None] * low
# a chin that is not lifted: the head nods a little
c = J["head"] + low
a = np.radians(3.5)
R = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
kk = soft(whead, 2)[:, None]
v = v * (1 - kk) + ((v - c) @ R.T + c) * kk
for n in J:
    if n.startswith(FACE): J[n] = (R @ (J[n] + low - c)) + c
    if n.startswith(ARM):
        s = 1 if n.endswith(".L") else -1
        J[n] = J[n] + [0.018 * s, -0.004, 0]; JE[n] = JE[n] + [0.018 * s, -0.004, 0]

s = Skin(v, f)
# --- the great trapezius: from the back of the skull to the shoulder, as one mass
zc = lambda q: J[q][2]
sh = J["upperarm01.L"]
s.belly_height = None
h = s.belly([(0.030, 0.030, 1.83), (0.070, 0.035, 1.765), (0.125, 0.028, 1.720), (0.200, 0.012, 1.69)], [0.050, 0.070, 0.070, 0.045], [0.014, 0.046, 0.036, 0.006], ends=0.25, depth=0.12)
s.raise_(h, 5); s.refresh()
h = s.belly([(0.050, -0.012, 1.81), (0.080, 0.002, 1.765), (0.12, 0.008, 1.73)], [0.04, 0.05, 0.05], [0.014, 0.030, 0.010], ends=0.3, depth=0.09)
s.raise_(h, 5); s.refresh()
# thicker neck at the back
s.swell((0, 0.05, 1.75), (0.10, 0.09, 0.09), 0.022, both=False); s.refresh()
# round deltoids, thick forearms and upper arms
v = s.v
e, wr = J["lowerarm01.L"], J["wrist.L"]
for q in (1, -1):
    m = np.array([q, 1, 1])
    for a, b, t0, wid, amt in ((sh, e, 0.18, 0.30, 0.10), (sh, e, 0.55, 0.30, 0.10), (e, wr, 0.24, 0.30, 0.17), (e, wr, 0.55, 0.35, 0.08), (e, wr, 0.95, 0.25, 0.10)):
        A, B = a * m, b * m; ab = B - A
        t = ((v - A) @ ab) / (ab @ ab)
        g = np.exp(-((t - t0) / wid) ** 2) * soft(np.clip(warm, 0, 1), 2) * (np.sign(v[:, 0]) == q)
        r = v - A - t[:, None] * ab
        v = v + r * (g * amt)[:, None]
# the collar: no folds where the low head presses on the throat
s.v = v; s.refresh()
q = s.v / np.array([0.17, 0.14, 0.055]) - np.array([0, -0.085, 1.755]) / np.array([0.17, 0.14, 0.055])
g = bell(np.linalg.norm(q, axis=1), 1.0) * (1 - np.clip(soft(whead, 1) * 1.5, 0, 1))
s.smooth(g, 14, keep=False)
v = s.v
# broad hands
for q in (1, -1):
    c = (J["wrist.L"]) * [q, 1, 1]
    g = soft(group("wrist", "metacarpal", "finger"), 2) * (np.sign(v[:, 0]) == q)
    v = v + (v - c) * (0.07 * g)[:, None]
s.v = v; s.refresh()
v = s.v

# --- the tail grows out of the sacrum: a ring of sixteen points is opened and drawn out along a curve
hub = 4205
N = 16
patch = {hub}
for _ in range(2):
    around = np.where(np.isin(f, list(patch)).any(1))[0]; patch = set(f[around].ravel())
nxt = {}
for q in f[around]:
    for i in range(4): nxt[(q[i], q[(i + 1) % 4])] = 1
edge_next = {a: b for a, b in nxt if (b, a) not in nxt}
ring = [next(iter(edge_next))]
while edge_next[ring[-1]] != ring[0]: ring.append(edge_next[ring[-1]])
ring = np.array(ring)                       # order as seen from outside
assert len(ring) == N
root = v[ring].mean(0) + [0, 0.004, 0.004]
ang = np.arctan2((v[ring] - root)[:, 2] / 0.079, (v[ring] - root)[:, 0] / 0.033)
goal = np.stack([root[0] + 0.050 * np.cos(ang), v[ring][:, 1], root[2] + 0.060 * np.sin(ang)], 1)
goal[:, 1] = 0.5 * goal[:, 1] + 0.5 * goal[:, 1].max() + 0.006      # the ring lies on flesh, not in the furrow
v0 = v.copy(); v[ring] = goal
free = bell(np.linalg.norm((v0 - root) / [0.13, 0.12, 0.15], axis=1), 1.0); free[ring] = 0; free = np.minimum(free * 3, 1)
for _ in range(40): v += (L @ v - v) * 0.6 * free[:, None]
PATH = np.array([(0, 0.0, 0), (0, 0.055, -0.020), (0.0, 0.13, -0.075), (-0.012, 0.225, -0.215), (-0.05, 0.300, -0.400), (-0.13, 0.375, -0.560), (-0.250, 0.455, -0.600),
                 (-0.365, 0.505, -0.510), (-0.435, 0.520, -0.350), (-0.460, 0.515, -0.180), (-0.485, 0.500, -0.020), (-0.545, 0.490, 0.085), (-0.625, 0.480, 0.095), (-0.672, 0.475, 0.035)])
c = curve(PATH, 260)
seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]
length = seg[-1]
at = np.r_[0.022, 0.045, 0.072, 0.105, np.linspace(0.145, length - 0.03, 40), length - 0.012]
C = np.stack([np.interp(at, seg, c[:, i]) for i in range(3)], 1) + root
T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)
rad = np.interp(at / length, [0, 0.03, 0.08, 0.2, 0.5, 0.8, 0.95, 1], [0.050, 0.043, 0.0375, 0.0345, 0.031, 0.025, 0.017, 0.008])
X, Z = np.array([1.0, 0, 0]), None
new, newf, last = [], [], ring
n0 = len(v)
X0 = X
for i in range(len(C)):
    t = T[i]
    X0 = X0 - t * (X0 @ t); X0 /= np.linalg.norm(X0)
    Z0 = np.cross(X0, t)
    circle = C[i] + rad[i] * 1.06 * (np.cos(ang)[:, None] * X0 + np.sin(ang)[:, None] * Z0)
    blend = [0.55, 0.22, 0.06, 0.0][i] if i < 4 else 0
    if blend:                               # near the body the ring keeps the form of the back
        own = v[ring] + T[0] * at[i] * 0.9
        own = root + (own - root) * [0.95, 0.92, 0.88][min(i, 2)]
        circle = circle * (1 - blend) + own * blend
    ids = n0 + np.arange(N) + N * i
    new.append(circle)
    for a in range(N):
        b = (a + 1) % N
        newf.append([last[a], last[b], ids[b], ids[a]])
    last = ids
tip = n0 + N * len(C)
new = np.vstack(new + [C[-1:] + T[-1:] * 0.008])
for a in range(0, N, 2):
    newf.append([last[a], last[(a + 1) % N], last[(a + 2) % N], tip])
v2 = np.vstack([v, new])
keep = np.ones(len(f), bool); keep[around] = False
f2 = np.vstack([f[keep], np.array(newf)])
# orientation check of the tail faces against the body
uvspot = len(vt)
vt2 = np.vstack([vt, vt[ft[around[0], 0]][None]])
ft2 = np.vstack([ft[keep], np.full((len(newf), 4), uvspot)])
wt = np.zeros((len(v2), len(names) + 1), np.float32); wt[:len(v), :-1] = w
wt[len(v):, -1] = 1
along = np.zeros(len(v2)); along[len(v):-1] = np.repeat(at / length, N); along[-1] = 1
J["tail"] = root
# even out the join: the back rises into the tail
s2 = Skin(v2, f2)
g = bell(np.linalg.norm((v2 - root - [0, 0.02, 0]) / [0.10, 0.10, 0.11], axis=1), 1.0)
s2.smooth(g, 4, keep=False)
v = s2.v
top = v[:, 2].max(); S = 2.10 / top
v = v * S
J = {k: q * S for k, q in J.items()}
np.savez(CACHE / "shape.npz", v=v, f=f2, ft=ft2, vt=vt2, w=wt, names=np.array(names + ["tail"]), along=along,
         tail=C * S, tailr=rad * S, jn=np.array(list(J)), jp=np.array(list(J.values())), head=J["eye.L"] * [0, 1, 1])
print("scale", S, "tail length", length * S, "eye", J["eye.L"].round(3), "root", (root * S).round(3), v.min(0).round(3), v.max(0).round(3))
S1, f1 = subdivide(f2, len(v)); v1 = S1 @ v
np.savez(CACHE / "shape_look.npz", v=v1, f=f1, head=J["eye.L"] * [0, 1, 1])
