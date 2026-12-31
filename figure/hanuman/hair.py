"""Step 8: every hair of the figure as a curve: short combed body fur, cheeks, brows, lashes, beard line, tail, and long wavy strands to the waist.
python hair.py [share of hairs, default 1] -> cache/hair_*.npz (points, radius, colour)"""
import sys
from mh import *
from tools import *
from scipy.spatial import cKDTree

SHARE = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0
rng = np.random.default_rng(11)
d = np.load(CACHE / "body.npz")
v, f, n, names = d["v"].astype(np.float64), d["f"], d["n"].astype(np.float64), list(d["names"])
w = d["w"]; along = d["along"]
grp = lambda *a: w[:, [i for i, q in enumerate(names) if q.startswith(a)]].sum(1)
J = dict(zip(d["jn"], d["jp"]))
E, R = d["eye"], float(d["eyer"])
HEAD = grp("head", "jaw", "eye", "levator", "oculi", "orbicularis", "oris", "risorius", "special", "temporalis")
ARM = grp("upperarm", "lowerarm", "wrist", "metacarpal", "finger"); LOW = grp("lowerarm"); UP = grp("upperarm", "shoulder01"); HAND = grp("wrist", "metacarpal", "finger"); FING = grp("finger")
LEG = grp("lowerleg"); FOOT = grp("foot", "toe"); TAIL = grp("tail")
x, y, z = (v * 1000).T; ax = np.abs(x)
ell = lambda c, r: np.sqrt(((ax - c[0]) / r[0]) ** 2 + ((y - c[1]) / r[1]) ** 2 + ((z - c[2]) / r[2]) ** 2)
head = HEAD > .5
L = laplace(f, len(v))
unit = lambda a: a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9)

# ---------------------------------------------------------------- where hair grows on the head
inside = (np.linalg.norm(v - E, axis=1) < R + .0035) | (np.linalg.norm(v - E * [-1, 1, 1], axis=1) < R + .0035)
q = v[:, None] if False else None
ear = head & (ax > 89) & (y > -142) & (y < -62) & (z > 1885) & (z < 1985)
bare = np.minimum.reduce([ell((0, -268, 1874), (55, 66, 37)), ell((0, -258, 1928), (33, 50, 36)), ell((E[0] * 1000, -238, 1953), (27, 40, 17)), ell((30, -245, 1925), (24, 40, 22))])
bare_w = step(bare, 0.92, 1.35)                                     # 0 = naked skin
mouth_in = head & (y > -245) & (y < -120) & (ax < 42) & (z > 1815) & (z < 1925) & (bare < .8)
line = (y + 216) * .55 + (z - 2040) * .83 + (ax / 78) ** 2 * 18      # above 0: scalp
scalp = head & (line > 0) & ~ear & (z > 1850)
scalp_w = step(line, 0, 9) * scalp
jaw = head * (1 - step(z, 1838 + 0.20 * np.maximum(ax - 30, 0), 1856 + 0.42 * np.maximum(ax - 30, 0))) * step(z, 1788, 1800) * step(-y, 105, 125)
side = head * step(ax, 74, 84) * step(-y, 118, 126) * (1 - step(-y, 150, 163)) * step(z, 1850, 1862) * (1 - step(z, 1985, 2000))
beard = np.clip(np.maximum(jaw * step(np.minimum(bare, 9), .98, 1.12), side), 0, 1) * ~ear
brow_z = 1980 - 0.0032 * (ax - 34) ** 2 * (ax > 34) - 0.004 * (34 - ax) ** 2 * (ax <= 34)
brow = head * np.exp(-((z - brow_z) / 6.0) ** 2) * step(ax, 9, 16) * (1 - step(ax, 62, 74)) * (y < -190)

