"""Pictures of the test spot from fixed places: python corner/photo.py <folder> [place ...]
A place is x, y (metres from the middle, y to the south), height above the ground, and the point looked at with its height above the river."""
import io, math, os, sys, time
import numpy as np
from PIL import Image
sys.path.insert(0, "unreal")
from call import use
PLACES = {
    "east": ((-32, 5, 1.7), (30, 6, 4)), "west": ((30, 5, 1.7), (-30, 4, 4)), "south": ((2, -9, 1.7), (4, 24, 7)), "north": ((8, 9, 1.7), (-18, -20, 3)),
    "among": ((-2, 9, 1.7), (14, 18, 5)), "gate": ((-120, 2, 1.7), (0, 10, 12)), "air": ((-75, -70, 45), (10, 10, 0)), "high": ((-230, -230, 170), (60, 60, 0)), "bank": ((8, -20, 4.5), (-14, -34, 0)), "bank2": ((-2, -20, 1.7), (22, -36, 1.5)), "edge": ((-52, 9, 1.7), (-34, 26, 2)), "tower": ((6, 7, 1.7), (13, -31, 7)), "tower2": ((-22, -23, 1.7), (12, -31, 6)), "out": ((40, 2, 1.7), (300, -60, 10)),
}
z = np.load("Saved/corner_z.npy"); folder = sys.argv[1]; os.makedirs(folder, exist_ok=True)
for flag in ("Splines", "BillboardSprites", "SelectionOutline", "Grid"):
    use("EditorToolset.EditorAppToolset/SetShowFlag", flagName=flag, bEnabled=False)
for name in sys.argv[2:] or PLACES:
    (x, y, up), (tx, ty, tz) = PLACES[name]
    h = max(float(z[y + 504, x + 504]), 0 if abs(x) < 60 else -3) + up
    use("EditorToolset.EditorAppToolset/SetCameraTransform", translation={"x": x * 100, "y": y * 100, "z": h * 100},
        rotation={"pitch": math.degrees(math.atan2(tz - h, math.hypot(tx - x, ty - y))), "yaw": math.degrees(math.atan2(ty - y, tx - x)), "roll": 0})
    time.sleep(4)
    _, pictures = use("SceneCaptureToolset.SceneCaptureToolset/CaptureEditorViewport")
    Image.open(io.BytesIO(pictures[0])).convert("RGB").save(f"{folder}/{name}.jpg", quality=90); print(name, end=" ", flush=True)
