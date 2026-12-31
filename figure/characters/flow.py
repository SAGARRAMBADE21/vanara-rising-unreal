"""Finds the direction of the painted strands in the hair pictures. python flow.py braid01 short02 ... -> sources/characters/flow_<name>.npy"""
import os, sys, numpy as np
from pathlib import Path
from PIL import Image
from scipy.ndimage import gaussian_filter, sobel
D = Path(os.environ["APPDATA"]) / "Blender Foundation/Blender/5.3/extensions/.user/blender_org/mpfb/data/hair"
O = Path(__file__).resolve().parents[3] / "sources" / "characters"; O.mkdir(exist_ok=True)
for n in sys.argv[1:]:
    p = max((D / n).glob("*.png"), key=lambda q: q.stat().st_size)
    a = np.asarray(Image.open(p).convert("L").resize((1024, 1024)), float) / 255; a = np.log(a + .02); a = gaussian_filter(a, .8)
    gx, gy = sobel(a, 1), sobel(a, 0); s = 9
    xx, yy, xy = gaussian_filter(gx * gx, s), gaussian_filter(gy * gy, s), gaussian_filter(gx * gy, s)
    t = .5 * np.arctan2(2 * xy, xx - yy) + np.pi / 2                      # along the lines
    np.save(O / f"flow_{n}.npy", np.stack([np.cos(t), np.sin(t)], 2).astype(np.float32)); print(n, p.name)
