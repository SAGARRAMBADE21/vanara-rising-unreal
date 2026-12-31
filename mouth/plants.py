"""The valley mouth, step 5: what grows there. In the spot itself exactly the plants of corner/places.json; round it and on the way to the valley new ones by the same rules (corner/plants.py).
python mouth/plants.py -> mouth/places.json, in the form and the places of plants/places.json (metres on the valley's map)"""
import json
import re
import numpy as np
from scipy.spatial import cKDTree

g = json.load(open("mouth/ground.json")); X0, Y0, Z0, EDGE, H = g["x0"], g["y0"], g["z0"], g["points"][0] - 505, 504
code = open("corner/plants.py", encoding="utf8").read()
for was, now in (("Saved/corner_z.npy", "Saved/mouth/z.npy"), ("Saved/corner_zones.npz", "Saved/mouth/zones.npz"), ("default_rng(7)", "default_rng(19)"), ("gap, reach = 3.9, 175", "gap, reach = 3.9, 376"),
                 ('for r in json.load(open(f"corner/{f}.json"))]', 'for r in json.load(open(f"corner/{f}.json"))] + json.load(open("mouth/rocks.json"))'), ('json.dump({k: np.round(', "0 and ({k: np.round("), (' for k, v in out.items()}, open("corner/places.json", "w"))', " for k, v in out.items()})")):
    assert code.count(was) == 1, was
    code = code.replace(was, now)
code, n = re.subn(r"reach=\d+", "reach=N", code)                               # the spot had some kinds only near its middle
space = dict(__name__="plants")
exec(compile(code, "plants.py", "exec"), space)
new, old = space["out"], json.load(open("corner/places.json"))
same = np.abs(np.load("Saved/mouth/z.npy") - np.load("Saved/corner_z.npy")) < 0.01
low = set(space["name"])                                                       # the kinds that grow in clumps
trees = ("alder", "oak", "bamboo", "banana", "pachira")
rocks = np.array([r[1:3] for r in json.load(open("mouth/rocks.json"))])
out = {}
for k in new:
    a, b = np.asarray(old[k], float), np.asarray(new[k], float)
    here = lambda q: same[np.rint(q[:, 1] + H).astype(int), np.rint(q[:, 0] + H).astype(int)] & (q[:, 0] < 200)
    a = a[here(a)]
    if k in low:
        a, b = a[a[:, 0] < 174], b[(b[:, 0] >= 174) & (np.abs(b[:, 1]) < 210)]
    else:
        b = b[~here(b)]
        if k in ("bush", "shrub", "trunk", "stump", "root", "reed", "weed"):       # not seen from further away
            b = b[(np.abs(b[:, 1]) < 270) & (b[:, 0] > -260)]
    b = b[(b[:, 0] < EDGE - 1.5) & (np.abs(b[:, 1]) < H - 3) & (b[:, 0] > 3 - H)]
    if k in trees and len(a) and len(b):
        b = b[cKDTree(a[:, :2]).query(b[:, :2])[0] > 2.2]
    out[k] = np.r_[a, b]
    print(k, len(a), "kept +", len(b), "new", end="; ")
rows = {}
for k, q in out.items():
    q = q.copy(); q[:, 0], q[:, 1], q[:, 2], q[:, 3] = X0 - q[:, 0] + 2032, Y0 - q[:, 1] + 2032, q[:, 2] + Z0, (q[:, 3] + 180) % 360
    rows[k] = np.round(q, 3).tolist()
json.dump(rows, open("mouth/places.json", "w"))
print("\nall", sum(map(len, rows.values())), {k: [round(min(c), 1) for c in zip(*v)][:2] + [round(max(c), 1) for c in zip(*v)][:2] for k, v in rows.items() if k in ("alder", "taro")})
