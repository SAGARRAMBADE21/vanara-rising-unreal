"""The test spot, step 2: which surface lies where (one point per metre), with the same surfaces as the valley (ground/cover.py).
python corner/cover.py -> Saved/corner/cover_a|b|c.tga, trace.tga, Saved/corner_zones.npz"""
import os
import numpy as np
from PIL import Image
from scipy import ndimage as nd

z = np.load("Saved/corner_z.npy"); N = len(z); r = np.load("Saved/corner_river.npz")
dist, half, level = r["dist"], r["half"], r["level"]
rng = np.random.default_rng(31)
CLIFF, LAYERED, MOSSY, HEIGHTS, FOREST, MEADOW, LEAVES, SHADE, PEBBLES, STONY, EARTH = range(11)


def noise(cell):
    n = nd.zoom(rng.standard_normal((N // cell + 5,) * 2).astype(np.float32), cell, order=3 if cell > 4 else 1)[:N, :N]
    return n / n.std()


def step(low, high, v):
    t = np.clip((v - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


slope_of = lambda a: np.degrees(np.arctan(np.hypot(*np.gradient(a)))).astype(np.float32)
river = dist < half + 4
wet = river & (z < level); shore = np.where(wet, 0, np.maximum(dist - half, 0)); above = z - level
slope, broad = slope_of(nd.gaussian_filter(z, 1.2)), slope_of(nd.gaussian_filter(z, 6))
n3, n8, n20, n60 = noise(3), noise(8), noise(20), noise(60)
s = slope + 2 * n3 + 2.5 * n8
near = np.sqrt(nd.gaussian_filter((slope > 32).astype(np.float32), 6))              # close to steep rock: rubble
cover = np.zeros((11, N, N), np.float32)


def lay(i, amount):
    amount = np.clip(amount, 0, 1); cover[:] *= 1 - amount; cover[i] += amount


lay(FOREST, np.ones((N, N), np.float32))
clearing = step(0.6, 1.0, n60 + 0.35 * n20 + 0.12 * n8) * (1 - step(8, 14, broad))
yy, xx = np.mgrid[-(N // 2):N // 2 + 1, -(N // 2):N // 2 + 1]                              # open banks get sun: thick grass instead of the forest's thin floor
bank = np.maximum(step(62, 36, np.hypot(xx, yy * 1.3)), step(22, 9, shore)) * (0.72 + 0.28 * step(-0.6, 0.4, n8 + 0.4 * n3))
dry = clearing * (1 - bank); clearing = np.maximum(clearing, bank)
lay(MEADOW, clearing); lay(LEAVES, dry * step(0.35, 0.75, n20 * 0.7 + n8 * 0.35))
lay(SHADE, step(0.2, 0.7, n20 * 0.6 + n8 * 0.4) * (1 - 0.85 * bank))
lay(EARTH, 0.3 * step(2.1, 2.7, n8 * 0.8 + n20 * 0.6 + n3 * 0.25) * (1 - bank))                          # little bare earth: it looked empty
lay(STONY, step(0.34, 0.60, near + 0.12 * n8 + 0.06 * n20 + 0.3 * step(20, 29, s)))
lay(MOSSY, np.maximum(step(25, 32, s), step(1.6, 2.1, n8 * 0.9 + n3 * 0.5) * step(8, 14, broad)))
lay(CLIFF, step(36, 43, s))
strip = 1.4 + 3.2 * step(0.2, 1.4, n20 + 0.4 * n8)                                       # gravel: narrow, uneven, never a wide blank beach
lay(PEBBLES, step(strip + 1.2, strip - 0.8, shore + 0.8 * n8 + 0.5 * n3) * step(1.3, 0.6, above) * (dist < half + 14))
cover[:, wet] = 0; cover[PEBBLES][wet] = 1
crack = np.clip(0.5 + (z - nd.gaussian_filter(z, 3)) / (0.5 + 0.03 * slope), 0, 1)
damp = np.where(wet, 1, step(0.75, 0.10, above + 0.12 * n3) * step(7, 2, shore) * (dist < half + 14))
vary = np.clip(0.5 + 0.13 * n60 + 0.10 * n20 + 0.05 * n8, 0, 1)
flowers = clearing * step(0.0, 1.0, n8 * 0.7 + n3 * 0.4) * (1 - cover[PEBBLES]) * ~wet
os.makedirs("Saved/corner", exist_ok=True)


def save(name, parts):
    a = np.zeros((1024, 1024, 4), np.uint8)
    for i, p in enumerate(parts): a[..., i] = np.pad((np.clip(p, 0, 1) * 255 + 0.5).astype(np.uint8), ((0, 1024 - N),) * 2, "edge")
    Image.fromarray(a, "RGBA").save(f"Saved/corner/{name}.tga")


save("cover_a", cover[0:4]); save("cover_b", cover[4:8]); save("cover_c", [*cover[8:11], flowers]); save("trace", (crack, 0 * crack, damp, vary))
np.savez("Saved/corner_zones.npz", cover=(cover * 255).astype(np.uint8), shore=shore.astype(np.float32), depth=np.where(river, level - z, -9).astype(np.float32), slope=slope, broad=broad, near=near.astype(np.float32))
c = slice(474, 535); print("share in the spot:", dict(zip("cliff layered mossy heights forest meadow leaves shade pebbles stony earth".split(), cover[:, c, c].mean((1, 2)).round(2))))
