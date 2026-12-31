"""Step 9: colour, wetness and texture coordinates of the skin, point by point. python skin.py -> cache/skin.npz + textures/detail.png"""
from mh import *
from tools import *
from PIL import Image
from scipy.ndimage import gaussian_filter

d = np.load(CACHE / "body.npz")
v, f, n, w, names = d["v"].astype(float), d["f"], d["n"].astype(float), d["w"], list(d["names"])
grp = lambda *a: w[:, [i for i, q in enumerate(names) if q.startswith(a)]].sum(1)
HEAD = grp("head", "jaw", "eye", "levator", "oculi", "orbicularis", "oris", "risorius", "special", "temporalis"); HAND = grp("wrist", "metacarpal", "finger"); FING = grp("finger"); FOOT = grp("foot", "toe"); TAIL = grp("tail")
x, y, z = (v * 1000).T; ax = np.abs(x); L = laplace(f, len(v)); E, R = d["eye"], float(d["eyer"])
srgb = lambda r, g, b: (np.array([r, g, b]) / 255.) ** 2.2
rng = np.random.default_rng(4)


def noise(k):
    q = rng.normal(0, 1, len(v))
    for _ in range(k): q = L @ q
    return q / q.std()


def hollow(k):
    """Above 0 in hollows, below 0 on ridges, seen over k steps."""
    q = v
    for _ in range(k): q = L @ q
    h = ((q - v) * n).sum(1); return h / h.std()


n1, n2, n3 = noise(3), noise(25), noise(140)
c = np.tile(srgb(172, 116, 70), (len(v), 1))
to = lambda col, k: c * (1 - np.clip(k, 0, 1)[:, None]) + np.asarray(col) * np.clip(k, 0, 1)[:, None]
c = to(srgb(150, 92, 52), .5 * step(n3, -.3, 1.5)); c = to(srgb(190, 134, 82), .5 * step(-n3, 0, 1.6))
head = step(HEAD, .3, .8)
ell = lambda a, r: np.sqrt(((ax - a[0]) / r[0]) ** 2 + ((y - a[1]) / r[1]) ** 2 + ((z - a[2]) / r[2]) ** 2)
muz = (1 - step(ell((0, -268, 1874), (55, 66, 37)), .75, 1.25)) * head
mid = (1 - step(np.minimum(ell((0, -258, 1928), (33, 50, 36)), ell((E[0] * 1000, -238, 1953), (27, 40, 17))), .7, 1.3)) * head
c = to(srgb(176, 112, 82), .75 * np.maximum(muz, mid))                         # bare face: a little pinker
c = to(srgb(198, 104, 80), .32 * head * np.exp(-((ax - 34) / 16) ** 2 - ((z - 1915) / 14) ** 2))
eyer = np.minimum(np.linalg.norm(v - E, axis=1), np.linalg.norm(v - E * [-1, 1, 1], axis=1)) - R
c = to(srgb(112, 64, 46), .55 * head * (1 - step(eyer, .001, .010)))           # darker lids
c = to(srgb(196, 106, 90), .9 * head * (1 - step(eyer, .0004, .0013)))         # moist red edge
lip = head * np.exp(-(((z - 1865.5 - .0035 * ax ** 2 * .2) / 6.2) ** 2) ** 1.4) * (1 - step(ax, 28, 39)) * step(-y, 252, 266)
c = to(srgb(134, 68, 56), .72 * lip)
nos = head * (1 - step(ell((11, -262, 1909), (9, 14, 6)), .5, 1.2)) * step(-n[:, 2], 0, .5); c = to(srgb(70, 32, 24), .7 * nos)
c = to(srgb(186, 100, 72), .35 * step(FING, .3, .8) * step(n1 * .2 + hollow(12) * -.4, 0, .6))
hc = hollow(3); hw = hollow(22)
c *= np.exp(-.13 * np.clip(hc, -1.5, 3) - .10 * np.clip(hw, -1.5, 3))[:, None]
c *= np.exp(n1 * .025 + n2 * .05)[:, None]
fr = np.clip(noise(2) - 2.6, 0, 1) * (1 - muz); c = to(srgb(84, 46, 28), .5 * fr)   # few freckles
wh, red = tilaka(v); wh = wh * head; red = red * head
c = to(srgb(232, 222, 204), .94 * wh); c = to(srgb(168, 20, 12), .95 * red)
wet = head * (1 - step(eyer, .0003, .0016))
rough = .50 + .05 * n2 * .5 - .10 * muz * (hc < 1) - .12 * lip + .25 * np.maximum(wh, red)
rough = np.where(wet > .3, .12, np.clip(rough, .3, .85))
ft, nt = d["ft"].astype(int), len(d["vt"]); uv = d["vt"].astype(float)
for _ in range(3):
    S, ft2 = subdivide(ft, nt, smooth=False); uv = S @ uv; ft = ft2; nt = len(uv)
assert len(ft) == len(f)
np.savez(CACHE / "skin.npz", c=np.clip(c, 0, 1).astype(np.float32), rough=rough.astype(np.float32), paint=np.maximum(wh, red).astype(np.float32), uv=uv[ft].astype(np.float32),
         face=(head * (1 - np.maximum(wh, red))).astype(np.float32), fur=np.zeros(1))
# photographed skin as fine variation only: the picture divided by its own blur
a = np.asarray(Image.open(WORK / "textures/skins/mindfront_skin_male_african_middleage/skin_male_african_middleage.png").convert("RGB"), float) / 255
a = a ** 2.2; m = (a.sum(2) > .012).astype(float); s = 26
b = np.stack([gaussian_filter(a[..., i] * m, s) / np.maximum(gaussian_filter(m, s), 1e-3) for i in range(3)], 2)
q = np.where(m[..., None] > 0, a / np.maximum(b, .01), 1); q = np.clip(q, .35, 1.9) * .5
Image.fromarray((np.clip(q, 0, 1) * 255).astype(np.uint8)).save(WORK / "textures/detail.png")
print("skin done", c.mean(0))
