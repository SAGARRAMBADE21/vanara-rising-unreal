"""The valley mouth, step 1: the land of the boulder spot (corner/) joined to the valley's east edge, where the river leaves.
The spot is turned half round, so its river runs on from the valley's. Its middle, 200 m to each side, stays exactly as it is; round it the land runs over into the measured land outside the valley.
The valley's own heights are only read.   python mouth/land.py -> mouth/ground.png, mouth/ground.json, mouth/river.json, Saved/mouth/z.npy, Saved/mouth/river.npz
Places: u, v = metres of the spot (corner/), as in all its files. In the level: x = X0 - u, y = Y0 - v, height = z + Z0 (metres from the middle of the valley)."""
import json
import numpy as np
from PIL import Image
from scipy import ndimage as nd
from scipy.spatial import cKDTree

Image.MAX_IMAGE_PIXELS = None
X0, Y0, Z0, EDGE = 2410, 1660, -4.3, 378                                   # the valley ends at u = 378
N, H = 1009, 504
old = np.load("Saved/corner_z.npy").astype(np.float64)
v, u = np.mgrid[-H:H + 1, -H:H + 1].astype(np.float64)


def step(low, high, a):
    t = np.clip((a - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


# --- the land outside the valley, as the mountains of land/far.py have it, in the heights and the direction of the spot
g = json.load(open("land/ground.json"))
near = (np.asarray(Image.open("land/ground.png"))[:, ::8].astype(np.float32) - 32768) / 128 * g["scale_z"] / 100 + g["location_z_cm"] / 100
valley = near[:, -1].astype(np.float64)                                    # its last column
code = open("land/far.py", encoding="utf8").read()
a_, b_ = code.index("def heights("), code.index("line = np.arange(-2032, 2033)")
full = np.load("../sources/yosemite/yosemite_2m.npy", mmap_mode="r")[:, ::-1]
space = dict(np=np, full=full, LEFT=11428 - 19999, TOP=-9714)
exec(code[a_:b_], space)
FLOOR = float(np.median(space["heights"](np.arange(-2032, 2033, 8), np.arange(-2032, 2033, 8)) - near[::8]))     # as in land/far.py
x, y = X0 - np.arange(-H, H + 1), Y0 - np.arange(-H, H + 1)
out = (space["heights"](x[::-1], y[::-1])[::-1, ::-1] - FLOOR).astype(np.float64)
rim = valley[np.clip(y + 2032, 0, 4064)]                                   # the valley's edge beside each row
at = H + EDGE
inside = step(12, 0, y - 2032)                                             # the last rows lie south of the valley's corner
out += ((rim - out[:, at]) * inside)[:, None] * step(70, 0, EDGE - u)
out = out - Z0

# --- the spot without its river where the river gets a new course, u > 200
raw = open("corner/land.py", encoding="utf8").read()
space = dict(json=json, np=np, nd=nd, Image=Image)
exec(raw[raw.index("N, MID"):raw.index("# the river follows")], space)
info = json.load(open("corner/ground.json"))
bare = space["z"] - info["water_at_middle"]
spot = np.where(u > 200, bare + (old - bare) * step(215, 203, u), old)

rng = np.random.default_rng(12)
wob = nd.gaussian_filter(rng.standard_normal((N, N)), 22); wob /= wob.std()
share = np.ones((N, N))
for border in (EDGE - u, u + H, v + H, H - v):                              # one after the other, so no crease runs into the corners
    share *= step(6, 142, border + 9 * wob * step(0, 40, border))
z = out + (spot - out) * share

# --- the river from the valley's last point to the spot's own course
line = json.load(open("corner/river.json"))
own = np.array([(p["x"], p["y"], p["z"], p["width"] - 2) for p in line])[::-1]          # downstream now: from u = 510 to -501
end = json.load(open("land/water.json"))["river_out"][-4:]
end = np.array([(X0 - (p["x"] - 2032), Y0 - (p["y"] - 2032), p["z"] - Z0, p["width"] - 2) for p in end])
own = own[own[:, 0] < 196]
way = end[-1, :2] - end[0, :2]; way /= np.hypot(*way)
knots = np.r_[end, [[*(end[-1, :2] + way * 45), 0, 20]], [[262, float(own[0, 1]) - 9, 0, 19]], own]
s = np.r_[0, np.cumsum(np.hypot(*np.diff(knots[:, :2], axis=0).T))]
from scipy.interpolate import PchipInterpolator
t = np.arange(0, s[-1], 2.0)
course = np.c_[[PchipInterpolator(s, knots[:, i])(t) for i in (0, 1, 3)]].T
wet = np.r_[0:len(end), len(end) + 2:len(knots)]                             # heights are known at the valley's end and in the spot
level = np.interp(t, s[wet], knots[wet, 2])
new = course[:, 0] > 190
course[new, 0:2] = np.where(np.arange(len(course))[new, None] > 12, nd.gaussian_filter1d(course[:, :2], 6, axis=0, mode="nearest")[new], course[new, :2])
level = np.minimum.accumulate(level)
dist, i = cKDTree(course[:, :2]).query(np.c_[u.ravel(), v.ravel()])
dist, i = dist.reshape(N, N), i.reshape(N, N)
w5 = nd.gaussian_filter(rng.standard_normal((N, N)), 5); w5 /= w5.std()
half = course[i, 2] / 2 + 1.3 * w5
r = np.clip(dist / np.maximum(half, 1), 0, 4)
bed = level[i] - 1.7 * np.clip(1 - r ** 2.2, 0, 1) + 0.12 * w5
bank = level[i] + np.maximum(dist - half, 0) ** 1.15 * (0.16 + 0.05 * w5)
cut = np.where(r < 1, np.minimum(z, bed), np.minimum(z, np.maximum(bank, level[i] + 0.03)))
low = (cut < level[i] + 0.05) & (r >= 1) & (dist < 40)
cut[low] = level[i][low] + 0.05 + 0.02 * dist[low] ** .5
keep = np.load("Saved/corner_river.npz")
z = np.where(((u > 196) | (u < -374)) & (dist < 130), cut, z)                                 # between them the river of the spot, as it was
river = dict(dist=np.where(u > 196, dist, keep["dist"]), half=np.where(u > 196, half, keep["half"]), level=np.where(u > 196, level[i], keep["level"]))

# --- the borders fit exactly: the valley's edge point by point, the mountains along the straight lines of their triangles (mouth/far.py)
body = z[:, :at + 1]
measured = lambda xs, ys: space_far["heights"](np.asarray(xs, float), np.asarray(ys, float)).astype(np.float64) - FLOOR - Z0
space_far = dict(np=np, full=full, LEFT=11428 - 19999, TOP=-9714)
exec(code[a_:b_], space_far)
gx = np.unique(np.r_[np.arange(2032, X0 + H + 1, 8), X0 + H])                 # x and y of their points along our borders
gy = np.unique(np.r_[np.arange(2032, Y0 + H + 1, 8), np.arange(2032, Y0 - H - 8, -8), Y0 - H, Y0 + H])
gy = gy[(gy >= Y0 - H) & (gy <= Y0 + H)]
side_x = x[:at + 1]
west = np.interp(y, gy, measured([2032], gy)[:, 0]); west = np.where(y <= 2032, rim - Z0, west)       # beside the valley, then below its corner
k = measured([2032], gy)[:, 0]; k[gy == 2032] = valley[-1] - Z0
west[y > 2032] = np.interp(y[y > 2032], gy, k)
north, south = (measured(gx, [place])[0] for place in (Y0 - H, Y0 + H))
north[0] = valley[Y0 - H + 2032] - Z0
goals = [(1, -1, west), (0, -1, np.interp(side_x, gx, north)), (0, 0, np.interp(side_x, gx, south)), (1, 0, np.interp(y, gy, measured([X0 + H], gy)[:, 0]))]
deep = np.clip(1.25 - dist[:, at] / half[:, at], 0, 1) ** .5                  # the valley's bed is shallow at its edge; in the river ours goes down again at once
for axis, end_, goal in goals:                                               # the difference at the border fades out over 16 m
    q = body if axis == 1 else body.T
    q = q[:, ::-1] if end_ else q
    long_ = 16 - 12.5 * deep if goal is west else np.full(len(q), 16.0)
    q += (goal - q[:, 0])[:, None] * step(1, 0, np.arange(q.shape[1])[None, :] / long_[:, None])
fits = max(np.abs((body if axis == 1 else body.T)[:, end_] - goal).max() for axis, end_, goal in goals)
full_z = np.pad(body, ((0, 0), (0, N - at - 1)), "edge")
np.save("Saved/mouth/z.npy", full_z.astype(np.float32))
np.savez("Saved/mouth/river.npz", **{k: q.astype(np.float32) for k, q in river.items()})

world = body[::-1, ::-1] + Z0                                                # north up, west left
top = np.abs(world).max() * 1.02
Image.fromarray((np.clip(world / top, -1, 1) * 32767 + 32768).round().astype(np.uint16)).save("mouth/ground.png")
pts = [dict(x=round(float(X0 - p[0]), 2), y=round(float(Y0 - p[1]), 2), z=round(float(l + Z0), 3), width=round(float(p[2]) + 2, 2), depth=2.0) for p, l in zip(course[::6], level[::6])]
ends = json.load(open("land/water.json"))["river_out"][-2:]                  # begins 9 metres before the valley's river ends and 3 cm below it, so no gap shows between the two
first = [dict(x=round(p["x"] - 2032, 2), y=round(p["y"] - 2032, 2), z=round(p["z"] - .03, 3), width=p["width"], depth=2.0) for p in ends] + [dict(p, z=min(p["z"], ends[-1]["z"] - .035)) for p in pts if p["x"] >= 2024]
json.dump(first, open("mouth/river.json", "w"))
json.dump(dict(points=[at + 1, N], x0=X0, y0=Y0, z0=Z0, left=2032, top=Y0 - H, scale_z=top / 256 * 100, metres=float(top)), open("mouth/ground.json", "w"))
same = np.abs(full_z - old) < 1e-4
print("heights %.1f to %.1f" % (world.min(), world.max()), "| spot unchanged:", bool(same[H - 200:H + 201, H - 200:H + 196].all()), "| river points", len(first), first[0], first[1], first[-1])
walk = body[H - 200:H + 201, H - 200:]
print("borders miss by %.4f m" % fits, "| steepest step per metre: everywhere %.1f, where one can walk %.1f, last metre before the valley %.2f" % (
    max(np.abs(np.diff(body, axis=k)).max() for k in (0, 1)), max(np.abs(np.diff(walk, axis=k)).max() for k in (0, 1)), np.abs(body[H - 200:H + 201, at] - body[H - 200:H + 201, at - 1]).max()))
