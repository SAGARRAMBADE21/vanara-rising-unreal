"""Night sky, step 1: draws the pictures the sky needs, nothing is downloaded: the moon with its seas and craters, the Milky Way, and cloudy noise for the northern lights.
python sky/pictures.py -> Saved/sky/moon.png, milkyway.png, noise.png"""
import numpy as np
from PIL import Image
from scipy import ndimage as nd

rng = np.random.default_rng(4)
step = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))


class Noise3:
    """Soft noise in space, so that it fits round a ball without a seam."""
    def __init__(self, seed): self.g = np.random.default_rng(seed).standard_normal((32, 32, 32)).astype(np.float32)
    def __call__(self, p, scale): return nd.map_coordinates(self.g, (p * scale) % 32, order=1, mode="grid-wrap")
    def sum(self, p, scale, layers=6, fade=.55): return sum(fade ** i * self(p + i * 3.7, scale * 2 ** i) for i in range(layers)) / sum(fade ** (2 * i) for i in range(layers)) ** .5


# --- the moon: a ball seen from the front. Red: brightness of the ground, green and blue: slope to the right and up, alpha: the disc
N = 1024
y, x = np.mgrid[0:N, 0:N].astype(np.float32); x, y = (x + .5) / N * 2.08 - 1.04, 1.04 - (y + .5) / N * 2.08; r2 = x * x + y * y
z = np.sqrt(np.clip(1 - r2, 0, 1)); p = np.stack([x, y, z]); n1, n2 = Noise3(1), Noise3(2)
seas = np.zeros((N, N), np.float32)                                          # dark plains of lava, mostly in the upper left as on the real moon
for cx, cy, s in ((-.42, .38, .34), (-.55, .02, .36), (.10, .42, .20), (.30, .30, .22), (.48, .10, .20), (.62, .33, .11), (-.22, -.32, .20), (-.45, -.38, .15), (.42, -.12, .13), (-.05, .62, .10)):
    c = np.array([cx, cy, np.sqrt(1 - cx * cx - cy * cy)]); d = np.arccos(np.clip(np.tensordot(c, p, 1), -1, 1)); seas = np.maximum(seas, step(s * 1.18, s * .62, d + .10 * n1.sum(p, 7)) * (.75 + .25 * np.random.default_rng(int(s * 1000)).random()))
bright = .74 + .055 * n1.sum(p, 3) + .035 * n2.sum(p, 16, 5) - (.19 + .05 * n2.sum(p, 6)) * seas * (.85 + .15 * n1.sum(p, 12)); high = .010 * n2.sum(p, 10, 6, .6) * (1 - .7 * seas)
count = 0
for size, many in ((.085, 9), (.05, 34), (.028, 150), (.015, 620), (.008, 2300)):
    for _ in range(many):
        v = rng.standard_normal(3); v /= np.linalg.norm(v); v[2] = abs(v[2]); s = size * rng.uniform(.65, 1.35)
        i, j = (1.04 - v[1]) / 2.08 * N, (v[0] + 1.04) / 2.08 * N; w = int(s * 2.6 / 2.08 * N) + 3; a = slice(max(0, int(i) - w), int(i) + w), slice(max(0, int(j) - w), int(j) + w)
        if bright[a].size == 0 or rng.random() < .75 * seas[min(N - 1, int(i)), min(N - 1, int(j))]: continue
        q = np.linalg.norm(p[(slice(None), *a)] - v[:, None, None], axis=0) / s * (1 + .05 * n1(p[(slice(None), *a)], 40)); deep = s * .20
        high[a] += deep * (np.where(q < 1, q * q - 1, 0) + 1.25 * np.exp(-((q - 1) / .16) ** 2) * .55 + .3 * np.exp(-((q - 1.25) / .35) ** 2) * (q > 1)); bright[a] += .05 * np.exp(-((q - 1) / .22) ** 2) - .03 * (q < .8); count += 1
for cx, cy, s, rays in ((-.12, -.72, .036, 1.0), (-.33, .16, .034, .55), (-.62, .14, .020, .5), (.55, -.42, .022, .4)):                      # young craters throw bright rays over the land
    v = np.array([cx, cy, np.sqrt(1 - cx * cx - cy * cy)]); q = np.linalg.norm(p - v[:, None, None], axis=0); a = np.arctan2(y - cy, x - cx)
    streak = sum(np.cos(a * k + f) for k, f in zip((5, 9, 14, 23), rng.uniform(0, 6, 4))) / 4 + .35 * n2(p, 9)
    bright += rays * .17 * step(.12, .75, streak) * np.exp(-q / .38) * (q > s) + rays * .16 * np.exp(-(q / (s * 1.8)) ** 2); high += -s * .16 * (q < s) * (1 - (q / s) ** 2) + s * .11 * np.exp(-((q / s - 1) / .16) ** 2)
