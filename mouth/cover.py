"""The valley mouth, step 3: its surfaces, by the rules of corner/cover.py; towards the valley they run over into the valley's own.
python mouth/cover.py -> Saved/mouth/cover_a|b|c.tga, trace.tga, Saved/mouth/zones.npz"""
import json
import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = None
m = json.load(open("mouth/ground.json"))
H, EDGE = 504, m["points"][0] - 505
rows = np.clip(m["y0"] - np.arange(-H, H + 1) + 2032, 0, 4064)                 # the valley's row beside each of ours
side = np.concatenate([np.asarray(Image.open(f"ground/work/{n}.tga"))[rows, 4060] for n in ("cover_a", "cover_b", "cover_c", "trace")], 1).astype(np.float32) / 255
code = open("corner/cover.py", encoding="utf8").read()
for was, now in (("Saved/corner_z.npy", "Saved/mouth/z.npy"), ("Saved/corner_river.npz", "Saved/mouth/river.npz"), ("Saved/corner_zones.npz", "Saved/mouth/zones.npz"), ('os.makedirs("Saved/corner", exist_ok=True)', "JOIN"), ("Saved/corner/", "Saved/mouth/"),
                 ('Image.fromarray(a, "RGBA")', 'Image.fromarray(turned(a), "RGBA")')):
    assert was in code, was
    code = code.replace(was, now)
code = code.replace("JOIN", '''over = step(60, 6, EDGE - xx + 7 * n8 + 9 * n20)                                             # share of the valley's surface
for i in range(11): cover[i] += (side[:, i][:, None] - cover[i]) * over
flowers = flowers + (side[:, 11][:, None] - flowers) * over
crack = crack + (0.5 - crack) * step(3, 0, EDGE - xx); vary = vary + (side[:, 15][:, None] - vary) * over; damp = damp + (np.maximum(damp, side[:, 14][:, None]) - damp) * over''')


def turned(a):
    """As the land lies in the level: north up, west left. The last rows and columns fill the picture up to 1024."""
    n = 2 * H + 1
    return np.pad(a[:n, :EDGE + H + 1][::-1, ::-1], ((0, 1024 - n), (0, 1024 - EDGE - H - 1), (0, 0)), "edge").copy()


exec(compile(code, "cover.py", "exec"), dict(__name__="cover", side=side, EDGE=EDGE, turned=turned))
