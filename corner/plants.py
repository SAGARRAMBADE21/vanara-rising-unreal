"""The test spot, step 6: what grows where. The rules of the valley (plants/place.py) for this land, but nothing stands inside a boulder.
python corner/plants.py -> corner/places.json: per kind [x, y, z (metres from the middle), turn, size, model number 0..1, tilt forward, tilt sideways]"""
import json
import numpy as np
from scipy import ndimage as nd
from scipy.spatial import cKDTree

z = np.load("Saved/corner_z.npy"); N = len(z); H = N // 2; m = np.load("Saved/corner_zones.npz"); rng = np.random.default_rng(7)
cover = dict(zip("cliff layered mossy heights forest meadow leaves shade pebbles stony earth".split(), m["cover"] / np.float32(255)))
shore, depth, broad = m["shore"], m["depth"], m["broad"]; gy, gx = np.gradient(nd.gaussian_filter(z, 1))
size_of = {k: np.ptp(np.array(v["v"]), axis=0) for k, v in json.load(open("Saved/corner/rocks_mesh.json")).items()}
rocks = [r for f in ("rocks", "rocks_north", "rocks_south", "rocks_tower") for r in json.load(open(f"corner/{f}.json"))]
tower = json.load(open("corner/tower.json")); tx, ty, _, turn, big = tower["at"]; size_of["foot"] = np.array([1, 1, 1]); turn = np.radians(turn)
rocks += [["foot", tx + d * np.cos(turn) - e * np.sin(turn), ty + d * np.sin(turn) + e * np.cos(turn), 0, 0, 0, 0, 1, 9.5 * big] for d in (-5, 0, 5) for e in (-1.5, 1.5)]      # nothing grows inside the tower
where = cKDTree([r[1:3] for r in rocks]); radius = np.array([size_of[r[0]][:2].max() * r[8] / 2 for r in rocks])


