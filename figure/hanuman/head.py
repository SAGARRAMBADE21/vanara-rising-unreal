"""Step 4: the forms of the face in detail, on a three times refined mesh.
python head.py       -> only the head, for looking (cache/head_look.npz)
detail(s, eye, r)    -> used by detail.py on the whole figure"""
import sys
from mh import *
from tools import *


def ball(c, r, k=24):
    a, b = np.meshgrid(np.linspace(0, np.pi, k), np.linspace(0, 2 * np.pi, 2 * k, endpoint=False), indexing="ij")
    p = np.stack([np.sin(a) * np.cos(b), np.cos(a), np.sin(a) * np.sin(b)], -1).reshape(-1, 3) * r + c
    i = np.arange(k * 2 * k).reshape(k, 2 * k)
    return p, np.stack([i[:-1], np.roll(i, -1, 1)[:-1], np.roll(i, -1, 1)[1:], i[1:]], -1).reshape(-1, 4)


def detail(s, eye, R):
    mm = 0.001
    HEADZ = 1.79
    IF = np.where((s.v[:, 2] > HEADZ) & (s.v[:, 1] < -0.13) & (s.ns[:, 1] < 0.35))[0]
    IS = np.where((s.v[:, 0] > 0.03) & (s.v[:, 2] > HEADZ) & (s.ns[:, 0] > 0.1))[0]
    def P(*pts):
        out = []; V = s.v[IF]
        for x, z in pts:
            i = IF[(np.abs(V[:, 0] - x * mm) < 0.004) & (np.abs(V[:, 2] - z * mm) < 0.004)]
            y = s.v[i, 1]
            q = np.hypot(s.v[i, 0] - x * mm, s.v[i, 2] - z * mm) + 0.25 * (y - y.min())
            out.append(s.v[i[np.argmin(q)]])
        return np.array(out)
    def SD(*pts):
        out = []; V = s.v[IS]
        for y, z in pts:
            i = IS[(np.abs(V[:, 1] - y * mm) < 0.005) & (np.abs(V[:, 2] - z * mm) < 0.005)]
            q = np.hypot(s.v[i, 1] - y * mm, s.v[i, 2] - z * mm) + 0.25 * (s.v[i, 0].max() - s.v[i, 0])
            out.append(s.v[i[np.argmin(q)]])
        return np.array(out)
    ex, ey, ez = eye / mm
    H = np.zeros(len(s.v))
    # --- large forms: cheekbone, chewing muscle, brow
    def bump(at, r, by):
        s.swell(np.asarray(at) if np.ndim(at) else at, np.asarray(r) * mm, by * mm)
    s.refresh(8)
    H = np.zeros(len(s.v))
    # --- muzzle: its border, the bulge of the upper lip, the shallow middle groove
    H += s.furrow(P((25, 1914), (33, 1904), (43, 1891), (51, 1873), (53, 1853)), [.005, .0065, .0075, .008, .009], .0030, ends=.25, depth=.012)
    H += s.belly(P((29, 1899), (39, 1885), (45, 1869)), [.008, .012, .010], [.0006, .0020, .0006], ends=.35, edge=1, depth=.010)
    H += s.belly(P((9, 1896), (17, 1886), (24, 1878)), [.009, .013, .011], [.0004, .0014, .0004], ends=.35, edge=1, depth=.008)
    H += s.furrow(P((0, 1896), (0, 1888), (0, 1881)), .0035, .0011, both=False, ends=.3, depth=.005)
    H += s.furrow(P((9, 1845.5), (20, 1846), (30, 1850)), .005, .0014, ends=.3)
    H += s.furrow(P((0, 1843), (12, 1843)), .006, .0014, ends=.0)
    s.raise_(H, 2); s.refresh(4)
    H = np.zeros(len(s.v))
    # --- nose: wings, tip
    H += s.furrow(P((14.5, 1925), (20, 1921), (24.5, 1913), (24.5, 1906)), [.0022, .0028, .003, .003], .0020, ends=.3, depth=.003)
    H += s.belly(P((17, 1918), (20.5, 1912), (19, 1907)), [.004, .0055, .004], .0012, ends=.3, edge=.9, depth=.003)
    H += s.belly(P((0, 1935), (0, 1948), (0, 1960)), [.006, .0055, .006], .0012, ends=.3, edge=.9)
    # --- lids: fold of the upper lid, pouch of the lower
    a = lambda dx, dz: (ex + dx, ez + dz)
    H += s.furrow(P(a(-16, 3.5), a(-9, 9), a(1, 11), a(11, 8.5), a(19, 2.5)), [.0014, .0017, .0018, .0017, .0014], .0016, ends=.15, depth=.004)
    H += s.belly(P(a(-13, -9), a(-3, -12.5), a(9, -11.5), a(17, -7)), [.0022, .0035, .0035, .0024], .0013, ends=.3, edge=.9, depth=.004)
    H += s.furrow(P(a(-15, -11), a(-5, -17), a(8, -17), a(19, -11.5)), [.0018, .0024, .0024, .0018], .0014, ends=.22, depth=.004)
    H += s.furrow(P(a(-10, -20), a(2, -23), a(14, -20)), .002, .0007, ends=.3)
    for dz, l in ((1, 7), (-4, 7)):
        H += s.furrow(P(a(20, dz * .6), a(20 + l * .5, dz * 1.1), a(20 + l, dz * 1.7)), .0012, .0005, ends=.3, depth=.004)
    # --- grave brow: two short furrows, two folds across the root of the nose, faint lines on the forehead
    H += s.furrow(P((7.5, 1966), (8.5, 1974), (8, 1982)), .0024, .0009, ends=.35, depth=.005)
    H += s.furrow(P((-9, 1957), (0, 1958.5), (9, 1957)), .0016, .0011, ends=.25)
    H += s.furrow(P((-8, 1952), (0, 1953), (8, 1952)), .0014, .0008, ends=.25)
    for z, l, k in ((2000, 34, .0007), (2011, 38, .0007), (2023, 32, .0005)):
        H += s.furrow(P((-l, z - 3), (-l / 2, z + 1), (0, z - 1), (l / 2, z + 1), (l, z - 3)), .0028, k, ends=.2)
    s.raise_(H, 1); s.refresh(3)
    # --- lips
    H = np.zeros(len(s.v))
    H += s.belly(P((-13, 1852.5), (0, 1852), (13, 1852.5)), [.004, .006, .004], .0016, ends=.35, edge=.9, both=False) if False else 0
    rng = np.random.default_rng(3)
    for x in np.r_[np.linspace(-26, 26, 25)] + rng.normal(0, .5, 25):
        zc = 1865 + 0.0 * x
        for lo, hi in ((zc + 3.5, zc + 9 + rng.uniform(0, 5)), (zc - 11, zc - 4)):
            H += s.furrow(P((x, lo), (x * 1.03 + rng.normal(0, .4), hi)), .0006, .00035 * rng.uniform(.5, 1.3), ends=.35, both=False, depth=.004)
    s.raise_(H, 0); s.refresh(3)
    s.refresh(3)
    return s


if __name__ == "__main__":
    d = np.load(CACHE / "face.npz")
    v, f = d["v"], d["f"]
    keep = ((v[f][:, :, 2] > 1.74) & (np.abs(v[f][:, :, 0]) < 0.17) & (v[f][:, :, 1] > -0.4)).all(1)
    u, inv = np.unique(f[keep], return_inverse=True)
    v, f = v[u], inv.reshape(-1, 4)
    for _ in range(3):
        S, f2 = subdivide(f, len(v)); v, f = S @ v, f2
    s = Skin(v, f)
    print(len(v))
    detail(s, d["eye"], float(d["eyer"]))
    p1, q1 = ball(d["eye"], float(d["eyer"])); p2, q2 = ball(d["eye"] * [-1, 1, 1], float(d["eyer"]))
    np.savez(CACHE / "head_look.npz", **{"body:v": s.v, "body:f": s.f, "eyes:v": np.r_[p1, p2], "eyes:f": np.r_[q1, q2 + len(p1)]}, head=d["head"])