# ---------------------------------------------------------------- length and combing of the short fur
ln = np.full(len(v), .0052)
arm_out = np.clip(n[:, 0] * np.sign(x) * .9 + n[:, 1] * .3 + .35, 0, 1)
ln += LOW * (0.004 + .011 * arm_out) + UP * .0045 * arm_out
top = np.exp(-((z - 1845) / 90.) ** 2) * (~head) * (1 - ARM) * step(n[:, 2], -.1, .5) * step(y, -60, 0)
ln += .009 * top + LEG * .003
ln += .0030 * np.exp(-(ax / 45.) ** 2 - ((z - 1690) / 90.) ** 2) * (n[:, 1] < -.3)
ln = np.where(head, .0060, ln)
cheek = head * step(ax, 50, 78) * step(-y, 128, 150) * (1 - step(z, 1955, 1985)) * bare_w
ln = ln + cheek * .013 + head * brow * .005
ln = np.where(FING > .5, .0022, np.where(HAND > .5, .0040, ln)); ln = np.where(FOOT > .5, .0032, ln)
palm = np.zeros(len(v))
for s in (1, -1):                                                   # palms and soles stay bare
    m = (HAND > .3) & (x * s > 0)
    k = "L" if s == 1 else "R"
    a, b, c = J["finger2-1." + k], J["finger5-1." + k], J["wrist." + k]
    pn = np.cross(a - c, b - c) * s; pn /= np.linalg.norm(pn)
    tip = J["finger3-3." + k] - J["finger3-1." + k]
    if pn @ tip > 0: pn = -pn                                         # away from where the fingers curl
    palm[m] = step(-(n[m] @ pn), -.25, .15)
sole = (FOOT > .3) * step(-n[:, 2], 0, .4) + (z < 12)
C = np.zeros_like(v)
down = np.array([0, 0, -1.0])
C[:] = down + np.stack([np.sign(x) * .25 * step(y, -40, 40) - np.sign(x) * .12 * step(-y, 40, 120), 0 * x, 0 * x], 1)
for s in (1, -1):
    m = (x * s > 0); k = "L" if s == 1 else "R"
    u1 = unit(J["lowerarm01." + k] - J["upperarm01." + k]); u2 = unit(J["wrist." + k] - J["lowerarm01." + k])
    C[m] += (UP[m, None] * 1.5) * (u1 - down) + ((LOW + HAND)[m, None] * 1.5) * (u2 + np.array([s * .15, .30, 0]) - down)
tc = d["tail"]; tt = np.gradient(tc, axis=0); tt = unit(tt)
m = TAIL > .05
_, i = cKDTree(tc).query(v[m]); C[m] = C[m] * (1 - TAIL[m, None]) + tt[i] * TAIL[m, None] * 2
hc = np.stack([np.sign(x) * (.25 + .5 * step(ax, 30, 80)), .55 + 0 * x, .75 - 1.5 * step(2010 - z, 0, 120)], 1)       # forehead up, cheeks back and down
C = np.where(head[:, None], hc, C)
C = np.where((brow > .3)[:, None], np.stack([np.sign(x) * 1.0, .1 + 0 * x, .28 - .012 * np.maximum(ax - 30, 0)], 1), C)
C = np.where((beard > .3)[:, None], np.stack([np.sign(x) * .10, .10 + .25 * step(ax, 30, 70), -1.0 + 0 * x], 1), C)
for _ in range(12): C = L @ C
C = unit(C - n * (C * n).sum(1, keepdims=True))
nz = rng.normal(0, 1, (len(v), 2))                                    # the fur wanders a little
for _ in range(45): nz = L @ nz
nz /= nz.std(0)

fa = np.cross(v[f[:, 2]] - v[f[:, 0]], v[f[:, 3]] - v[f[:, 1]]); area = np.linalg.norm(fa, axis=1) / 2 * 1e4   # cm2


def roots(dens):
    """Random places on the skin, dens hairs per square centimetre."""
    a = area * dens[f].mean(1) * SHARE
    k = rng.poisson(a); q = np.repeat(np.arange(len(f)), k)
    s, t = rng.random(len(q)), rng.random(len(q))
    wt = np.stack([(1 - s) * (1 - t), s * (1 - t), s * t, (1 - s) * t], 1)
    I = f[q]
    g = lambda A: (A[I] * (wt[..., None] if A.ndim == 2 else wt)).sum(1)
    return g(v), unit(g(n)), unit(g(C)), g


