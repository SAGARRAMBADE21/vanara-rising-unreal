"""The valley mouth: no boulder of the way in hangs in the air, no tree stands in the water or on the valley's own land."""
import json
import numpy as np
from scipy.ndimage import map_coordinates

g = json.load(open("mouth/ground.json")); H = 504
code = open("corner/check.py", encoding="utf8").read()
a = 'rows = [(f, i, r) for f in ("rocks", "rocks_north", "rocks_south", "rocks_tower") for i, r in enumerate(json.load(open(f"corner/{f}.json")))]'
assert a in code
code = code.replace(a, 'rows = [(f, i, r) for f in ("corner/rocks", "corner/rocks_north", "corner/rocks_south", "corner/rocks_tower", "mouth/rocks") for i, r in enumerate(json.load(open(f"{f}.json")))]')
exec(code.replace("Saved/corner_z.npy", "Saved/mouth/z.npy").replace("Saved/corner/bad.json", "Saved/mouth/bad.json"), dict(__name__="check"))
hang = {i for f, i in json.load(open("Saved/mouth/bad.json")) if f == "mouth/rocks"}
if hang:                                                                       # such a boulder is left out
    rest = [r for i, r in enumerate(json.load(open("mouth/rocks.json"))) if i not in hang]
    json.dump(rest, open("mouth/rocks.json", "w"))
    print("taken out:", len(hang), "- run mouth/plants.py and this check again")
depth = np.load("Saved/mouth/zones.npz")["depth"]
z = np.load("Saved/mouth/z.npy")
for k, v in json.load(open("mouth/places.json")).items():
    q = np.array([r[:3] for r in v]); u, w = g["x0"] - (q[:, 0] - 2032), g["y0"] - (q[:, 1] - 2032)
    wet = depth[np.rint(w + H).astype(int), np.rint(u + H).astype(int)] > -.2
    off = q[:, 2] - g["z0"] - map_coordinates(z, (w + H, u + H), order=1)
    print(f"{k}: {len(q)}", f"in water {int(wet.sum())}" if k not in ("reed", "weed") else "", f"over the ground at most {off.max():.2f} m, below {off.min():.2f}", "ON THE VALLEY" if (q[:, 0] < 4064).any() else "", end="; ")
