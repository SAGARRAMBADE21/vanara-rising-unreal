"""Every rock must touch the land or another rock: prints those that hang in the air."""
import json
import numpy as np
from scipy.ndimage import map_coordinates
from scipy.spatial import cKDTree
z = np.load("Saved/corner_z.npy"); mesh = {k: np.array(v["v"]) for k, v in json.load(open("Saved/corner/rocks_mesh.json")).items()}
rows = [(f, i, r) for f in ("rocks", "rocks_north", "rocks_south", "rocks_tower") for i, r in enumerate(json.load(open(f"corner/{f}.json")))]
def turn(v, q):
    x, y, w = np.array(q[:3]), v, q[3]; t = 2 * np.cross(x, y); return y + w * t + np.cross(x, t)
pts = [turn(mesh[r[0]] * r[8], r[4:8]) + r[1:4] for _, _, r in rows]
T = json.load(open("corner/tower.json")); tx, ty, tz, tt, ts = T["at"]; tt = np.radians(tt); tv = mesh[T["kind"]] * ts            # the tower, for the rocks that lean on it
tower = cKDTree(np.c_[tv[:, 0] * np.cos(tt) - tv[:, 1] * np.sin(tt) + tx, tv[:, 0] * np.sin(tt) + tv[:, 1] * np.cos(tt) + ty, tv[:, 2] + tz])
gap = np.array([(p[:, 2] - map_coordinates(z, (p[:, 1] + 504, p[:, 0] + 504), order=1)).min() for p in pts])
bad = []
for k in np.nonzero(gap > .12)[0]:
    tree = cKDTree(pts[k]); near = [j for j in range(len(rows)) if j != k and np.linalg.norm(np.array(rows[j][2][1:3]) - rows[k][2][1:3]) < 14]
    d = min([tree.query(pts[j], distance_upper_bound=3)[0].min() for j in near] or [9]); 
    d = min(d, tower.query(pts[k])[0].min() * .6)                                        # its points lie further apart
    if d > .45: bad.append((rows[k][0], rows[k][1], round(float(gap[k]), 2), round(float(d), 2)))
print("rocks", len(rows), "resting on others", int((gap > .12).sum()), "in the air", len(bad), bad, "sunk most", round(float(gap.min()), 2))
json.dump([b[:2] for b in bad], open("Saved/corner/bad.json", "w"))
