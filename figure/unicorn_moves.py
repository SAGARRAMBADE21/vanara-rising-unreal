"""The unicorn's movements: standing, walking, trotting, galloping (runs from outside, a few seconds).

    python figure/unicorn_moves.py            -> Saved/unicorn/moves.json, for figure/unicorn.py

The hooves follow drawn paths; every joint of the legs is computed from them. Speeds belong to the movements: at SPEED
the hooves stand still on the ground. Space as in figure/unicorn_shape.py, in centimetres."""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, str(Path(__file__).resolve().parent))
from unicorn_shape import JOINTS, LEGS, NAMES, PARENT, TALL, joints, step

HERE = Path(__file__).resolve().parents[1]
FPS = 30
at, end = (p * TALL for p in joints())
AT = {n: at[i] for i, n in enumerate(NAMES)}
turn = lambda x=0, y=0, z=0: R.from_euler("zyx", [z, y, x], degrees=True)            # x: forward points go up; y: its left goes down; z: turns to its left
wave = lambda t, phase=0, times=1: np.sin(2 * np.pi * (times * t + phase))

FLAT = {"hl": 4, "hr": -56, "fl": 45, "fr": 8}                                     # turn that sets a hoof of the sculpture flat on the ground
SOLE = {"h": turn(FLAT["hl"]).apply(end[NAMES.index("hoof_hl")] - AT["hoof_hl"]), "f": turn(FLAT["fr"]).apply(end[NAMES.index("hoof_fr")] - AT["hoof_fr"])}
GLIDE = {"h": 16.0, "f": 15.0}
TRACK = {"h": 13.0, "f": 11.0}                                                     # how far the hooves stand from the middle
UNDER = {"h": -62.0, "f": 62.0}                                                    # where they stand under the trunk

# duty: part of the time on the ground; reach: way of a hoof on the ground; order: when each hoof comes down
GAITS = {
    "Walk": dict(time=1.10, duty=.63, speed=140, order=dict(hl=0, fl=.25, hr=.5, fr=.75), lift=dict(h=12, f=16), hips=114, pitch=-8, bob=1.6, bob_times=2, sway=2.0, rock=.8, flex=1.0, neck=(12, 3), tail=(4, 5)),
    "Trot": dict(time=.70, duty=.42, speed=340, order=dict(hl=0, fr=0, hr=.5, fl=.5), lift=dict(h=20, f=28), hips=112, pitch=-8, bob=3.5, bob_times=2, sway=1.0, rock=1.0, flex=1.0, neck=(16, 1.5), tail=(18, 5)),
    "Gallop": dict(time=.50, duty=.23, speed=1100, order=dict(hl=0, hr=.12, fl=.36, fr=.50), lift=dict(h=34, f=36), hips=108, pitch=-7, bob=6.0, bob_times=1, sway=0, rock=6.0, flex=7.0, neck=(2, 7), tail=(48, 7))}
SPEED = {"Idle": 0} | {n: g["speed"] for n, g in GAITS.items()}


