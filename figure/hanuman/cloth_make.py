"""Step 6a: the cut of the dhoti, laid loosely round the figure before gravity takes it: two wide legs, a pleated fall in front, two sash ends.
python cloth_make.py -> cache/cloth_start.npz (cloth pieces and the body they fall on)"""
from mh import *
from tools import *

d = np.load(CACHE / "muscles.npz")
v, f, w, names = d["v"].astype(float), d["f"], d["w"], list(d["names"])
J = dict(zip(d["jn"], d["jp"]))
grp = lambda *a: w[:, [i for i, n in enumerate(names) if n.startswith(a)]].sum(1)
arm, tail = grp("upperarm", "lowerarm", "wrist", "finger", "metacarpal"), grp("tail")
body = (arm < 0.05) & (tail < 0.02)
A = 144                                                    # points round the hips
phi = np.linspace(0, 2 * np.pi, A, endpoint=False)         # 0 = front, a quarter = the figure's left
wz = 1.262 + 0.012 * np.sin(phi) ** 2 - 0.108 * step(np.cos(phi), -0.35, -0.93)
P = v[body]


def around(z, c, pick, near=0.010):
    """Outline of the body at height z round centre c, as a radius for every phi."""
    zz = np.broadcast_to(z, phi.shape)
    r = np.zeros(A); a = np.arctan2(P[:, 0] - c[0], -(P[:, 1] - c[1])) % (2 * np.pi)
    rad = np.hypot(P[:, 0] - c[0], P[:, 1] - c[1])
    for i in range(A):
        da = np.abs((a - phi[i] + np.pi) % (2 * np.pi) - np.pi)
        m = pick & (da < 0.06) & (np.abs(P[:, 2] - zz[i]) < near)
        r[i] = rad[m].max() if m.any() else np.nan
    bad = np.isnan(r)
    if bad.any(): r[bad] = np.interp(phi[bad], phi[~bad], r[~bad], period=2 * np.pi)
    return r


ring = lambda r, c, z: np.stack([c[0] + r * np.sin(phi), c[1] - r * np.cos(phi), np.broadcast_to(z, phi.shape)], 1)
all_ = np.ones(len(P), bool)
rng = np.random.default_rng(5)
k1, k2 = 26, 41
wave = lambda t: 0.6 * np.sin(k1 * phi + 0.7 * np.sin(3 * phi)) + 0.4 * np.sin(k2 * phi + 1.3 + 0.9 * np.sin(2 * phi))
c0 = np.array([0, -0.035])
Z_CROTCH = 1.000
rows, last = [], None
n1 = 32
for i, t in enumerate(np.linspace(0, 1, n1)):
    z = wz * (1 - t) + Z_CROTCH * t
    r = around(z, c0, all_, 0.012)
    for _ in range(3): r = (np.roll(r, 1) + 2 * r + np.roll(r, -1)) / 4
    hull = np.maximum(r, 0.6 * r + 0.4 * np.maximum.reduce([np.roll(r, j) for j in range(-7, 8)]))
    ease = 0.007 + 0.030 * step(t, 0, 0.55)
    rows.append(ring(hull + ease + (0.005 + 0.009 * step(t, 0, .5)) * wave(t), c0, z))
rows = np.array(rows)
V = [rows.reshape(-1, 3)]; Fc = []
idx = lambda i, j: i * A + j % A
for i in range(n1 - 1):
    for j in range(A): Fc.append([idx(i, j), idx(i + 1, j), idx(i + 1, j + 1), idx(i, j + 1)])
base_n = n1 * A
# seam under the crotch: from the middle of the front to the middle of the back
K = 20
fr_, bk = rows[-1][0], rows[-1][A // 2]
t = np.linspace(0, 1, K + 2)[1:-1]
seam = fr_[None] * (1 - t[:, None]) + bk[None] * t[:, None]
seam[:, 2] -= 0.030 * np.sin(np.pi * t) ** 0.7
V.append(seam); sid = base_n + np.arange(K); base_n += K
KNEE, HIP = J["lowerleg01.L"], J["upperleg01.L"]
HEM = 0.430
for side in (1, -1):
    # ring of this leg: outside from front to back along the hip ring, then back to the front along the seam
    js = np.arange(0, A // 2 + 1) if side == 1 else np.arange(A, A // 2 - 1, -1)
    loop = np.r_[(n1 - 1) * A + js % A, sid[::-1]]
    if side == -1: pass
    M = len(loop); start = np.vstack(V)[loop]
    n2 = 66; prev = loop
    for i in range(1, n2 + 1):
        t = i / n2
        z = start[:, 2] * (1 - t) + HEM * t - (0.018 * np.sin(np.arange(M) / M * 2 * np.pi * 1.0 + 0.6) * t)
        zc = z.mean(); q = (zc - KNEE[2]) / (HIP[2] - KNEE[2])
        c = KNEE + (HIP - KNEE) * q; c = c * [side, 1, 1]
        cs = start[:, :2].mean(0)
        k = step(t, 0, 0.45)
        cc = cs * (1 - k) + c[:2] * k
        rel = start[:, :2] - cs; an = np.arctan2(rel[:, 0] * side, -rel[:, 1])
        r0 = np.linalg.norm(rel, axis=1)
        leg = 0.128 + (0.084 - 0.128) * step(t, .10, .80)
        inn = np.clip(-np.sin(an), 0, 1) ** 0.8
        r1 = leg + 0.047 - 0.028 * inn + (0.016 * np.sin(17 * an + 0.8 * np.sin(2 * an)) + 0.008 * np.sin(29 * an + 1)) * (1 - 0.75 * inn)
        r = r0 * (1 - k) + r1 * k
        p = np.stack([cc[0] + side * r * np.sin(an), cc[1] - r * np.cos(an), z], 1)
        V.append(p); ids = base_n + np.arange(M); base_n += M
        for a in range(M):
            b = (a + 1) % M
            q4 = [prev[a], ids[a], ids[b], prev[b]]
            Fc.append(q4 if side == 1 else q4[::-1])
        prev = ids
dh = np.vstack(V)
pin = np.zeros(len(dh)); pin[:3 * A] = 1; pin[3 * A:4 * A] = .6


Vs, Fs, Ps = dh, np.array(Fc), pin
# the body to fall on: once refined, without arms
S1, f1 = subdivide(d["f0"], int(d["f0"].max()) + 1)
sel = body[: S1.shape[0]] | ((d["along"][: S1.shape[0]] > 0) & (d["along"][: S1.shape[0]] < 0.25))
cv = v[: S1.shape[0]]
keep = (cv[f1][:, :, 2] > 0.25).all(1) & (cv[f1][:, :, 2] < 1.45).all(1) & sel[f1].all(1)
u, inv = np.unique(f1[keep], return_inverse=True)
np.savez(CACHE / "cloth_start.npz", v=Vs, f=Fs, pin=Ps, cv=cv[u], cf=inv.reshape(-1, 4), waist=rows[0], hip=rows[0][A // 4 - 12], self=1)
print("cloth", len(Vs), "body", len(u))