gy, gx = np.gradient(nd.gaussian_filter(high, .8)); k = 170
disc = np.clip((1 - np.sqrt(r2)) * N / 2.08 / 1.5 + .5, 0, 1)
out = np.stack([np.clip(bright, .05, 1), np.clip(.5 + gx * k / 2, 0, 1), np.clip(.5 - gy * k / 2, 0, 1), disc], -1); Image.fromarray((out * 255 + .5).astype(np.uint8), "RGBA").save("Saved/sky/moon.png")
sun = np.array([-.35, .30, .88]); nx, ny = x - gx * k * .5, y + gy * k * .5; light = np.clip((nx * sun[0] + ny * sun[1] + z * sun[2]) / np.sqrt(nx * nx + ny * ny + z * z + 1e-6), 0, 1) ** .7
Image.fromarray((np.clip(bright * light * disc, 0, 1) * 255).astype(np.uint8)).save("Saved/sky/moon_look.jpg"); print("craters", count)

# --- the Milky Way: a band round the sky, unrolled; the middle row is its plane, the middle column its bright core
W, HH = 2048, 512                                                             # 360 degrees by 90
lon, lat = np.meshgrid(np.linspace(-np.pi, np.pi, W, endpoint=False), np.linspace(np.pi / 4, -np.pi / 4, HH)); p = np.stack([np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)]).astype(np.float32)
n3, n4 = Noise3(3), Noise3(4); core = np.exp(-(lon / .75) ** 2); wide = .115 + .09 * core; bend = lat + .035 * n3.sum(p, 1.6, 3)
band = np.exp(-(bend / wide) ** 2) * (.45 + .75 * core) + .22 * np.exp(-(bend / (wide * 2.4)) ** 2); band *= np.clip(1 + .42 * n3.sum(p, 5, 7, .62), 0, 3)
dust = np.exp(-((bend + .02 * n4.sum(p, 3, 3)) / (.045 + .035 * core)) ** 2) * step(-.35, .9, n4.sum(p, 4.5, 7, .6) + .35 * core); fine = step(.4, 1.5, n4.sum(p, 9, 6, .6)) * np.exp(-(bend / (wide * 1.3)) ** 2)
glow = band * (1 - .88 * dust) * (1 - .45 * fine); warm = np.clip(.25 + .75 * core * np.exp(-(bend / .16) ** 2) + .25 * dust, 0, 1)
colour = np.stack([glow * (.72 + .33 * warm), glow * (.78 + .05 * warm), glow * (1.05 - .40 * warm)], -1)
red = step(1.5, 2.4, n3.sum(p + 9, 8, 4)) * np.exp(-(bend / .07) ** 2); colour += red[..., None] * np.array([.30, .05, .13])      # glowing clouds of gas
colour *= step(np.pi / 4, .52, abs(lat))[..., None]; colour = 1 - np.exp(-colour * .85); Image.fromarray((np.clip(colour, 0, 1) * 255 + .5).astype(np.uint8)).save("Saved/sky/milkyway.png")

# --- noise that repeats without a seam: four different layers
M = 512; q = np.mgrid[0:M, 0:M] / M; layers = []
for seed, first in ((5, 4), (6, 4), (7, 8), (8, 3)):
    s = np.zeros((M, M), np.float32)
    for i in range(6): c = first * 2 ** i; g = np.random.default_rng(seed * 10 + i).standard_normal((c, c)).astype(np.float32); s += .55 ** i * nd.map_coordinates(g, q * c, order=3, mode="grid-wrap") if c <= M else 0
    layers.append(np.clip(.5 + s / s.std() / 5.2, 0, 1))
Image.fromarray((np.stack(layers, -1) * 255 + .5).astype(np.uint8), "RGBA").save("Saved/sky/noise.png")
a = Image.open("Saved/sky/moon_look.jpg").resize((512, 512)); s = Image.new("RGB", (1536, 900)); s.paste(a, (0, 0)); s.paste(Image.open("Saved/sky/noise.png").convert("RGB"), (512, 0)); s.paste(Image.open("Saved/sky/milkyway.png").resize((1536, 384)), (0, 514)); s.save("Saved/sky/look.jpg", quality=90)