def comb(p, nn, t, ln_, pts, lift, wander, curl, clump, crad, seed, jitter=.16):
    """Hairs that rise from the skin and bend along the combing. clump: how much tips draw together."""
    m = len(p); b = np.cross(nn, t)
    an = wander + rng.normal(0, jitter, m)
    t = t * np.cos(an)[:, None] + b * np.sin(an)[:, None]
    l = ln_ * np.clip(rng.normal(1, .18, m), .5, 1.5)
    s = np.linspace(0, 1, pts)[None, :, None]
    li = (lift * np.clip(rng.normal(1, .25, m), .4, 1.8))[:, None, None] if np.ndim(lift) == 0 else (lift * np.clip(rng.normal(1, .25, m), .4, 1.8))[:, None, None]
    P = p[:, None] + l[:, None, None] * (t[:, None] * (s * (1 - .12 * li) ) + nn[:, None] * li * (s - .55 * s ** 2) + b[:, None] * (curl * rng.normal(0, 1, m)[:, None, None] * s ** 2))
    if clump > 0:
        k = max(int(m / crad), 1); c = rng.choice(m, k, replace=False)
        _, j = cKDTree(p[c]).query(p); c = c[j]
        off = P[c] - P[c][:, :1]
        goal = p[c][:, None] + off
        P = P + (goal - P) * (clump * s ** 1.6) * np.clip(rng.normal(1, .3, m), 0, 1.5)[:, None, None]
    return P


def save(name, P, r0, r1, col):
    s = np.linspace(0, 1, P.shape[1])
    rad = (np.asarray(r0).reshape(-1, 1) * (1 - s) + r1 * s) * np.ones((len(P), 1))
    np.savez(CACHE / f"hair_{name}.npz", p=P.astype(np.float32), r=rad.astype(np.float32), c=np.clip(col, 0.001, 1).astype(np.float32))
    print(name, len(P), "hairs")


GOLD, DEEP, DARK = np.array([.60, .335, .115]), np.array([.30, .135, .040]), np.array([.030, .017, .011])


def tint(m, a, b, wild=.35):
    k = np.clip(rng.beta(2, 2, m) + rng.normal(0, .1, m), 0, 1)[:, None]
    return (a * (1 - k) + b * k) * np.exp(rng.normal(0, wild * .5, (m, 1)))


