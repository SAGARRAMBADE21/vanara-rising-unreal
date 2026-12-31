"""Small sculpting tools on point arrays: soft moves, muscle bellies, furrows."""
import numpy as np
from mh import normals, laplace


def step(x, a, b):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def bell(d, r):
    """1 at the middle, 0 from r on, smooth."""
    t = np.clip(1 - (d / r) ** 2, 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, k):
    """Soft maximum."""
    h = np.clip(0.5 + 0.5 * (a - b) / k, 0, 1)
    return b + (a - b) * h + k * h * (1 - h)


def curve(pts, n=48):
    """Even points on a smooth line through pts (any number of columns)."""
    p = np.asarray(pts, float)
    if len(p) == 2:
        t = np.linspace(0, 1, n)[:, None]
        return p[0] * (1 - t) + p[1] * t
    q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    m = max(n // (len(p) - 1), 6)
    for i in range(1, len(q) - 2):
        t = np.linspace(0, 1, m, endpoint=False)[:, None]
        a, b, c, d = q[i - 1], q[i], q[i + 1], q[i + 2]
        out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return np.vstack(out + [p[-1:]])


class Skin:
    """The surface being worked on. All pieces are made on the left (x > 0) and mirrored."""
    def __init__(self, v, f):
        self.v, self.f = v.copy(), f
        self.L = laplace(f, len(v))
        self.n = normals(self.v, f)
        self.refresh()

    def refresh(self, rounds=6):
        n = normals(self.v, self.f)
        self.n = n.copy()
        for _ in range(rounds):
            n = self.L @ n
        self.ns = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)

    def smooth(self, w=1.0, rounds=3, keep=True):
        for _ in range(rounds):
            d = self.L @ self.v - self.v
            self.v += d * 0.5 * (w if np.isscalar(w) else w[:, None])
            if keep:
                d = self.L @ self.v - self.v
                self.v -= d * 0.52 * (w if np.isscalar(w) else w[:, None])

    # --- distances to a line, seen along the surface normal
    def near(self, pts, wide, depth=0.05, facing=0.0):
        """For every point: sideways distance / width, place 0..1 along the line, and a mask."""
        p = np.asarray(pts, float)
        wide = np.broadcast_to(np.asarray(wide, float), len(p)) if np.ndim(wide) == 0 or len(np.atleast_1d(wide)) == len(p) else np.interp(np.linspace(0, 1, len(p)), np.linspace(0, 1, len(wide)), wide)
        c = curve(np.c_[p, wide], 40)
        lo, hi = c[:, :3].min(0) - wide.max() - depth, c[:, :3].max(0) + wide.max() + depth
        idx = np.where(((self.v > lo) & (self.v < hi)).all(1))[0]
        s = np.full(len(self.v), 9.0); u = np.zeros(len(self.v)); 
        if not len(idx):
            return s, u
        x, n = self.v[idx], self.ns[idx]
        best = np.full(len(idx), 1e9); bu = np.zeros(len(idx)); bw = np.ones(len(idx))
        for i in range(len(c) - 1):
            a, b = c[i, :3], c[i + 1, :3]
            ab = b - a
            t = np.clip(((x - a) @ ab) / max(ab @ ab, 1e-12), 0, 1)
            d = x - a - t[:, None] * ab
            h = (d * n).sum(1)
            q = np.sqrt(np.maximum((d * d).sum(1) - h * h, 0))
            q = np.where(np.abs(h) > depth, 9.0, q)
            w = c[i, 3] + (c[i + 1, 3] - c[i, 3]) * t
            r = q / w
            m = r < best
            best[m] = r[m]; bu[m] = (i + t[m]) / (len(c) - 1); bw[m] = w[m]
        s[idx], u[idx] = best, bu
        return s, u

    def belly(self, pts, wide, high, edge=0.35, ends=0.18, depth=0.05, where=None):
        """Height field of one muscle: flat dome across, tapering at both ends. high: number or list along the line."""
        out = 0
        for m in (1, -1):
            s, u = self.near(np.asarray(pts, float) * [m, 1, 1], wide, depth)
            dome = np.clip(1 - s ** 2, 0, 1) ** 0.5
            soft = step(1 - s, 0, edge)
            h = np.interp(u, np.linspace(0, 1, len(np.atleast_1d(high))), np.atleast_1d(high)) if np.ndim(high) else high
            tap = step(u, 0, ends) * step(1 - u, 0, ends) if ends > 0 else 1
            out = np.maximum(out, h * (0.55 * dome + 0.45) * soft * tap)
        return out if where is None else out * where

    def furrow(self, pts, wide, deep, ends=0.15, depth=0.05, both=True):
        out = 0
        for m in ((1, -1) if both else (1,)):
            s, u = self.near(np.asarray(pts, float) * [m, 1, 1], wide, depth)
            tap = step(u, 0, ends) * step(1 - u, 0, ends) if ends > 0 else 1
            out = np.maximum(out, np.exp(-(s * 1.6) ** 2) * (s < 2.2) * tap * deep)
        return -out

    def raise_(self, h, smooth=0):
        for _ in range(smooth):
            h = 0.5 * h + 0.5 * (self.L @ h)
        self.v += self.ns * h[:, None]

    def push(self, at, r, by, both=True, only=None):
        """Soft move of everything within r (number or three radii) of a point."""
        for m in ((1, -1) if both else (1,)):
            c = np.asarray(at, float) * [m, 1, 1]
            d = np.linalg.norm((self.v - c) / np.asarray(r, float), axis=1)
            w = bell(d, 1.0)
            if only is not None: w = w * only
            self.v += w[:, None] * np.asarray(by, float) * [m, 1, 1]

    def swell(self, at, r, by, both=True, only=None):
        for m in ((1, -1) if both else (1,)):
            c = np.asarray(at, float) * [m, 1, 1]
            d = np.linalg.norm((self.v - c) / np.asarray(r, float), axis=1)
            w = bell(d, 1.0)
            if only is not None: w = w * only
            self.v += self.ns * (w * by)[:, None]


def tilaka(p):
    """The painted mark on the forehead, p in metres: share of white paste and of red, with a hand-painted edge."""
    x, y, z = np.asarray(p).T * 1000
    rough = 0.55 * np.sin(z * 1.9 + 3 * np.sin(x * .7)) * np.sin(x * 1.3 + z * .45) + 0.35 * np.sin(z * 4.7 + x * 3.1)
    xc = np.where(z > 1972, 10.8 + (z - 1972) * 0.050, 0)
    leg = np.abs(np.abs(x) - xc) - 3.1 + 0.6 * step(z, 1995, 2030)
    bow = np.abs(np.hypot(np.abs(x), (z - 1972) * .92) - 10.8) - 3.3
    d_ = np.where(z > 1972, leg, bow) + rough
    white = (1 - step(d_, -.6, .7)) * (1 - step(z + rough * 2, 2026, 2030)) * (y < -195) * (z > 1954)
    u = np.clip((z - 1968) / 50, 0, 1)
    red = (1 - step(np.abs(x) - 2.9 * np.sin(np.pi * np.clip(u * .82 + .16, 0, 1)) ** .7 + rough * .7, -.5, .6)) * (z > 1968) * (z < 2018) * (y < -195)
    return white, red
