"""The test spot, step 1: the real land round the valley mouth (USGS, Joshua Tree, 1 m; beyond the measured window 4 m), with a river bed cut into its dry wash.
python corner/land.py -> corner/ground.png (16 bit), corner/ground.json, corner/river.json, Saved/corner_z.npy
Places: x, y in metres on the blueprint; the middle of the spot is (105, 792). In the level the middle is 0, 0 and the river surface there is 0 m."""
import json
import numpy as np
from PIL import Image
from scipy import ndimage as nd

N, MID = 1009, (105, 792)                                                  # points, one metre apart
fine = np.load("../sources/joshuatree/jt_1m.npy").astype(np.float64)       # blueprint x 0..2000, y 0..2000
wide = np.load("../sources/joshuatree/jt_4m.npy").astype(np.float64)       # blueprint x -500.., y -258.., every 4 m
gy, gx = np.mgrid[0:N, 0:N].astype(np.float64)
bx, by = gx - N // 2 + MID[0], gy - N // 2 + MID[1]
z = nd.map_coordinates(wide, [(by + 258) / 4, (bx + 500) / 4], order=3, mode="nearest")
inside = (bx >= 0) & (by >= 0)
f = nd.map_coordinates(fine, [by, bx], order=1, mode="nearest")
k = np.clip(bx / 12, 0, 1) * inside
z = z * (1 - k) + f * k

# the river follows the dry wash through the gap; width and the height of the water in metres
course = np.array([(-400, 742, 24), (-300, 770, 22), (-180, 790, 20), (-90, 792, 18), (-20, 784, 16), (30, 786, 14), (70, 788, 13), (100, 785, 13), (130, 781, 15), (165, 786, 18), (215, 792, 20), (290, 790, 20), (380, 772, 19), (470, 756, 19), (580, 742, 18), (620, 730, 18)], float)
d = np.r_[0, np.cumsum(np.hypot(*np.diff(course[:, :2], axis=0).T))]
u = np.arange(0, d[-1], 2.0)
line = np.c_[[nd.gaussian_filter1d(np.interp(u, d, course[:, i]), 5, mode="nearest") for i in range(3)]].T
rng = np.random.default_rng(4)
line[:, 2] *= 1 + 0.16 * nd.gaussian_filter1d(rng.standard_normal(len(u)), 7) * 3.5
from scipy.spatial import cKDTree
dist, i = cKDTree(line[:, :2]).query(np.c_[bx.ravel(), by.ravel()])
dist, i = dist.reshape(N, N), i.reshape(N, N)
low = np.array([np.percentile(z[(dist < 12) & (np.abs(i - j) < 6)], 15) if ((dist < 12) & (np.abs(i - j) < 6)).any() else np.nan for j in range(len(u))])
low = np.interp(u, u[~np.isnan(low)], low[~np.isnan(low)])
level = np.interp(u, *np.polynomial.polynomial.Polynomial.fit(u, low, 1).linspace(len(u)))    # one even fall of the water
level = np.minimum(level, nd.gaussian_filter1d(low, 20)) - 0.55
level = np.minimum.accumulate(level[::-1])[::-1] if level[0] > level[-1] else np.maximum.accumulate(level)
mid = level[np.argmin(np.hypot(line[:, 0] - MID[0], line[:, 1] - MID[1]))]
z, level = z - mid, level - mid
wob = nd.gaussian_filter(rng.standard_normal((N, N)), 5); wob /= wob.std()
half = line[i, 2] / 2 + 1.3 * wob
t = np.clip(dist / np.maximum(half, 1), 0, 4)
bed = level[i] - 1.7 * np.clip(1 - t ** 2.2, 0, 1) + 0.12 * wob          # deep in the middle, shallow at the edge
bank = level[i] + np.maximum(dist - half, 0) ** 1.15 * (0.16 + 0.05 * wob)   # rises gently at first, then the real land takes over
z = np.where(t < 1, np.minimum(z, bed), np.minimum(z, np.maximum(bank, level[i] + 0.03)))
low_ = (z < level[i] + 0.05) & (t >= 1) & (dist < 40)
z[low_] = level[i][low_] + 0.05 + 0.02 * dist[low_] ** .5
np.save("Saved/corner_z.npy", z.astype(np.float32)); np.savez("Saved/corner_river.npz", dist=dist.astype(np.float32), half=half.astype(np.float32), level=level[i].astype(np.float32))
top = max(z.max(), -z.min()) * 1.02; scale = top / 256 * 100                 # Unreal: 256 m per 100 % of scale
Image.fromarray((np.clip(z / top, -1, 1) * 32767 + 32768).round().astype(np.uint16)).save("corner/ground.png")
json.dump(dict(points=N, scale_z=scale, metres=top, middle=MID, water_at_middle=float(mid)), open("corner/ground.json", "w"))
pts = [dict(x=round(float(p[0] - MID[0]), 2), y=round(float(p[1] - MID[1]), 2), z=round(float(l), 3), width=round(float(p[2]) + 2.0, 2), depth=2.0) for p, l in zip(line[::6], level[::6])]
json.dump(pts, open("corner/river.json", "w")); print("heights", z.min().round(1), z.max().round(1), "river points", len(pts), "water", level.min().round(2), level.max().round(2))