def patches(cell):
    n = nd.zoom(rng.standard_normal((N // cell + 5,) * 2).astype(np.float32), cell, order=1)[:N, :N]
    return n / n.std()


def step(low, high, v):
    t = np.clip((v - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


c30, c90, c12 = patches(30), patches(90), patches(12); wood = np.maximum(cover["forest"], cover["shade"]); C = cover
Y, X = np.mgrid[-H:H + 1, -H:H + 1]; away = np.hypot(X, Y * 1.3)                       # the spot itself is an open bank with single trees, the forest closes round it
open_ = step(24, 52, away) * step(7, 16, shore)


def grow(gap, chance, small, large, sink=0.0, wet=False, room=0.0, few_large=False, reach=N):
    """One place per cell of a shaken grid of `gap` metres, kept by chance; `room`: metres to the next boulder."""
    n = int(min(N - 12, 2 * reach) / gap); r, q = np.mgrid[0:n, 0:n]; a = N / 2 - n * gap / 2
    x, y = (a + (q + .5 * (r % 2) + rng.uniform(.08, .92, q.shape)) * gap).ravel().clip(3, N - 4), (a + (r + rng.uniform(.08, .92, r.shape)) * gap).ravel().clip(3, N - 4)
    i, j = y.astype(int), x.astype(int); keep = (rng.random(x.size) < chance[i, j]) & (wet | ((C["pebbles"][i, j] < .4) & (shore[i, j] > 1.6)))
    x, y, i, j = x[keep], y[keep], i[keep], j[keep]
    d, k = where.query(np.c_[x - H, y - H], 6); free = (d > radius[k] * (1 if room else .85) + room).all(1); x, y, i, j = x[free], y[free], i[free], j[free]
    size = small + (large - small) * (rng.beta(1, 4, x.size) if few_large else rng.beta(2, 2, x.size))
    high = nd.map_coordinates(z, (y, x), order=1) - sink * size * np.tan(np.radians(np.minimum(np.degrees(np.arctan(np.hypot(gx[i, j], gy[i, j]))), 50)))
    return np.c_[x - H, y - H, high, rng.uniform(0, 360, x.size), size, rng.random(x.size)]


def lie(rows, sink, loose):
    """Dead wood follows the slope it lies on."""
    i, j, t = (rows[:, 1] + H).astype(int), (rows[:, 0] + H).astype(int), np.radians(rows[:, 3]); sx, sy = gx[i, j], gy[i, j]; rows = rows.copy(); rows[:, 2] -= sink * rows[:, 4]
    return np.c_[rows, np.degrees(np.arctan(sx * np.cos(t) + sy * np.sin(t))) + rng.normal(0, 1, len(t)) * loose, -np.degrees(np.arctan(sy * np.cos(t) - sx * np.sin(t))) + rng.normal(0, 1, len(t)) * loose]


flat = lambda a, b: step(b, a, broad); out = {}
out["alder"] = np.r_[grow(9, open_ * np.maximum(wood * .85, .25) * flat(26, 38), .85, 1.5, .4, room=1.0),
                     [[*p, float(z[int(p[1]) + H, int(p[0]) + H]) - .15, t, s, k] for p, t, s, k in (((-24.5, 9.5), 40, 1.0, .1), ((25.5, 9.0), 200, .85, .6), ((-3, -24.5), 120, .8, .35), ((35, -25), 310, 1.05, .8))]]
out["oak"] = grow(6, open_ * np.maximum(wood * .5, C["stony"] * .5 + C["mossy"] * .45) * flat(36, 47) + .05 * (1 - open_) * step(6, 12, shore), .6, 1.25, .5, room=.6)
out["bamboo"] = grow(3.2, step(.55, .95, c90 * .5 + c30 * .7) * step(80, 30, shore) * step(4, 9, shore) * flat(20, 30) * .8, .6, 1.05, .15, room=.5)
out["banana"] = grow(3.6, step(60, 20, shore) * step(.2, .8, c30 * .6 - c90 * .4 + .3 * c12) * flat(24, 34) * .6, .7, 1.2, .1, room=.3)
out["pachira"] = grow(4, step(2, 3, shore) * step(16, 8, shore) * step(-.3, .6, c12) * flat(20, 30) * .5, 1.4, 3.0, .1, room=.3)
out["fern"] = grow(3.6, (wood * (.5 + .35 * step(-.5, .8, c12)) + .5 * C["stony"] + .25 * C["mossy"]) * flat(32, 44), .7, 1.6, .05, reach=230)
out["bush"] = grow(4.5, (.18 * (C["meadow"] + C["leaves"]) + .4 * C["earth"] + .3 * C["stony"] + .12 * C["mossy"]) * flat(28, 40), .6, 1.2, .15, reach=260)
out["shrub"] = grow(4, (.35 * wood * step(-.3, .8, c12) + .4 * C["stony"] + .25 * C["mossy"]) * flat(30, 42), .8, 1.6, .08, reach=300)
shallow = (depth > .04) & (depth < .6)
out["reed"] = grow(1.5, shallow * step(-.1, .5, c12 + .5 * c30) * .8, .9, 1.8, wet=True, reach=260)
out["bulrush"] = grow(2.2, ((depth > -.1) & (depth < .7)) * step(.7, 1.1, c30 - .3 * c12) * .5, .7, 1.1, wet=True, reach=300)
out["weed"] = grow(1.4, ((depth > .6) & (depth < 2.6)) * step(.5, 1.0, c12 - .3 * c30) * .7, 1.2, 2.6, wet=True, reach=120)
out["weed"][:, 4] = np.minimum(out["weed"][:, 4], depth[(out["weed"][:, 1] + H).astype(int), (out["weed"][:, 0] + H).astype(int)] / .8)
out["trunk"] = lie(grow(17, (.4 * wood + .3 * C["stony"]) * flat(18, 28), .8, 1.7, room=1.8, reach=250), .03, 1.5)
out["stump"] = lie(grow(22, .4 * wood * flat(18, 28), .7, 1.3, room=1.0, reach=250), .05, 3)
out["root"] = lie(grow(24, (.3 * wood + .4 * step(10, 5, shore)) * flat(18, 28), .6, 1.1, room=1.0, reach=250), .05, 4)
# Low plants grow in clumps: one kind leads, two others mix in, and the next clump is led by another kind. Each kind keeps to the light and water it likes.
#          smallest, largest, plants in a clump, spread (m), likes: sun, shade, wet, rock
KIND = {"castor": (.45, 1.1, 5, 1.7, .35, .02, .15, 0), "cassia": (.45, 1.0, 6, 1.6, .6, .35, .1, .1), "taro": (.7, 1.6, 9, 1.3, .15, .5, 2.2, 0), "gold": (.8, 1.7, 7, 1.2, .1, .7, .3, .2),
        "rosette": (1.0, 2.2, 9, 1.2, .5, .6, .2, 1.2), "youngbanana": (.55, 1.05, 4, 1.8, .5, .3, .9, 0), "leafy": (.7, 1.4, 5, 1.6, .6, .7, .2, .5), "herb": (1.8, 3.6, 14, 1.5, 1.2, .1, .3, .5),
        "anthurium": (1.0, 2.1, 7, 1.1, 0, 1.0, .5, .3), "calathea": (1.1, 2.3, 9, 1.1, 0, 1.0, .5, .1), "nettle": (3.0, 5.5, 14, 1.2, .5, .7, .3, .2), "blossom": (1.3, 2.4, 22, 1.5, 1.1, .15, .2, .2),
        "smallfern": (1.2, 3.1, 14, 1.5, .15, 2.4, 1.0, 1.4), "daisy": (.4, .85, 3, 1.5, .7, 0, .1, .8)}
name = list(KIND); like = np.array([KIND[k][4:] for k in name]); mates = np.array([KIND[k][1] * (1 if k in ("castor", "cassia", "youngbanana", "leafy", "daisy") else 0) > 0 for k in name])
gap, reach = 3.9, 175; n = int(2 * reach / gap); r, q = np.mgrid[0:n, 0:n]
sx, sy = (((v + rng.uniform(.05, .95, v.shape)) * gap) - reach for v in (q + .0, r + .0)); lead = np.full((n, n), -1); rows = {k: [] for k in name}
stem = cKDTree(np.concatenate([np.asarray(out[k])[:, :2] for k in ("alder", "oak", "bamboo", "banana", "pachira", "trunk", "stump")]))
for a in range(n):
    for b in range(n):
        i, j = int(sy[a, b]) + H, int(sx[a, b]) + H; sun = C["meadow"][i, j] + C["leaves"][i, j] + .2
        if C["pebbles"][i, j] > .5 or depth[i, j] > -.2 or broad[i, j] > 40 or rng.random() < (.1 if np.hypot(sx[a, b], sy[a, b]) < 85 else .5): continue        # some places stay grass only
        want = like @ [sun, wood[i, j], step(16, 5, shore[i, j]), C["stony"][i, j] + C["mossy"][i, j]] + 1e-3
        for near in lead[max(0, a - 1):a + 1, max(0, b - 1):b + 2].ravel(): want[near] *= .08 if near >= 0 else 1                       # not the same as next door
        first = rng.choice(len(name), p=want / want.sum()); lead[a, b] = first; want[first] = 0; want[mates & mates[first]] *= .3
        for k, part in ((first, 1.0), *((m, .35) for m in rng.choice(len(name), 2, False, p=want / want.sum()))):
            low, high, many, wide, *_ = KIND[name[k]]; many = max(1, int(many * part * rng.uniform(.7, 1.5))); d = np.abs(rng.normal(0, wide, many)); t = rng.uniform(0, 6.283, many)
            size = low + (high - low) * np.clip(1.05 - d / (2.2 * wide) - rng.uniform(0, .45, many), 0, 1)                             # tall in the middle, young ones outside
            rows[name[k]].append(np.c_[sx[a, b] + d * np.cos(t), sy[a, b] + d * np.sin(t), 0 * d, rng.uniform(0, 360, many), size, rng.random(many)])
for k in name:
    v = np.concatenate(rows[k]); i, j = np.rint(v[:, 1] + H).astype(int), np.rint(v[:, 0] + H).astype(int); d, near = where.query(v[:, :2], 6)
    v = v[(d > radius[near] * .85).all(1) & (stem.query(v[:, :2])[0] > .45) & (C["pebbles"][i, j] < .5) & (broad[i, j] < 42)]
    v[:, 2] = nd.map_coordinates(z, (v[:, 1] + H, v[:, 0] + H), order=1) - .04; out[k] = v
del out["fern"], out["bulrush"]                                                            # animated models that cannot bend when the figure walks through them; the small ferns and the reeds can
for k, v in out.items():                                                               # nothing but water plants stands in the river or at its edge
    if k not in ("reed", "bulrush", "weed"):
        v = np.asarray(v); out[k] = v[depth[np.rint(v[:, 1] + H).astype(int), np.rint(v[:, 0] + H).astype(int)] < -.25]
json.dump({k: np.round(np.asarray(v), 3).tolist() for k, v in out.items()}, open("corner/places.json", "w"))
print({k: (len(v), int((np.abs(np.asarray(v)[:, :2]) < 30).all(1).sum())) for k, v in out.items()})
