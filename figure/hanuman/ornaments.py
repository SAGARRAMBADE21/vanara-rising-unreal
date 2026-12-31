"""Step 7: eyes, beads, thread, armlets, bracers, earrings, sash, clasp and mace, fitted to the finished body.
Every part is called material_name. python ornaments.py -> cache/ornaments.npz"""
from mh import *
from tools import *
from scipy.spatial import ConvexHull, cKDTree

d = np.load(CACHE / "body.npz"); m2 = np.load(CACHE / "muscles.npz")
v2, f2, w2, names = m2["v"].astype(float), m2["f"], m2["w"], list(m2["names"])
J = dict(zip(d["jn"], d["jp"]))
grp = lambda *a: w2[:, [i for i, n in enumerate(names) if n.startswith(a)]].sum(1)
ARM = grp("upperarm", "lowerarm", "wrist", "finger", "metacarpal"); TAIL = grp("tail")
HEAD = grp("head", "jaw", "eye", "levator", "oculi", "orbicularis", "oris", "risorius", "special", "temporalis")
OUT = {}


def put(name, v, f, **attr):
    f = np.asarray(f)
    if f.shape[1] == 3: f = np.c_[f, f[:, 2]]
    k = 0
    while f"{name}{k}:v" in OUT: k += 1
    OUT[f"{name}{k}:v"], OUT[f"{name}{k}:f"] = np.asarray(v, np.float32), f.astype(np.int32)
    for a, x in attr.items(): OUT[f"{name}{k}:{a}"] = np.asarray(x, np.float32)


def grid(p, wrap_u=False, wrap_v=False):
    """Faces for an array of points (rows, columns)."""
    n, m = p.shape[:2]; i = np.arange(n * m).reshape(n, m)
    if wrap_u: i = np.vstack([i, i[:1]])
    if wrap_v: i = np.hstack([i, i[:, :1]])
    return p.reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)


