"""The light that follows a blade or a claw, as a surface (runs from outside, a few seconds).

    python battle/trails.py    -> ../sources/warrior/trail_<name>.glb and Saved/warrior/trails.json; battle/bring.py brings them into Unreal

The path is the real one: the two ends of the blade in every picture of the movement (Saved/warrior/Princess.json), and eight places between
two pictures, draw a band. In the picture places, u is the time within the stroke (0 to 1) and v goes from the handle to the tip, so the material
can let the light run along the band. Uses figure/war_moves.py and figure/monster_moves.py."""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.interpolate import CubicSpline
from scipy.spatial.transform import Rotation as R

HERE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HERE / "figure")]
import monster_moves as mm
import war_moves as wm
from monster_shape import NAMES, PARENT
from war_arms import SOURCE, write

STROKES = {"SlashA": (.20, .58), "SlashB": (.18, .60), "SlashC": (.34, .62)}                # the part of each movement in which the blade cuts
CLAWS = {"Undead Sweep": ("hand_r", "fingers_r", (.34, .68), 1.25), "Ghoul Claw": ("hand_l", "fingers_l", (.20, .44), 1.5)}       # bone, next bone, time, how far beyond the fist
ACROSS = 10


def band(name, low, high, seconds):
    """low, high: both ends of the blade in every picture."""
    keep = np.r_[True, np.cumsum(np.linalg.norm(np.diff(high, axis=0), axis=1))[1:] > 0, True][:len(high)]
    low, high = low[keep], high[keep]
    n, v = len(high), np.linspace(0, 1, ACROSS + 1)
    p = low[:, None] * (1 - v[None, :, None]) + high[:, None] * v[None, :, None]
    u = np.linspace(0, 1, n)
    uv = np.stack(np.meshgrid(u, v, indexing="ij"), -1).reshape(-1, 2)
    i, j = np.meshgrid(np.arange(n - 1), np.arange(ACROSS), indexing="ij")
    a = (i * (ACROSS + 1) + j).ravel()
    faces = np.concatenate([np.stack([a, a + 1, a + ACROSS + 1], 1), np.stack([a + 1, a + ACROSS + 2, a + ACROSS + 1], 1)])
    normal = np.cross(np.gradient(p, axis=0), np.gradient(p, axis=1)).reshape(-1, 3)
    normal /= np.linalg.norm(normal, axis=1, keepdims=True) + 1e-9
    swap = [0, 2, 1]
    write(SOURCE / f"trail_{name}.glb", f"trail_{name}", p.reshape(-1, 3)[:, swap] / 100, normal[:, swap], uv, faces, None)
    return dict(start=round(seconds[0], 3), end=round(seconds[1], 3))


def main():
    told = {}
    f = wm.Fighter()
    held, edge = json.loads((HERE / "Saved/warrior/held.json").read_text())["sword"], json.loads((HERE / "Saved/warrior/arms.json").read_text())["sword"]
    made = {n: np.array(r) for n, r in json.loads((HERE / "Saved/warrior/Princess.json").read_text())["moves"].items() if n in STROKES}
    hand = f.no["hand_r"]
    up, right = np.array(held["up"]), np.array(held["right"])
    own = np.stack([right, up, np.cross(right, up)], 1)
    for name, (t0, t1) in STROKES.items():
        rows, ends = made[name], []
        for row in rows:
            at, turn = [None] * len(row), [None] * len(row)
            for i in f.order:
                q, u = R.from_quat(row[i, 3:]), f.parent[i]
                at[i], turn[i] = (row[i, :3], q) if u < 0 else (at[u] + turn[u].apply(row[i, :3]), turn[u] * q)
            ends.append([at[hand] + turn[hand].apply(np.array(held["place"]) + own @ np.array(e)) for e in edge])
        ends = CubicSpline(np.linspace(0, 1, len(rows)), np.array(ends))(np.linspace(t0, t1, round((t1 - t0) * (len(rows) - 1)) * 8 + 1))
        seconds = (len(rows) - 1) / wm.FPS
        told[name] = band(name, ends[:, 0] * .75 + ends[:, 1] * .25, ends[:, 1] * 1.03 - ends[:, 0] * .03, (t0 * seconds, t1 * seconds))
    for name, (a, b, (t0, t1), beyond) in CLAWS.items():
        who, move = name.split()
        rows = getattr(mm, who.lower())()[0][move][0]
        rows = rows[round(t0 * (len(rows) - 1)):round(t1 * (len(rows) - 1)) + 1]
        ends = []
        for row in rows:
            at, turn = [None] * len(NAMES), [None] * len(NAMES)
            for i, u in enumerate(PARENT):
                q = R.from_quat(row[i, 3:])
                at[i], turn[i] = (row[i, :3], q) if u < 0 else (at[u] + turn[u].apply(row[i, :3]), turn[u] * q)
            k, l = at[NAMES.index(a)], at[NAMES.index(b)]
            ends.append([k, l + (l - k) * beyond])
        fine = np.linspace(0, len(ends) - 1, (len(ends) - 1) * 8 + 1)
        ends = CubicSpline(np.arange(len(ends)), np.array(ends))(fine)
        long = (len(getattr(mm, who.lower())()[0][move][0]) - 1) / mm.FPS
        told[name.replace(" ", "")] = band(name.replace(" ", ""), ends[:, 0], ends[:, 1], (t0 * long, t1 * long))
    (HERE / "Saved/warrior/trails.json").write_text(json.dumps(told))
    print(told)


if __name__ == "__main__":
    main()
