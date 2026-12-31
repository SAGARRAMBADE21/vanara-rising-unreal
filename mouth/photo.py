"""Pictures of the valley mouth from fixed places: python mouth/photo.py <folder> [place ...]
A place is u, v (metres of the spot, see mouth/land.py; the valley begins at u = 378), height above the ground, and the point looked at with its height above the river there."""
import io
import json
import math
import os
import sys
import time

import numpy as np
from PIL import Image

sys.path.insert(0, "unreal")
from call import use

Image.MAX_IMAGE_PIXELS = None
PLACES = {"exit": ((520, -78, 1.7), (330, -20, 4)), "seam": ((410, 5, 1.7), (340, -40, 1)), "seam2": ((345, 20, 1.7), (400, -45, 2)), "way": ((330, 8, 1.7), (200, 0, 5)), "gate": ((120, -12, 1.7), (0, 10, 8)), "spot": ((41, 5, 1.7), (-30, 9, 4)), "tower": ((-6, 7, 1.7), (13, -31, 7)),
          "air": ((520, 160, 120), (120, -20, 0)), "high": ((330, 330, 260), (60, -30, 0)), "back": ((60, -30, 45), (420, 0, 10))}
g = json.load(open("mouth/ground.json")); land = json.load(open("land/ground.json"))
z = np.load("Saved/mouth/z.npy"); valley = Image.open("land/ground.png")


def height(u, v):
    if u <= g["points"][0] - 505:
        return float(z[int(round(v)) + 504, int(round(u)) + 504]) + g["z0"]
    return (valley.getpixel((int(g["x0"] - u + 2032), int(g["y0"] - v + 2032))) - 32768) / 128 * land["scale_z"] / 100 + land["location_z_cm"] / 100


folder = sys.argv[1]
os.makedirs(folder, exist_ok=True)
for flag in ("Splines", "BillboardSprites", "SelectionOutline", "Grid"):
    use("EditorToolset.EditorAppToolset/SetShowFlag", flagName=flag, bEnabled=False)
for name in sys.argv[2:] or PLACES:
    (u, v, up), (a, b, c) = PLACES[name]
    h = max(height(u, v), -3) + up
    dx, dy, dz = u - a, v - b, c - 3 - h
    use("EditorToolset.EditorAppToolset/SetCameraTransform", translation={"x": (g["x0"] - u) * 100, "y": (g["y0"] - v) * 100, "z": h * 100},
        rotation={"pitch": math.degrees(math.atan2(dz, math.hypot(dx, dy))), "yaw": math.degrees(math.atan2(dy, dx)), "roll": 0})
    time.sleep(4)
    _, pictures = use("SceneCaptureToolset.SceneCaptureToolset/CaptureEditorViewport")
    Image.open(io.BytesIO(pictures[0])).convert("RGB").save(f"{folder}/{name}.jpg", quality=90); print(name, end=" ", flush=True)
