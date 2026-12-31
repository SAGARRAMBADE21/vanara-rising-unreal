"""Step 6c: the pleated fall in front and the two ends of the sash, hung over the finished dhoti.
python falls_make.py -> cache/falls_start.npz"""
from mh import *
from tools import *
c, st = np.load(CACHE / "cloth.npz"), np.load(CACHE / "cloth_start.npz")
D = c["v"].astype(float); waist, hip = c["waist"], c["hip"]


def front_of(x, z, o):
    """How far the dhoti reaches along o at this height."""
    t = np.array([-o[1], o[0]])
    m = (np.abs(D[:, :2] @ t - x) < 0.055) & (np.abs(D[:, 2] - z) < 0.03)
    return (D[m][:, :2] @ o[:2]).max() if m.any() else np.nan


def strip(x0, z0, o, width, n, amp, length, nx, ny, flare, gap, seed):
    rng = np.random.default_rng(seed); t = np.array([-o[1], o[0], 0])
    a, b = np.linspace(-.5, .5, nx), np.linspace(0, 1, ny); X, Y = np.meshgrid(a, b)
    # pleats of unequal width that wander and open towards the hem
    k = np.r_[0, np.cumsum(rng.uniform(.55, 1.5, 2 * n))]; k = (k / k[-1] - .5)
    warp_ = X + 0.045 * np.sin(2.2 * Y * np.pi + seed) * Y + 0.03 * np.sin(9 * X + 5 * Y + seed) * Y
    ph = np.interp(warp_, k, np.arange(2 * n + 1) * np.pi)
    size = np.interp(warp_, np.linspace(-.5, .5, 2 * n + 1), rng.uniform(.55, 1.25, 2 * n + 1))
    fold = amp * (0.65 + 0.75 * Y) * np.sin(ph) * size + 0.35 * amp * np.sin(2.3 * ph + 6 * Y) * Y
    zz = z0 - b * length
    reach = np.array([front_of(x0, z, o) for z in zz]); ok = ~np.isnan(reach); reach = np.interp(np.arange(ny), np.arange(ny)[ok], reach[ok])
    r = np.maximum.accumulate(reach); r = np.convolve(np.pad(r, 6, "edge"), np.ones(13) / 13, "valid")
    side = x0 + X * width * (1 + (flare - 1) * Y ** .8) + 0.006 * np.sin(5 * Y + seed) * Y
    p = side[..., None] * t + (r[:, None] + gap + amp + fold)[..., None] * o + np.array([0, 0, 1.0]) * zz[:, None, None]
    p[..., 2] += 0.012 * np.sin(6 * X + seed) * Y
    i = np.arange(nx * ny).reshape(ny, nx)
    return p.reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)


F = np.array([0, -1.0, 0]); o = np.array([0.62, -0.785, 0]); o /= np.linalg.norm(o); t = np.array([-o[1], o[0], 0])
parts = [strip(0, 1.262, F, 0.120, 5, 0.014, 0.76, 90, 90, 1.75, 0.006, 4),
         strip(hip @ t + 0.012, 1.262, o, 0.056, 3, 0.011, 0.52, 40, 66, 1.9, 0.012, 2), strip(hip @ t + 0.050, 1.262, o, 0.050, 3, 0.010, 0.40, 40, 52, 1.9, 0.030, 3)]
V, Q, P, K, n0 = [], [], [], [], 0
for k, (v, f) in enumerate(parts):
    nx = (90, 40, 40)[k]
    pin = np.zeros(len(v)); pin[:3 * nx] = 1
    V.append(v); Q.append(f + n0); P.append(pin); K.append(np.full(len(v), min(k, 1))); n0 += len(v)
# what they fall on: the dhoti and the body
cv = np.vstack([D, st["cv"]]); cf = np.vstack([c["f"], st["cf"] + len(D)])
np.savez(CACHE / "falls_start.npz", v=np.vstack(V), f=np.vstack(Q), pin=np.concatenate(P), kind=np.concatenate(K), cv=cv, cf=cf, self=0, air=6)
print(n0)