class Pose:
    """Places and turns of all bones; a turn is measured from the sculpture."""

    def __init__(self):
        self.at, self.turn = {"root": np.zeros(3)}, {"root": R.identity()}

    def set(self, bone, own=None, whole=None, place=None):
        up = NAMES[PARENT[NAMES.index(bone)]]
        self.at[bone] = self.at[up] + self.turn[up].apply(AT[bone] - AT[up]) if place is None else place
        self.turn[bone] = whole if whole is not None else self.turn[up] * (own or R.identity())

    def leg(self, name, sole, tip, swing):
        """sole: where the hoof stands or hangs; tip: its turn (0 flat, minus: heel up); swing: turn of the thigh or arm."""
        top, middle, low, hoof = LEGS[name]
        self.set(top, whole=self.turn[NAMES[PARENT[NAMES.index(top)]]] * swing)
        foot = turn(tip) * turn(FLAT[name])
        ankle = sole - turn(tip).apply(SOLE[name[0]] * [1 if name[1] == "l" else 1, 1, 1])
        start = self.at[top] + self.turn[top].apply(AT[middle] - AT[top])
        one, two = AT[low] - AT[middle], AT[hoof] - AT[low]
        a, b = np.linalg.norm(one), np.linalg.norm(two)
        d = ankle - start
        u = d / np.linalg.norm(d)
        glide = np.clip(np.linalg.norm(d) - (a + b) * .985, 0, GLIDE[name[0]])          # the shoulder blade glides with a long stride, the hip a little
        self.at[top] = self.at[top] + u * glide
        start = start + u * glide
        far = np.clip(np.linalg.norm(ankle - start), abs(a - b) * 1.08, (a + b) * .995)
        pole = np.array([0, -1.0 if name[0] == "h" else 1.0, 0])                     # the hock bends to the back, the knee to the front
        p = pole - u * (pole @ u)
        p /= np.linalg.norm(p)
        x = (a * a - b * b + far * far) / (2 * far)
        joint = start + u * x + p * np.sqrt(max(a * a - x * x, 0))
        tipp = start + u * far

        def onto(v, w):
            v, w = v / np.linalg.norm(v), w / np.linalg.norm(w)
            c = np.cross(v, w)
            s = np.linalg.norm(c)
            return R.from_rotvec(c / max(s, 1e-9) * np.arctan2(s, v @ w))
        self.set(middle, whole=onto(one, joint - start))
        self.set(low, whole=onto(two, tipp - joint))
        self.set(hoof, whole=foot)
        return np.linalg.norm(ankle - tipp)

    def tracks(self):
        rows = []
        for i, n in enumerate(NAMES):
            up = NAMES[PARENT[i]] if PARENT[i] >= 0 else None
            back = self.turn[up].inv() if up else R.identity()
            rows.append(np.r_[back.apply(self.at[n] - (self.at[up] if up else 0)), (back * self.turn[n]).as_quat()])
        return np.array(rows)


def trunk(pose, hips, pitch=0, roll=0, yaw=0, flex=0, neck=0, nod=0, look=0, tail=0, wag=0, t=0, loose=1.0, wind=0):
    """hips: place of the pelvis; flex: rounds the back; neck: turns it down (minus: up); tail: lifts it."""
    pose.set("pelvis", whole=turn(pitch - flex, roll, yaw), place=hips)
    for n in ("spine_01", "spine_02", "spine_03"):
        pose.set(n, turn(flex * 2 / 3, 0, -yaw * .5))
    pose.set("saddle", R.identity())
    for i, n in enumerate(("neck_01", "neck_02", "neck_03")):
        pose.set(n, turn(-pitch / 3 - neck / 3, 0, look / 4))
    pose.set("head", turn(neck * .55 + nod, 0, look / 4))
    for n, s in (("mane_l", 1), ("mane_r", -1)):
        pose.set(n, turn(-wind + 3 * loose * wave(t, .1), s * (4 * loose * (1 + wave(t, .25 if s > 0 else .4))), 0))
    for i in range(1, 6):
        lift = tail * (1.0 if i == 1 else -.12)
        pose.set(f"tail_0{i}", turn(-lift + loose * 2.2 * wave(t, -.12 * i), 0, wag * wave(t, -.13 * i)))