if __name__ == "__main__":
    hidden = (z < 1215) & (z > 600) & (ARM < .3) & (TAIL < .5) & ~head
    # ---- body
    dens = np.full(len(v), 62.0)
    dens *= (1 - palm) * (1 - np.clip(sole, 0, 1)) * (1 - step(TAIL, .4, .9)) * ~hidden * ~head
    dens *= np.where(FING > .5, .35, np.where(HAND > .5, .7, 1)) * np.where(FOOT > .5, .5, 1)
    p, nn, t, g = roots(dens)
    l = g(ln); k = g(nz[:, 0])
    P = comb(p, nn, t, l, 5, .34, k * .22, .10, .45, 9, 1)
    long_ = step(l, .009, .018)[:, None]
    col = tint(len(p), GOLD, DEEP) * (1 - .30 * long_)
    save("body", P, 4.2e-5 + 1.5e-5 * long_[:, 0], 1.0e-5, col)
    # ---- short fur of the face
    dens = head * bare_w * (1 - scalp_w) * (1 - beard * .7) * ~inside * 230.0 * np.where(ear, .25, 1) * (z > 1790)
    dens *= ~mouth_in
    p, nn, t, g = roots(dens)
    wh, red = tilaka(p); wh = wh * rng.random(len(p)) ** .3; paint = np.maximum(wh, red)
    l = g(ln) * (.45 + .55 * g(bare_w)) * (1 - .62 * paint); k = g(nz[:, 1])
    P = comb(p, nn, t, l, 6, .36, k * .20, .14, .50, 11, 2)
    e = g(np.clip(line, -60, 0)) / 60 + 1                                # darker towards the scalp
    col = tint(len(p), GOLD * 1.05, DEEP * 1.3, .3); col = col * (1 - .55 * step(e, .75, 1)[:, None])
    col = np.where(red[:, None] > .5, np.array([.42, .012, .006]) * rng.uniform(.7, 1.15, (len(p), 1)), np.where(wh[:, None] > .45, np.array([.80, .75, .66]) * rng.uniform(.75, 1.1, (len(p), 1)), col))
    save("face", P, 3.6e-5, .8e-5, col)
    # ---- brows
    p, nn, t, g = roots(brow * (brow > .25) * 170.0)
    P = comb(p, nn, t, .0125 * (.6 + .4 * g(brow)), 7, .42, g(nz[:, 0]) * .1, .12, .35, 7, 3, .2)
    save("brow", P, 5.0e-5, 1e-5, tint(len(p), DEEP * .75, DARK * 2.0))
    # ---- beard line
    p, nn, t, g = roots(beard * (beard > .2) * 185.0)
    b_ = g(beard); mid = np.exp(-(p[:, 0] / .030) ** 2) * (p[:, 1] < -.2)
    P = comb(p, nn, t, (.010 + .011 * mid + .005 * rng.random(len(p))) * (.5 + .5 * b_), 8, .40, g(nz[:, 0]) * .25, .22, .55, 14, 4, .22)
    save("beard", P, 5.0e-5, 1.2e-5, tint(len(p), DARK * 1.3, DEEP * .55))
    # ---- tail
    dens = step(TAIL, .35, .9) * (135 + 110 * step(along, .8, 1))
    p, nn, t, g = roots(dens)
    a_ = g(along)
    l = np.interp(a_, [0, .06, .3, .75, .86, .97, 1], [.008, .015, .021, .023, .038, .060, .060])
    P = comb(p, nn, t, l, 8, .42, g(nz[:, 0]) * .22, .14, .5, 13, 5, .15)
    k = step(a_ + rng.normal(0, .02, len(p)), .70, .90)[:, None]
    save("tail", P, 5.2e-5, 1.2e-5, tint(len(p), GOLD * .9, DEEP) * (1 - k) + tint(len(p), DARK, DARK * 1.8) * k)
    # ---- lashes
    Pl, cl = [], []
    for s in (1, -1):
        c = E * [s, 1, 1]; q = v - c; r = np.linalg.norm(q, axis=1)
        m = np.where((r > R + .0004) & (r < R + .0022) & (v[:, 1] < c[1] - .004))[0]
        for upper, cnt, le in ((1, 95, .0085), (0, 55, .0042)):
            i = m[(v[m, 2] > c[2]) == bool(upper)]
            a = np.arctan2(q[i, 0], np.abs(q[i, 2]))
            for th in np.linspace(np.percentile(a, 4), np.percentile(a, 96), cnt) + rng.normal(0, .015, cnt):
                e = np.abs(a - th); j = i[e < .06]
                if not len(j): continue
                j = j[np.argmin(np.abs(q[j, 2]) + 3 * np.abs(r[j] - R - .0014))]
                o = unit(q[j]); up = np.array([0, 0, 1.0 if upper else -1.0]); sd = np.array([np.sign(q[j, 0]) * abs(np.sin(th)) * .7, 0, 0])
                u_ = np.linspace(0, 1, 7)[:, None]
                Pl.append(v[j] + le * rng.uniform(.75, 1.1) * (o * u_ * .85 + (up * .65 + sd) * u_ ** 2 * (.9 if upper else .5) - up * .15 * u_ * (1 - u_)))
    save("lash", np.array(Pl), 5e-5, 1e-5, np.tile(DARK * .6, (len(Pl), 1)))
    # ---- long hair: guides grow, fall and slide over the shoulders; many strands follow each guide
    dens = scalp_w * 1.0
    a_ = area * dens[f].mean(1); total = a_.sum(); print("scalp", round(total), "cm2")
    gp, gn, _, _ = (lambda s_: roots(dens * s_))(2600 / total / SHARE)
    G = len(gp); N = 46
    small = np.load(CACHE / "muscles.npz")
    sv = small["v"].astype(float); sn = normals(sv, small["f"]); tree = cKDTree(sv)
    lay = rng.random(G)
    H0 = np.array([0, -.105, 1.985])
    rel = gp - H0
    front = step(-gp[:, 1], .135, .200) * step(np.abs(gp[:, 0]), .030, .055)              # temple strands may fall before the shoulder
    fwd = (rng.random(G) < .55 * front)
    ln_g = rng.uniform(.62, .84, G) * np.where(fwd, .72, 1)
    st = ln_g / (N - 1)
    pos = gp + gn * .001; path = [pos.copy()]
    comb0 = unit(np.stack([np.sign(rel[:, 0]) * (.15 + 5.0 * np.abs(rel[:, 0])), np.full(G, 1.0), np.full(G, .22)], 1))
    di = unit(gn * .75 + comb0 * .8)
    sx = np.sign(gp[:, 0] + rng.normal(0, .004, G))
    for k in range(1, N):
        s = k / (N - 1)
        gr = step(k * st, .015, .16)
        want = comb0 * (1 - gr)[:, None] + down * gr[:, None] * 1.4
        want[:, 0] += sx * np.where(fwd, .22, .05) * np.exp(-(k * st / .22) ** 2)
        want[:, 1] += np.where(fwd, -.55, .16) * np.exp(-((k * st - .16) / .13) ** 2)
        di = unit(di * .70 + unit(want) * .30)
        q = pos + di * st[:, None]
        dd, i = tree.query(q)
        h = ((q - sv[i]) * sn[i]).sum(1)
        need = .004 + (.022 * lay) * step(k * st, 0, .10) + .006 * lay * s
        h = np.where(dd > .05, np.maximum(h, dd * .7), h)
        q += sn[i] * np.clip(need - h, 0, .02)[:, None]
        di = unit(q - pos); pos = pos + di * st[:, None]; path.append(pos.copy())
    path = np.stack(path, 1)
    for _ in range(3): path[:, 1:-1] = (path[:, :-2] + 2 * path[:, 1:-1] + path[:, 2:]) / 4
    # waves
    s = np.linspace(0, 1, N)[None]; dist = s * ln_g[:, None]
    tg = unit(np.gradient(path, axis=1)); b1 = unit(np.cross(tg, [0.2, 1.0, 0.1])); b2 = np.cross(tg, b1)
    wl = rng.uniform(.085, .135, G)[:, None]; ph = rng.uniform(0, 6.28, G)[:, None]; am = rng.uniform(.0035, .0075, G)[:, None] * step(dist, .05, .25)
    path = path + b1 * (am * np.sin(dist / wl * 6.28 + ph))[..., None] + b2 * (am * .55 * np.cos(dist / wl * 6.28 + ph))[..., None]
    np.savez(CACHE / "guides.npz", path=path)
    p, nn, _, _ = roots(dens * 95000 / total)
    m = len(p); print(m, "strands")
    dd, j = cKDTree(gp).query(p, k=3)
    pick = np.where(rng.random(m) < .68, 0, np.where(rng.random(m) < .6, 1, 2)); j = j[np.arange(m), pick]
    o = p - gp[j]
    sp_ = 1 - .72 * step(s, .02, .35) + .25 * step(s, .75, 1)
    P = path[j] + o[:, None] * sp_[..., None]
    fl = rng.normal(0, 1, (m, 4, 3)) * (.0011 + .0045 * (rng.random(m) < .06))[:, None, None]
    for q in range(4):
        P += fl[:, q, None] * (np.sin(s * (5 + 7 * q) * np.pi + rng.uniform(0, 6.28, (m, 1))) * step(s, .02, .3))[..., None] * (1.0 if q < 2 else .6)
    # not all strands are equally long
    cut = rng.uniform(.80, 1.0, m)[:, None]
    si = np.linspace(0, 1, N)[None] * cut * (N - 1); lo = np.minimum(si.astype(int), N - 2); fr = (si - lo)[..., None]
    I = np.arange(m)[:, None]; P = P[I, lo] * (1 - fr) + P[I, lo + 1] * fr
    dd, i = tree.query(P.reshape(-1, 3), workers=4)
    h = ((P.reshape(-1, 3) - sv[i]) * sn[i]).sum(1)
    P = (P.reshape(-1, 3) + sn[i] * (np.clip(.0022 - h, 0, .01) * (dd < .03))[:, None]).reshape(m, N, 3); P[:, 0] = p
    lite = np.clip(rng.normal(.25, .25, m), 0, 1)[:, None]
    save("head", P, 5.6e-5, 1.6e-5, (DARK * .75 * (1 - lite) + np.array([.085, .042, .022]) * lite))