def frames(c, closed=False):
    """Direction, side and up along a line, without twisting."""
    t = (np.roll(c, -1, 0) - np.roll(c, 1, 0)) if closed else np.gradient(c, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    s = np.zeros_like(c); a = np.cross(t[0], [0.3, 0.2, 1.0]); s[0] = a / np.linalg.norm(a)
    for i in range(1, len(c)):
        q = s[i - 1] - t[i] * (s[i - 1] @ t[i]); s[i] = q / np.linalg.norm(q)
    return t, s, np.cross(t, s)


def tube(c, r, k=10, closed=False):
    t, s, u = frames(c, closed); a = np.linspace(0, 2 * np.pi, k, endpoint=False)
    r = np.broadcast_to(r, len(c))
    p = c[:, None] + r[:, None, None] * (np.cos(a)[None, :, None] * s[:, None] + np.sin(a)[None, :, None] * u[:, None])
    return grid(p, closed, True)


def resample(c, step_, closed=True):
    q = np.vstack([c, c[:1]]) if closed else c
    l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
    n = int(round(l[-1] / step_)); t = np.linspace(0, l[-1], n, endpoint=not closed)
    return np.stack([np.interp(t, l, q[:, i]) for i in range(3)], 1), l[-1]


# ------------------------------------------------------------ eyes
E, R = d["eye"], float(d["eyer"])
rng = np.random.default_rng(7)
IR = np.radians(28.0)                                         # half angle of the iris
for sd_ in (1, -1):
    c = E * [sd_, 1, 1]
    gaze = np.array([-0.030 * sd_, -1.0, -0.035]); gaze /= np.linalg.norm(gaze)
    X = np.cross([0, 0, 1.0], gaze); X /= np.linalg.norm(X); Z = np.cross(gaze, X)
    th = np.r_[np.linspace(0, IR * 1.1, 70), np.linspace(IR * 1.1, np.pi, 60)[1:]]; ph = np.linspace(0, 2 * np.pi, 256, endpoint=False)
    T, Ph = np.meshgrid(th, ph, indexing="ij")
    rr = np.full_like(T, R)
    flat = R * np.cos(IR)                                       # the iris is a shallow bowl behind the cornea
    dep = np.where(T < IR, flat / np.cos(T) - 0.0012 * (1 - (T / IR) ** 2) - 0.0006, R)
    bl = step(T, IR * 0.97, IR * 1.03); rr = dep * (1 - bl) + R * bl
    dirs = np.sin(T)[..., None] * (np.cos(Ph)[..., None] * X + np.sin(Ph)[..., None] * Z) + np.cos(T)[..., None] * gaze
    p = c + dirs * rr[..., None]
    # colour: pupil, golden iris with fibres, dark ring, warm white with fine veins
    t = T / IR
    fib = sum(np.sin(k * Ph + a + 2.0 * np.sin(3 * t + a)) * b for k, a, b in ((37, 1, .5), (61, 2, .4), (97, 0.3, .35), (23, 4, .4)))
    gold = np.array([0.62, 0.30, 0.045]); amber = np.array([0.30, 0.105, 0.012]); lite = np.array([0.90, 0.56, 0.13])
    k = np.clip(0.5 + 0.30 * fib, 0, 1)[..., None]
    iris = gold * (1 - k) + lite * k
    inner = np.exp(-((t - 0.42) / 0.12) ** 2)[..., None]; iris = iris * (1 - 0.65 * inner) + amber * 0.65 * inner
    ring = step(t, 0.78, 1.0)[..., None]; iris = iris * (1 - ring) + np.array([0.035, 0.015, 0.006]) * ring
    pup = step(t, 0.27, 0.31)[..., None]; iris = iris * pup + 0.0015 * (1 - pup)
    vein = np.clip(sum(np.sin(k_ * Ph + a + 5 * T + 2.5 * np.sin(4 * T + a)) for k_, a in ((9, 1), (14, 2.2), (21, 0.4))) / 3 - 0.72, 0, 1) * 3
    white = np.array([0.66, 0.58, 0.47]) * (1 - 0.35 * step(T, IR * 1.05, 1.15)[..., None]) * (1 - np.clip(vein, 0, .5)[..., None] * np.array([0.1, 0.55, 0.6]))
    lim = step(t, 0.95, 1.10)[..., None]
    col = iris * (1 - lim) + white * lim
    a_, b_ = grid(p, False, True); put("eye_ball", a_, b_[:, ::-1], c=col.reshape(-1, 3))
    # cornea: clear shell that bulges in front of the iris
    th = np.linspace(0, IR * 2.1, 50); T, Ph = np.meshgrid(th, np.linspace(0, 2 * np.pi, 96, endpoint=False), indexing="ij")
    rr = R + 0.00012 + 0.0021 * np.clip(1 - (T / (IR * 1.12)) ** 2, 0, 1) ** 1.3
    dirs = np.sin(T)[..., None] * (np.cos(Ph)[..., None] * X + np.sin(Ph)[..., None] * Z) + np.cos(T)[..., None] * gaze
    a_, b_ = grid(c + dirs * rr[..., None], False, True); put("glass_cornea", a_, b_[:, ::-1])


# ------------------------------------------------------------ loops round the body
def loop(point, normal, mask):
    """The taut line in which a plane cuts the body."""
    n = np.asarray(normal, float); n /= np.linalg.norm(n); o = np.asarray(point, float)
    h = (v2 - o) @ n; q = f2[mask[f2].all(1)]
    pts = []
    for i in range(4):
        a, b = q[:, i], q[:, (i + 1) % 4]; s = h[a] * h[b] < 0
        t = h[a[s]] / (h[a[s]] - h[b[s]]); pts.append(v2[a[s]] * (1 - t[:, None]) + v2[b[s]] * t[:, None])
    pts = np.vstack(pts)
    x = np.cross(n, [0, 1.0, 0.01]); x /= np.linalg.norm(x); y = np.cross(n, x)
    uv = np.c_[(pts - o) @ x, (pts - o) @ y]
    hull = ConvexHull(uv).vertices
    return pts[hull], n


TR = (ARM < 0.35) & (HEAD < 0.25) & (TAIL < 0.01)
tree = cKDTree(v2[TR]); n2 = normals(v2, f2)[TR]


def off(c, gap):
    """Lay a line on the skin with a small gap; it may hang free but never sinks in."""
    dd, i = tree.query(c); h = ((c - v2[TR][i]) * n2[i]).sum(1)
    return c + n2[i] * np.maximum(gap - h, 0)[:, None]


def even(c, k=3):
    for _ in range(k): c = (np.roll(c, 1, 0) + 2 * c + np.roll(c, -1, 0)) / 4
    return c


def bead(k, r=1.0, seed=0):
    """One rudraksha seed: five clefts, knotted skin, a hole through it."""
    rg = np.random.default_rng(seed)
    a, b = np.meshgrid(np.linspace(0.12, np.pi - 0.12, k), np.linspace(0, 2 * np.pi, 2 * k, endpoint=False), indexing="ij")
    u = np.stack([np.sin(a) * np.cos(b), np.sin(a) * np.sin(b), np.cos(a) * 0.92], -1)
    seeds = rg.normal(size=(70, 3)); seeds /= np.linalg.norm(seeds, axis=1, keepdims=True)
    q = np.sort(((u[:, :, None] - seeds) ** 2).sum(-1) ** .5, -1)
    knot = np.clip(q[..., 1] - q[..., 0], 0, .22) / .22
    cleft = np.exp(-(np.abs(((b * 5 / (2 * np.pi) + 0.06 * np.sin(5 * a)) % 1) - .5) / .05) ** 2)
    rad = 0.90 + 0.11 * knot - 0.13 * cleft
    p, f = grid(u * rad[..., None] * r, False, True)
    return p, f, (0.25 + 0.75 * knot * (1 - cleft)).ravel()


def string(c, name, size, var, every=0):
    """Beads along a closed line."""
    P_, L_ = resample(c, size * 1.93)
    t, s, u = frames(P_, True)
    V_, F_, C_, n0 = [], [], [], 0; gv, gf, g0 = [], [], 0
    kinds = [bead(15, 1, i) for i in range(5)]
    for i in range(len(P_)):
        bp, bf, bc = kinds[rng.integers(5)]
        a = rng.uniform(0, 6.3); ca, sa = np.cos(a), np.sin(a); r = size * (1 + rng.normal(0, .035))
        q = bp @ np.array([[ca, sa, 0], [-sa, ca, 0], [0, 0, 1]]) * r
        V_.append(P_[i] + q[:, :1] * s[i] + q[:, 1:2] * u[i] + q[:, 2:] * t[i]); F_.append(bf + n0); C_.append(bc * rng.uniform(.75, 1.15)); n0 += len(bp)
    put("bead_" + name, np.vstack(V_), np.vstack(F_), c=np.concatenate(C_))
    a_, b_ = tube(P_, size * 0.16, 6, True); put("thread_core", a_, b_)
    return P_


def hang(length, gap, start, rounds=2600):
    """A heavy closed string laid round the neck: it falls, slides on the skin and comes to rest."""
    N_ = 120; a = np.linspace(0, 2 * np.pi, N_, endpoint=False)
    p = np.array(start[0]) + np.stack([start[1] * np.sin(a), -np.cos(a) * start[2], -(1 + np.cos(a)) * start[3]], 1)
    seg = length / N_; old = p.copy()
    for k in range(rounds):
        vel = (p - old) * 0.94; old = p.copy(); p = p + np.clip(vel, -.004, .004) + np.array([0, 0, -6e-5])
        for _ in range(8):
            for o_ in (0, 1):
                i = np.arange(o_, N_, 2); j = (i + 1) % N_
                q = p[j] - p[i]; l_ = np.linalg.norm(q, axis=1, keepdims=True); c_ = q * (l_ - seg) / np.maximum(l_, 1e-9) * .5
                p[i] += c_; p[j] -= c_
        p[:, 0] = .5 * (p[:, 0] - np.roll(p[::-1], 1, 0)[:, 0]); p[:, 1:] = .5 * (p[:, 1:] + np.roll(p[::-1], 1, 0)[:, 1:])
        dd, i = tree.query(p); h = ((p - v2[TR][i]) * n2[i]).sum(1); hit = h < gap
        p = p + n2[i] * np.maximum(gap - h, 0)[:, None]
        p[hit] = old[hit] + (p[hit] - old[hit]) * .55                 # it grips the skin
    print("string rests", p.min(0).round(3), p.max(0).round(3))
    return off(even(p, 2), gap)


NK = (0, -0.045, 1.905)
short_ = string(hang(0.98, 0.0088, (NK, 0.090, 0.115, 0.02)), "short", 0.0088, 0)
long_ = string(hang(1.24, 0.0078, (NK, 0.100, 0.130, 0.04)), "long", 0.0076, 0)
# sacred thread: three cords from the left shoulder to the right hip
a, b = np.array([0.118, 0.0, 1.875]), np.array([-0.180, 0.0, 1.300])
nn = np.cross(b - a, [0, 1.0, 0.0])
c, _ = loop((a + b) / 2, nn, TR); c, _ = resample(c, 0.004); c = even(off(c, 0.0022), 6)
t, s, u = frames(c, True); nu = nn / np.linalg.norm(nn)
for k in range(3):
    w_ = np.linspace(0, 2 * np.pi, len(c), endpoint=False)
    q = off(c + nu * ((k - 1) * 0.0030 + 0.0012 * np.sin(3 * w_ + 2 * k))[:, None], 0.0019)
    a_, b_ = tube(q, 0.00125, 6, True); put("thread_sacred", a_, b_)


# ------------------------------------------------------------ rings on the limbs
def limb(a, b, side):
    A, B = J[a] * [side, 1, 1], J[b] * [side, 1, 1]
    u = B - A; l = np.linalg.norm(u); u = u / l
    fr = np.array([0, -1.0, 0]); fr -= u * (fr @ u); fr /= np.linalg.norm(fr)
    ou = np.array([side, 0, 0.0]); ou -= u * (ou @ u) + fr * (ou @ fr); ou /= np.linalg.norm(ou)
    m = (ARM > .5) & (v2[:, 0] * side > 0)
    r = v2[m] - A; t = r @ u; q = r - t[:, None] * u
    near = np.linalg.norm(q, axis=1) < 0.12
    return dict(A=A, u=u, l=l, fr=fr, ou=ou, t=t[near] / l, a=np.arctan2(q @ ou, q @ fr)[near], r=np.linalg.norm(q, axis=1)[near])


def shell(L, t0, t1, order=2, rows=12):
    """A stiff smooth form round a limb: radius as a function of angle (few waves) and of place along the limb (a straight or bent line)."""
    m = (L["t"] > t0 - .02) & (L["t"] < t1 + .02); s = (L["t"][m] - t0) / (t1 - t0); a = L["a"][m]
    def basis(s, a):
        o = [np.ones_like(a)]
        for k in range(1, order + 1): o += [np.cos(k * a), np.sin(k * a)]
        o = np.stack(o, -1)
        return np.concatenate([o, o * s[..., None], o * (s ** 2)[..., None]], -1)
    X = basis(s, a); k = np.linalg.lstsq(X, L["r"][m], rcond=None)[0]
    lift = np.percentile(L["r"][m] - X @ k, 97)
    return lambda s, a: basis(np.clip(s, -.1, 1.1), a) @ k + lift


def on_shell(L, rad, t0, t1, s, a, h):
    r = rad(s, a) + h; t = (t0 + (t1 - t0) * s) * L["l"]
    return L["A"] + t[..., None] * L["u"] + r[..., None] * (np.cos(a)[..., None] * L["fr"] + np.sin(a)[..., None] * L["ou"])


def rim(x, e, k=0.12):  # rounded edge
    return np.clip(1 - np.clip((e - x) / k, 0, 1) ** 2.2, 0, 1)


def band(name, L, t0, t1, relief, crest=None, na=360, ns=64, thick=0.0032):
    rad = shell(L, t0, t1)
    a = np.linspace(-np.pi, np.pi, na, endpoint=False); s = np.linspace(0, 1, ns)
    S_, A_ = np.meshgrid(s, a, indexing="ij")
    top = np.zeros(na) if crest is None else crest(a)
    s2 = S_ * (1 + top[None]) - top[None]                    # the crest rises towards the shoulder (s below 0)
    h, cav = relief(S_, A_, s2)
    edge = np.minimum(S_, 1 - S_); rnd = np.sqrt(np.clip(1 - (1 - np.clip(edge / 0.05, 0, 1)) ** 2, 0, 1))
    h = (thick + h) * rnd
    p = on_shell(L, rad, t0, t1, s2, A_, h)
    q = on_shell(L, rad, t0, t1, s2[[0, -1]], A_[[0, -1]], np.full((2, na), -0.0015))
    a_, b_ = grid(np.concatenate([q[:1], p, q[1:]]), False, True)
    put(name, a_, b_ if np.linalg.det(np.c_[L["fr"], L["ou"], L["u"]]) > 0 else b_[:, ::-1], c=np.concatenate([np.zeros(na), cav.ravel(), np.zeros(na)]))
    return rad


bump = lambda x: np.sqrt(np.clip(1 - x ** 2, 0, 1))
for sd_ in (1, -1):
    U, Lo = limb("upperarm01.L", "lowerarm01.L", sd_), limb("lowerarm01.L", "wrist.L", sd_)
    A0 = np.radians(48)                                       # the crest looks forward and outward
    da = lambda a: (a - A0 + np.pi) % (2 * np.pi) - np.pi
    crest = lambda a: 0.95 * np.exp(-np.abs(da(a) / 0.30) ** 1.35) + 0.30 * np.exp(-((np.abs(da(a)) - 0.62) / 0.15) ** 2)
    def armlet(S_, A_, s2):
        h = np.zeros_like(S_)
        for e in (0.11, 0.89):                                # corded edges
            q = bump((S_ - e) / 0.055); h = np.maximum(h, 0.0024 * q * (0.72 + 0.28 * np.cos(A_ * 90 + S_ * 60)))
        n = 40; cell = ((A_ * n / (2 * np.pi)) % 1) - .5     # row of drops
        far = step(np.abs(da(A_)), 0.42, 0.55)
        q = bump(np.hypot(cell / 0.40, (S_ - .5) / 0.20)); h = np.maximum(h, 0.0030 * q * far)
        q = bump(np.hypot(cell / 0.46, (S_ - .5) / 0.27)); h = np.maximum(h, 0.0010 * (q > 0) * far)
        for e in (0.22, 0.78): h = np.maximum(h, 0.0012 * bump((S_ - e) / 0.022))
        # the crest: petals round a stone
        x = da(A_) * 0.075; y = (S_ - 0.55) * 0.085; r = np.hypot(x, y); th = np.arctan2(y, x)
        petal = bump((r - 0.0185) / 0.0085) * (0.35 + 0.65 * np.abs(np.cos(4 * th)) ** 0.6)
        near = 1 - step(np.abs(da(A_)), 0.42, 0.55)
        h = np.maximum(h, near * 0.0034 * petal); h = np.maximum(h, near * 0.0040 * bump((r - 0.0098) / 0.0022))
        return h, np.clip(h / 0.0030, 0, 1)
    rad = band("gold_armlet", U, 0.335, 0.485, armlet, crest)
    # stone
    c0 = on_shell(U, rad, 0.335, 0.485, np.array(0.55 * (1 + crest(A0)) - crest(A0)), np.array(A0), np.array(0.0034))
    o = np.cos(A0) * U["fr"] + np.sin(A0) * U["ou"]; x_ = np.cross(U["u"], o)
    a, b = np.meshgrid(np.linspace(0, np.pi / 2, 14), np.linspace(0, 2 * np.pi, 40, endpoint=False), indexing="ij")
    p = c0 + 0.0085 * (np.sin(a) * np.cos(b))[..., None] * x_ + 0.0085 * (np.sin(a) * np.sin(b))[..., None] * U["u"] + 0.0052 * np.cos(a)[..., None] * o
    a_, b_ = grid(p, False, True); put("gem_stone", a_, b_)

    def bracer(S_, A_, s2):
        h = np.zeros_like(S_)
        for e, w_, k in ((0.045, .028, .0026), (0.955, .028, .0026), (0.13, .013, .0014), (0.87, .013, .0014), (0.335, .014, .0016), (0.665, .014, .0016)):
            h = np.maximum(h, k * bump((S_ - e) / w_))
        for e in (0.088, 0.912):
            cell = ((A_ * 64 / (2 * np.pi)) % 1) - .5; h = np.maximum(h, 0.0022 * bump(np.hypot(cell / .46, (S_ - e) / .021)))
        # woven lozenges in the two outer fields
        g = np.abs(np.sin(A_ * 15 + (S_ - .5) * 42)) , np.abs(np.sin(A_ * 15 - (S_ - .5) * 42))
        out = ((np.abs(S_ - .235) < .085) | (np.abs(S_ - .765) < .085))
        h = np.maximum(h, out * 0.0013 * np.clip(1 - np.minimum(*g) / 0.32, 0, 1) ** .5)
        # lotus petals round the middle
        cell = ((A_ * 18 / (2 * np.pi)) % 1) - .5; y = (S_ - .5) / .145
        lot = np.clip(1 - np.abs(cell) / (0.46 * np.clip(1 - np.abs(y) ** 1.8, 0.001, 1)), 0, 1)
        h = np.maximum(h, (np.abs(y) < 1) * 0.0030 * lot ** .55)
        return h, np.clip(h / 0.0024, 0, 1)
    band("gold_bracer", Lo, 0.560, 0.900, bracer, na=540, ns=170, thick=0.0028)
    def pad(S_, A_, s2): return 0.0004 * np.sin(A_ * 150), np.full_like(S_, .5)
    band("leather_pad", Lo, 0.540, 0.920, pad, na=200, ns=40, thick=0.0018)

# ------------------------------------------------------------ earrings
bv, bn = d["v"].astype(float), d["n"].astype(float)
hw = (bv[:, 2] > 1.86) & (np.abs(bv[:, 0]) > 0.085) & (np.abs(bv[:, 0]) < 0.125) & (bv[:, 1] < -0.09) & (bv[:, 1] > -0.18)
for sd_ in (1, -1):
    i = np.where(hw & (bv[:, 0] * sd_ > 0.088) & (bv[:, 2] < 1.925))[0]
    k = i[np.argmin(bv[i, 2] - 0.35 * np.abs(bv[i, 0]))]; lobe = bv[k] + [0, 0, 0.004]
    print("lobe", sd_, lobe.round(4))
    a = np.linspace(0, 2 * np.pi, 160, endpoint=False); R0 = 0.0165
    ax1 = np.array([0.25 * sd_, -0.97, 0]); ax1 /= np.linalg.norm(ax1)
    c = lobe + np.array([0.0015 * sd_, 0, -R0]) + R0 * (np.sin(a)[:, None] * ax1 + np.cos(a)[:, None] * np.array([0, 0, 1.0]))
    thick = 0.0016 + 0.0030 * np.clip((1 - np.cos(a)) / 2, 0, 1) ** 1.2
    p, q = tube(c, thick, 20, True)
    put("gold_earring", p, q, c=np.full(len(p), .8))
    for j in range(15):                                       # grains round the outside
        an = np.pi + (j - 7) * 0.235
        g = lobe + np.array([0.0015 * sd_, 0, -R0]) + (R0 + 0.0052) * (np.sin(an) * ax1 + np.cos(an) * np.array([0, 0, 1.0]))
        x, y = np.meshgrid(np.linspace(0, np.pi, 9), np.linspace(0, 2 * np.pi, 14, endpoint=False), indexing="ij")
        s_ = np.stack([np.sin(x) * np.cos(y), np.sin(x) * np.sin(y), np.cos(x)], -1) * 0.0021 + g
        p, q = grid(s_, False, True); put("gold_grain", p, q, c=np.ones(len(p)))

# ------------------------------------------------------------ sash and clasp
cl = np.load(CACHE / "cloth.npz")
wst = cl["waist"].astype(float); wst = np.vstack([wst, wst[:1]])
l = np.linspace(0, 1, len(wst)); fine = np.linspace(0, 1, 720, endpoint=False)
c = np.stack([np.interp(fine, l, wst[:, i]) for i in range(3)], 1)
for _ in range(60): c = (np.roll(c, 1, 0) + 2 * c + np.roll(c, -1, 0)) / 4
mid = c.mean(0); o = c - mid; o[:, 2] = 0; o /= np.linalg.norm(o, axis=1, keepdims=True)
c = c - o * 0.002 + [0, 0, -0.012]
th = np.linspace(0, 2 * np.pi, 120, endpoint=False); fi = fine * 2 * np.pi
TH, FI = np.meshgrid(th, fi, indexing="xy")
fold = sum(b * np.sin(k * TH + m_ * FI + a + 0.8 * np.sin(2 * FI + a)) for k, m_, a, b in ((5, 3, 0, .45), (8, -4, 1, .35), (13, 6, 2, .28), (21, 9, .5, .14)))
fold = np.abs(fold) ** 0.8 * np.sign(fold)
hh = 0.028 * (1 + 0.10 * np.sin(3 * FI + 1)); tt = 0.0125 * (1 + 0.15 * np.sin(4 * FI))
ro = 1 + 0.13 * fold
p = c[:, None] + (np.cos(TH) * tt * ro + 0.010)[..., None] * o[:, None] + (np.sin(TH) * hh * ro)[..., None] * np.array([0, 0, 1.0])
a_, b_ = grid(p, True, True); put("sash_waist", a_, b_, c=np.clip(.6 + .4 * fold, 0, 1).ravel())
# knot
hip = cl["hip"].astype(float); oh = np.array([0.62, -0.78, 0]); th_ = np.array([0.78, 0.62, 0]); kc = hip + oh * 0.024 + th_ * 0.018 + [0, 0, -0.012]
a, b = np.meshgrid(np.linspace(0, np.pi, 60), np.linspace(0, 2 * np.pi, 120, endpoint=False), indexing="ij")
u_ = np.stack([np.sin(a) * np.cos(b), np.sin(a) * np.sin(b), np.cos(a)], -1)
fd = np.sin(9 * a + 3 * np.sin(b) + 2 * np.sin(2 * b)) * .55 + np.sin(17 * a + 5 * np.cos(b)) * .3
r_ = 1 + 0.10 * fd * np.sin(a)
p = kc + (u_[..., 0] * 0.030 * r_)[..., None] * th_ + (u_[..., 1] * 0.024 * r_)[..., None] * oh + (u_[..., 2] * 0.034 * r_)[..., None] * np.array([0, 0, 1.0])
a_, b_ = grid(p, False, True); put("sash_knot", a_, b_, c=np.clip(.6 + .5 * fd, 0, 1).ravel())
# clasp in front
fc = c[0] + o[0] * 0.0245; x_ = np.array([1.0, 0, 0]); z_ = np.array([0, 0, 1.0])
r, b = np.meshgrid(np.linspace(0, 1, 90), np.linspace(0, 2 * np.pi, 256, endpoint=False), indexing="ij")
RR = 0.034
h = 0.004 + 0.006 * np.clip(1 - r ** 2, 0, 1)
h += 0.0035 * bump((r - .93) / .06) * (0.7 + .3 * np.cos(b * 40)); h += 0.0030 * bump((r - .40) / .05)
pt = np.abs(np.cos(b * 6)); h += (np.abs(r - .665) < .20) * 0.0034 * np.clip(1 - np.abs(r - .665) / (.20 * np.clip(pt, .05, 1) ** .5), 0, 1) ** .5
h *= np.sqrt(np.clip(1 - np.clip((r - .95) / .05, 0, 1) ** 2, 0, 1)) 
bend = -0.9 * (r * RR * np.cos(b)) ** 2 / 0.16
p = fc + (r * RR * np.cos(b))[..., None] * x_ + (r * RR * np.sin(b))[..., None] * z_ + (h + bend)[..., None] * np.array([0, -1.0, 0])
a_, b_ = grid(p, False, True); put("gold_clasp", a_, b_[:, ::-1], c=np.clip((h - .003) / .009, 0, 1).ravel())
a, b = np.meshgrid(np.linspace(0, np.pi / 2, 14), np.linspace(0, 2 * np.pi, 40, endpoint=False), indexing="ij")
p = fc + np.array([0, -0.009, 0]) + 0.0115 * (np.sin(a) * np.cos(b))[..., None] * x_ + 0.0115 * (np.sin(a) * np.sin(b))[..., None] * z_ + 0.006 * np.cos(a)[..., None] * np.array([0, -1.0, 0])
a_, b_ = grid(p, False, True); put("gem_clasp", a_, b_[:, ::-1])

# ------------------------------------------------------------ the mace, standing on its head
G0 = np.array([0.665, -0.10, 0.0])
z = np.linspace(0, 1, 420); b = np.linspace(0, 2 * np.pi, 384, endpoint=False)
prof = np.array([(0, .050), (.004, .058), (.012, .060), (.018, .052), (.024, .062), (.060, .100), (.110, .124), (.150, .128), (.190, .122), (.235, .098), (.265, .066), (.278, .052), (.284, .062), (.294, .066), (.304, .060), (.310, .040),
                 (.322, .036), (.334, .044), (.350, .046), (.362, .036), (.375, .026), (.420, .0225), (.470, .0215), (.476, .0275), (.492, .0275), (.498, .0215), (.92, .0200), (.926, .0265), (.944, .0265), (.950, .0200), (1.060, .0205), (1.070, .030), (1.084, .034), (1.098, .030), (1.106, .022), (1.120, .024), (1.136, .018), (1.146, .004)])
prof = prof * [1.05, 1.18]; prof[20:, 1] *= 1.06
prof = curve(prof, 1500)
ll = np.r_[0, np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))]
zz = np.interp(np.linspace(0, ll[-1], 900), ll, prof[:, 0]); rr = np.interp(np.linspace(0, ll[-1], 900), ll, prof[:, 1])
for _ in range(3): rr = (np.r_[rr[:1], rr[:-1]] + 2 * rr + np.r_[rr[1:], rr[-1:]]) / 4
Zm, Bm = np.meshgrid(zz, b, indexing="ij"); Rm = rr[:, None] * np.ones_like(Bm)
onhead = step(Zm, .027, .052) * (1 - step(Zm, .257, .281))
lob = np.abs(np.cos(Bm * 6)) ** .55
Rm = Rm * (1 - onhead * 0.12 * (1 - lob))
Rm += onhead * 0.0035 * bump((np.abs(((Bm * 12 / (2 * np.pi)) % 1) - .5) - .30) / .045)
Rm += 0.0040 * bump((Zm - .157) / .011) * onhead * (0.6 + .4 * np.cos(Bm * 60))
shaft = ((Zm > .530) & (Zm < .630)) | ((Zm > .882) & (Zm < .962))
Rm += shaft * 0.0016 * np.clip(np.cos(Bm * 3 + Zm * 160), 0, 1) ** .7
cav = np.clip(.35 + .65 * onhead * lob + shaft * .4 * np.clip(np.cos(Bm * 3 + Zm * 160), 0, 1), 0, 1)
p = G0 + np.stack([Rm * np.cos(Bm), Rm * np.sin(Bm), Zm], -1)
a_, b_ = grid(p, False, True); put("gold_mace", a_, b_[:, ::-1], c=cav.ravel())
zz = np.linspace(.632, .880, 260); Zm, Bm = np.meshgrid(zz, np.linspace(0, 2 * np.pi, 64, endpoint=False), indexing="ij")
Rm = 0.0272 + 0.0014 * np.abs(np.sin((Zm * 2 * np.pi / .022 + Bm) / 2)) ** .5
p = G0 + np.stack([Rm * np.cos(Bm), Rm * np.sin(Bm), Zm], -1); a_, b_ = grid(p, False, True); put("leather_grip", a_, b_[:, ::-1], c=np.full(p[..., 0].size, .5))

np.savez(CACHE / "ornaments.npz", **OUT)
tris = {}
for k in OUT:
    if k.endswith(":f"): tris[k[:-3]] = tris.get(k[:-3], 0) + 2 * len(OUT[k])
print(tris, sum(tris.values()))
look = {}
for k, x in OUT.items():
    if k.endswith((":v", ":f")): look[k] = x
look["body:v"], look["body:f"] = m2["v"], m2["f"]; look["cloth:v"], look["cloth:f"] = cl["v"], cl["f"]
np.savez(CACHE / "orn_look.npz", **look, head=d["head"])