def gait(name):
    g = GAITS[name]
    frames = round(g["time"] * FPS)
    out, missed = [], 0
    for f in range(frames + 1):
        t = f / frames % 1.0
        pose = Pose()
        rock = g["rock"] * wave(t, .30 if name == "Gallop" else 0, g["bob_times"])
        hips = np.array([g["sway"] * wave(t, .05), AT["pelvis"][1], g["hips"] + 5 + g["bob"] * wave(t, -.05 if name == "Gallop" else .08, g["bob_times"])])
        neck, nod = g["neck"]
        trunk(pose, hips, g["pitch"] + rock, roll=1.5 * wave(t, .05) if g["bob_times"] == 2 else 0, yaw=g["sway"] * .8 * wave(t, .3), flex=g["flex"] * wave(t, .62) if name == "Gallop" else 0,
              neck=neck + nod * wave(t, .1, g["bob_times"]) + rock * .6, nod=-nod * .5 * wave(t, .1, g["bob_times"]), tail=g["tail"][0], wag=g["tail"][1], t=t,
              loose=dict(Walk=.5, Trot=1.0, Gallop=1.6)[name], wind=dict(Walk=0, Trot=8, Gallop=24)[name])
        reach = g["speed"] * g["duty"] * g["time"]
        for leg, start in g["order"].items():
            k, side = leg[0], 1 if leg[1] == "l" else -1
            s = (t - start) % 1.0
            middle = UNDER[k] + (6 if k == "h" else -4) * (name != "Walk")
            if s < g["duty"]:                                        # on the ground it goes back with the ground; at the end the heel comes up
                q = s / g["duty"]
                y, z, tip = middle + reach * (.5 - q), 0.0, -32 * step(q, .72, 1.0)
                z += 5.5 * step(q, .72, 1.0)
            else:                                                    # in the air it is folded and brought forward
                q = (s - g["duty"]) / (1 - g["duty"])
                y = middle + reach * (-.5 + step(q, -.06, .94))
                z = 5.5 * (1 - step(q, 0, .3)) + g["lift"][k] * np.sin(np.pi * np.clip(q, 0, 1) ** (.85 if k == "f" else .95)) ** 1.2
                fold = dict(Walk=52, Trot=70, Gallop=88)[name] * (1 if k == "f" else .8)
                tip = -32 * (1 - step(q, 0, .25)) - fold * np.sin(np.pi * np.clip(q * 1.12, 0, 1)) ** 1.1 + 8 * step(q, .8, 1.0) * (1 - step(q, .97, 1.0))
            off = (y - UNDER[k]) / 100
            swing = turn((26 if k == "h" else 20) * off + (6 if k == "h" else 8) + (10 * np.sin(np.pi * q) if s >= g["duty"] else 0) - g["pitch"] * .5)
            miss = pose.leg(leg, np.array([side * TRACK[k] * (1 if name != "Gallop" else .75), y, z]), tip, swing)
            missed = max(missed, miss if s < g["duty"] else 0)
        out.append(pose.tracks())
    return np.array(out), missed


def idle():
    """Stands and breathes, moves the head a little, sweeps the tail; six seconds."""
    frames = 6 * FPS
    out, missed = [], 0
    for f in range(frames + 1):
        t = f / frames % 1.0
        pose = Pose()
        hips = np.array([1.2 * wave(t), AT["pelvis"][1], 121 + .5 * wave(t, 0, 3)])
        trunk(pose, hips, -7 + .3 * wave(t, .1, 3), roll=.6 * wave(t), neck=20 + 5 * wave(t, .2), nod=3 * wave(t, .45), look=9 * wave(t, .6), tail=0, wag=6 * (1 + .6 * wave(t, .3)), t=t, loose=.35)
        for leg in LEGS:
            k, side = leg[0], 1 if leg[1] == "l" else -1
            y = UNDER[k] + dict(hl=-6, hr=7, fl=4, fr=-3)[leg]
            missed = max(missed, pose.leg(leg, np.array([side * TRACK[k], y, 0.0]), 0, turn((26 if k == "h" else 20) * (y - UNDER[k]) / 100 + (6 if k == "h" else 8) + 3.5)))
        out.append(pose.tracks())
    return np.array(out), missed


def make():
    moves = {"Idle": idle()} | {n: gait(n) for n in GAITS}
    for n, (tracks, missed) in moves.items():
        print(f"{n}: {len(tracks) - 1} frames, {SPEED[n] / 100:.1f} m/s, a hoof on the ground is at most {missed:.1f} cm away from its place")
    return {n: m[0] for n, m in moves.items()}


if __name__ == "__main__":
    moves = make()
    (HERE / "Saved/unicorn").mkdir(parents=True, exist_ok=True)
    (HERE / "Saved/unicorn/moves.json").write_text(json.dumps(dict(bones=NAMES, fps=FPS, speed=SPEED, moves={n: np.round(m, 5).tolist() for n, m in moves.items()})))
