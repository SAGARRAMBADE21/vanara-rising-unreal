"""The movements of the two monsters (runs from outside, a few seconds): python figure/monster_moves.py -> Saved/monsters/<name>.json, for figure/monster.py

Ghoul: crouches and twitches, creeps, runs low over the ground, claws twice, screams. Undead: breathes, trudges, charges,
smashes down with both fists, sweeps with one arm, roars. Both are hit and fall. Every movement starts from the pose of the sculpture. The feet follow drawn paths,
hips and knees are computed. Centimetres, x to its left, y forward, z up; angles in degrees."""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, str(Path(__file__).resolve().parent))
from monster_shape import MONSTERS, NAMES, PARENT, joints, step

HERE = Path(__file__).resolve().parents[1]
FPS = 30
turn = lambda x=0, y=0, z=0: R.from_euler("zyx", [z, y, x], degrees=True)          # x: what points forward goes up; y: its left side goes down; z: turns to its left
wave = lambda t, phase=0.0, times=1: np.sin(2 * np.pi * (times * t + phase))


def path(*points):
    """A smooth course through (part of the time, value)."""
    a = np.array(points, "f8")
    return PchipInterpolator(a[:, 0], a[:, 1])


class Body:
    """Places and turns of all bones of one monster; a turn is measured from the sculpture."""

    def __init__(self, m):
        self.m, t = m, m["tall"]
        at, end = joints(m)
        self.rest = {n: at[i] * t for i, n in enumerate(NAMES)}
        self.end = {n: end[i] * t for i, n in enumerate(NAMES)}
        shift = np.array([*m["middle"], 0])
        self.flat = {}
        for s in "lr":                                                              # the turn that sets a foot of the sculpture flat and pointing forward
            heel, toe = (np.array(m["heel"][s]) - shift) * t, self.end[f"toes_{s}"]
            d = toe - heel
            yaw = np.degrees(np.arctan2(d[0], d[1]))
            tilt = np.degrees(np.arctan2(d[2] - (.012 - .025) * t, np.hypot(d[0], d[1])))
            self.flat[s] = turn(-tilt) * turn(z=yaw)
        self.start()

    def start(self):
        self.at, self.turn = {"root": np.zeros(3)}, {"root": R.identity()}

    def set(self, bone, own=None, whole=None, place=None):
        up = NAMES[PARENT[NAMES.index(bone)]]
        self.at[bone] = self.at[up] + self.turn[up].apply(self.rest[bone] - self.rest[up]) if place is None else np.asarray(place, "f8")
        self.turn[bone] = whole if whole is not None else self.turn[up] * (own if own is not None else R.identity())

    def leg(self, s, ground, tip=0.0, out=10.0, knee=.30):
        """ground: where the sole stands under the ankle; tip: its turn (minus: heel up); out: how far the toes point outwards."""
        side = 1 if s == "l" else -1
        foot = turn(z=-side * out) * turn(tip) * self.flat[s]
        ankle = self.rest[f"foot_{s}"]
        high = (turn() * self.flat[s]).apply(ankle - self.end[f"toes_{s}"])[2] + .010 * self.m["tall"]           # height of the ankle over a flat sole
        long = np.linalg.norm((self.end[f"toes_{s}"] - ankle)[:2]) * .62
        goal = np.asarray(ground, "f8") + [0, 0, high]
        if tip < 0:                                                                 # it rolls over the ball of the foot
            goal = goal + turn(z=-side * out).apply([0, long * (1 - np.cos(np.radians(tip))), -long * np.sin(np.radians(tip))])
        a, b = self.rest[f"shin_{s}"] - self.rest[f"thigh_{s}"], ankle - self.rest[f"shin_{s}"]
        up = NAMES[PARENT[NAMES.index(f"thigh_{s}")]]
        hip = self.at[up] + self.turn[up].apply(self.rest[f"thigh_{s}"] - self.rest[up])
        la, lb, d = np.linalg.norm(a), np.linalg.norm(b), goal - hip
        far = np.clip(np.linalg.norm(d), abs(la - lb) * 1.1, (la + lb) * .995)
        miss = np.linalg.norm(d) - far
        u = d / np.linalg.norm(d)
        pole = np.array([side * knee, 1.0, .1])
        p = pole - u * (pole @ u)
        p /= np.linalg.norm(p)
        x = (la * la - lb * lb + far * far) / (2 * far)
        joint = hip + u * x + p * np.sqrt(max(la * la - x * x, 0))

        def onto(v, v2, w, w2):                                                     # brings v onto w and keeps the knee looking the same way
            f = lambda q, q2: np.stack([q / np.linalg.norm(q), *(lambda c: (c, np.cross(q / np.linalg.norm(q), c)))(np.cross(q, q2) / (np.linalg.norm(np.cross(q, q2)) + 1e-9))], 1)
            return R.from_matrix(f(w, w2) @ f(v, v2).T)
        end = hip + u * far
        self.set(f"thigh_{s}", whole=onto(a, b, joint - hip, end - joint), place=hip)
        self.set(f"shin_{s}", whole=onto(b, -a, end - joint, hip - joint))
        self.set(f"foot_{s}", whole=foot)
        self.set(f"toes_{s}", turn(-tip * .8) if tip < 0 else None)
        return max(miss, 0)

    def arm(self, s, lift=0, spread=0, twist=0, bend=0, wrist=0, fist=0):
        """lift: the whole arm forward and up; spread: away from the body; bend: the elbow; fist: the fingers."""
        side = 1 if s == "l" else -1
        self.set(f"arm_{s}", turn(lift, -side * spread, side * twist))
        self.set(f"forearm_{s}", turn(bend))
        self.set(f"hand_{s}", turn(wrist))
        self.set(f"fingers_{s}", turn(-fist))

    def cloth(self, swing=0, side=0, legs=0):
        """The flaps hang down whatever the hips do, swing behind the movement, and the front one gives way to the knees."""
        hips = self.turn["pelvis"]
        level = hips.inv()
        for n, back in (("front", 0), ("back", 1)):
            self.set(f"{n}_01", level * turn(swing * (.8 if back else .55) * (-1 if back else 1) + (0 if back else legs), side * .6))
            for k in (2, 3):
                self.set(f"{n}_0{k}", turn(swing * .35 * (-1 if back else 1) - (0 if back else legs * .35), side * .5))

    def chains(self, t, loose):
        for s, f in (("l", 0), ("r", .4)):
            self.set(f"chain_{s}1", self.turn[f"hand_{s}"].inv() * turn(loose * wave(t, f), loose * .7 * wave(t, f + .2)))
            self.set(f"chain_{s}2", turn(loose * .8 * wave(t, f - .15), loose * .5 * wave(t, f)))

    def tracks(self):
        rows = []
        for i, n in enumerate(NAMES):
            up = NAMES[PARENT[i]] if PARENT[i] >= 0 else None
            back = self.turn[up].inv() if up else R.identity()
            rows.append(np.r_[back.apply(self.at[n] - (self.at[up] if up else 0)), (back * self.turn[n]).as_quat()])
        return np.array(rows)


def trunk(b, hips, lean=0, roll=0, yaw=0, chest=0, twist=0, neck=0, nod=0, look=0, tilt=0, jaw=0):
    """lean: forward; chest: bends the back further forward; twist: turns the shoulders; neck, nod: up; jaw: opens."""
    b.set("pelvis", whole=turn(-lean, roll, yaw), place=hips)
    for n in ("spine_01", "spine_02", "spine_03"):
        b.set(n, turn(-chest / 3, -roll * .45, (twist - yaw) / 3))
    b.set("neck", turn(neck * .5 + (lean + chest) * .35, 0, -twist * .4 + look * .5))
    b.set("head", turn(neck * .5 + nod + (lean + chest) * .35, tilt, -twist * .4 + look * .5))
    b.set("jaw", turn(-jaw))


def gait(b, g):
    frames, out, worst = round(g["time"] * FPS), [], 0
    t_, mid = b.m["tall"], b.rest["pelvis"]
    for f in range(frames + 1):
        t = f / frames % 1.0
        b.start()
        reach, s2 = g["speed"] * g["duty"] * g["time"], g.get("limp", 0)
        hips = np.array([g["sway"] * wave(t, .22), mid[1], g["hips"] * t_ + g["bob"] * wave(t, g["bob_at"], 2) + s2 * wave(t, .1)])
        trunk(b, hips, g["lean"] + g["nod"] * .4 * wave(t, .1, 2), roll=g["roll"] * wave(t, .22), yaw=-g["yaw"] * wave(t, .0), chest=g["chest"] + g["nod"] * wave(t, .05, 2), twist=g["yaw"] * 1.3 * wave(t, .0),
              neck=g["neck"], nod=-g["nod"] * wave(t, .12, 2), tilt=g.get("tilt", 0) * wave(t, .3), jaw=g["jaw"] + 3 * wave(t, .2, 2))
        knees = 0
        for s, start in (("l", 0.0), ("r", .5)):
            side, q = (1 if s == "l" else -1), (t - start) % 1.0
            if q < g["duty"]:
                k = q / g["duty"]
                y, z, tip = reach * (.5 - k), 0.0, 14 * (1 - step(k, 0, .14)) - g["push"] * step(k, .68, 1.0)
            else:
                k = (q - g["duty"]) / (1 - g["duty"])
                y, z = reach * (-.5 + step(k, -.05, .96)), g["lift"] * np.sin(np.pi * np.clip(k, 0, 1) ** .85) ** 1.15
                tip = -g["push"] * (1 - step(k, 0, .55)) + 14 * step(k, .6, 1.0)
            miss = b.leg(s, [side * g["track"], mid[1] + g["ahead"] + y, z], tip, g["out"])
            worst = max(worst, miss if q < g["duty"] else 0)
            knees = max(knees, b.turn[f"thigh_{s}"].apply([0, 1, 0])[2])
        for s, phase in (("l", .5), ("r", .0)):
            a = g["arms"][s]
            w = wave(t, phase + .25)
            b.arm(s, a[0] + g["swing"] * w, a[1], bend=a[2] + g["swing"] * .55 * max(w, -.3), wrist=5 * wave(t, phase + .1), fist=a[3] + 5 * wave(t, phase, 2))
        b.cloth(g["cloth"] + 5 * wave(t, .1, 2), 4 * wave(t, .22), legs=g["knee_cloth"] * (1 + .4 * wave(t, .0, 2)))
        b.chains(t, g["loose"])
        out.append(b.tracks())
    return np.array(out), worst


def stand(b, feet, knee=.3, out=12):
    """Both feet stay where they are; feet: for each side (to the side, forward)."""
    return max(b.leg(s, [(1 if s == "l" else -1) * feet[s][0], b.rest["pelvis"][1] + feet[s][1], 0.0], 0, out, knee) for s in "lr")


def act(b, seconds, pose):
    frames, out, worst = round(seconds * FPS), [], 0
    for f in range(frames + 1):
        b.start()
        worst = max(worst, pose(f / frames))
        out.append(b.tracks())
    return np.array(out), worst


def hurt(b, feet, high, knee, out):
    """A blow throws the trunk back and round, then it catches itself."""
    hit = path((0, 0), (.22, 1), (.45, .7), (1, 0))

    def pose(t):
        u = float(hit(t))
        trunk(b, b.rest["pelvis"] * [1, 1, 0] + [0, -.05 * b.m["tall"] * u, (high - .02 * u) * b.m["tall"]], lean=-9 * u, roll=5 * u, chest=-16 * u, twist=20 * u, neck=-6 * u, look=12 * u, tilt=10 * u, jaw=2 + 14 * u)
        miss = stand(b, feet, knee, out)
        b.arm("l", -12 * u, 22 * u, bend=18 * u, fist=-12 * u)
        b.arm("r", 16 * u, 16 * u, bend=24 * u, fist=-12 * u)
        b.cloth(6 * u)
        b.chains(t * 2, 18 * u)
        return miss
    return act(b, .5, pose)


def fall(b, feet, high, knee, seconds, flat, far):
    """Its knees give way, it kneels, tips over and lies on its front. flat: how high the hips lie then; far: how far they get forward."""
    tall = b.m["tall"]
    sink, tip, front = path((0, high), (.10, high + .01), (.36, .30), (.44, .285), (.70, flat + .01), (.76, flat + .022), (.83, flat), (1, flat)), path((0, 0), (.10, -14), (.36, 8), (.46, 14), (.70, 84), (.76, 79), (.83, 85), (1, 85)), path((0, 0), (.36, .02), (.46, .05), (.70, far), (1, far))

    def pose(t):
        down, over = step(t, .10, .38), step(t, .44, .72)
        trunk(b, b.rest["pelvis"] * [1, 1, 0] + [0, float(front(t)) * tall, float(sink(t)) * tall], lean=float(tip(t)), roll=6 * over, chest=-10 * step(t, 0, .1) * (1 - down) + 22 * down * (1 - over) - 26 * over, neck=-24 * down * (1 - over) + 10 * over, look=38 * over, jaw=4 + 20 * (1 - over) * step(t, 0, .1) + 8 * over)
        miss = 0
        for s in "lr":
            side = 1 if s == "l" else -1
            y = feet[s][1] * (1 - down) - .16 * tall * down * (1 - over) + (float(front(t)) - .60) * tall * over             # lying: legs stretched
            b.leg(s, [side * feet[s][0] * (1 - .25 * down), b.rest["pelvis"][1] + y, -.075 * tall * over], -58 * down - 98 * over, 10, knee)                  # the feet lie on their backs
        b.arm("l", 10 * down * (1 - over) + 58 * over, 52 * over, bend=14 * down - 22 * over, fist=-10 * down)
        b.arm("r", 6 * down * (1 - over) + 46 * over, 50 * over, bend=10 * down + 12 * over, fist=-10 * down)
        b.cloth(-60 * over, legs=40 * down * (1 - over))
        b.chains(t * 2, 26 * np.sin(np.pi * np.clip(t / .85, 0, 1)))
        return miss
    return act(b, seconds, pose)


def ghoul():
    b = Body(MONSTERS["Ghoul"])
    t_, mid = 168.0, b.rest["pelvis"]
    feet = dict(l=(24, 20), r=(26, -24))
    pose = dict(arms=dict(l=(0, 0, 0, 0), r=(0, 0, 0, 0)))
    creep = dict(time=1.25, duty=.62, speed=125, hips=.535, sway=3.5, bob=2.0, bob_at=.10, lean=6, roll=4, yaw=9, chest=4, nod=4, neck=8, tilt=5, jaw=0, track=15, ahead=8, lift=15, push=38, out=14, swing=17,
                 arms=dict(l=(-18, -6, 0, 0), r=(6, 2, 8, 0)), cloth=5, knee_cloth=18, loose=9)
    run = dict(time=.60, duty=.34, speed=520, hips=.545, sway=2.0, bob=5.0, bob_at=.30, lean=20, roll=4, yaw=15, chest=8, nod=5, neck=20, tilt=3, jaw=6, track=9, ahead=2, lift=34, push=55, out=8, swing=46,
               arms=dict(l=(-10, -4, 12, 10), r=(22, 4, 22, 10)), cloth=26, knee_cloth=34, loose=24)

    def idle(t):
        twitch = np.exp(-((t - .62) / .022) ** 2) - .8 * np.exp(-((t - .67) / .018) ** 2)
        trunk(b, [mid[0] + 2.5 * wave(t), mid[1] + 1.2 * wave(t, .2), .545 * t_ + 1.3 * wave(t, 0, 2)], lean=2, roll=2 * wave(t), yaw=3 * wave(t, .1), chest=2.5 * wave(t, .05, 2), twist=6 * wave(t, .12),
              neck=3 * wave(t, .3), nod=2 * wave(t, .1, 2), look=14 * wave(t, .40) + 9 * twitch, tilt=7 * wave(t, .55) + 14 * twitch, jaw=3 + 3 * wave(t, .2, 2))
        miss = stand(b, feet)
        b.arm("l", 4 * wave(t, .2), 3 * wave(t, .1), bend=5 * wave(t, .3), wrist=5 * wave(t, .15, 2), fist=9 * wave(t, .0, 3))
        b.arm("r", 3 * wave(t, .5), 3 * wave(t, .3), bend=4 * wave(t, .6), wrist=5 * wave(t, .45, 2), fist=9 * wave(t, .4, 3))
        b.cloth(2 * wave(t, .1), 2 * wave(t))
        b.chains(t, 4)
        return miss

    # two blows: the left claw from above, then the right one from the side
    turnc, leanc = path((0, 0), (.18, 30), (.34, -32), (.50, -26), (.68, 34), (.84, 10), (1, 0)), path((0, 4), (.18, -6), (.34, 24), (.52, 12), (.68, 24), (1, 4))
    left = [path((0, 0), (.18, a), (.33, c), (.48, d), (1, 0)) for a, c, d in ((105, -12, 0), (22, -20, 0), (38, -6, 0), (-26, 22, 0))]
    right = [path((0, 0), (.34, a * .5), (.50, a), (.67, c), (.82, d), (1, 0)) for a, c, d in ((52, 62, 12), (58, -14, 0), (48, 10, 0), (-24, 24, 0))]
    forward = path((0, 0), (.18, -7), (.34, 17), (.52, 13), (.68, 22), (1, 0))

    def claw(t):
        trunk(b, [mid[0], mid[1] + float(forward(t)), (.545 - .035 * np.sin(np.pi * t)) * t_], lean=float(leanc(t)) * .5, chest=float(leanc(t)) * .7, yaw=float(turnc(t)) * .3, twist=float(turnc(t)), neck=10 * np.sin(np.pi * t), jaw=2 + 15 * np.sin(np.pi * t) ** 2)
        miss = stand(b, feet)
        v, w = [float(p(t)) for p in left], [float(p(t)) for p in right]
        b.arm("l", v[0], v[1], bend=v[2], wrist=v[2] * .3, fist=v[3])
        b.arm("r", w[0], w[1], bend=w[2], wrist=w[2] * .3, fist=w[3])
        b.cloth(float(leanc(t)) * .4, float(turnc(t)) * .15, legs=8 * np.sin(np.pi * t))
        b.chains(t * 2, 22 * np.sin(np.pi * t))
        return miss
    # it ducks, then thrusts its head at you: low, chest forward, arms bent back, claws open
    up, duck = path((0, 0), (.14, -.35), (.30, 1), (.76, 1), (1, 0)), path((0, 0), (.14, 1), (.30, .35), (.76, .45), (1, 0))

    def scream(t):
        u, d = float(up(t)), float(duck(t))
        shake = np.clip(u, 0, 1) ** 2
        trunk(b, [mid[0], mid[1] + 9 * u - 4 * d, (.545 - .055 * d) * t_], lean=10 * u + 8 * d, chest=4 * u + 12 * d, neck=22 * u - 10 * d + shake * 1.6 * wave(t, 0, 16), nod=6 * u, look=shake * 4 * wave(t, .2, 5), tilt=shake * 3 * wave(t, 0, 11), jaw=2 + 24 * max(u, 0))
        miss = stand(b, feet)
        shiver = shake * 2.5 * wave(t, .3, 13)
        b.arm("l", -34 * u + 10 * d, 20 * u - 8 * d, bend=34 * u + shiver, wrist=-22 * u, fist=-24 * u + 14 * d)
        b.arm("r", -30 * u + 12 * d, 24 * u - 6 * d, bend=46 * u + shiver, wrist=-22 * u, fist=-24 * u + 14 * d)
        b.cloth(8 * u + 4 * d, 0, legs=10 * d)
        b.chains(t * 3, 12 * shake)
        return miss
    return dict(Idle=act(b, 5.0, idle), Creep=gait(b, creep), Run=gait(b, run), Claw=act(b, 1.6, claw), Scream=act(b, 2.6, scream), Hurt=hurt(b, feet, .545, .3, 12), Death=fall(b, feet, .545, .3, 1.9, .085, .30)), dict(Idle=0, Creep=creep["speed"], Run=run["speed"], Claw=0, Scream=0, Hurt=0, Death=0)


def undead():
    b = Body(MONSTERS["Undead"])
    t_, mid = 238.0, b.rest["pelvis"]
    feet = dict(l=(36, -14), r=(36, 20))
    trudge = dict(time=1.70, duty=.66, speed=115, hips=.535, sway=8, bob=3.0, bob_at=.08, lean=5, roll=6, yaw=10, chest=4, nod=3, neck=2, tilt=3, jaw=2, track=27, ahead=6, lift=15, push=26, out=16, swing=13,
                  arms=dict(l=(0, 5, 4, 0), r=(0, 5, 4, 0)), cloth=3, knee_cloth=18, loose=9)
    charge = dict(time=.86, duty=.42, speed=390, hips=.525, sway=5, bob=7.0, bob_at=.28, lean=20, roll=6, yaw=16, chest=10, nod=5, neck=16, tilt=2, jaw=22, track=20, ahead=2, lift=34, push=44, out=12, swing=34,
                  arms=dict(l=(12, 10, 34, 0), r=(12, 10, 34, 0)), cloth=18, knee_cloth=32, loose=24)

    def idle(t):
        breath = wave(t, 0, 2)
        trunk(b, [mid[0] + 3.5 * wave(t), mid[1], .545 * t_ + 1.0 * breath], lean=1, roll=2.2 * wave(t), yaw=2 * wave(t, .1), chest=-3.5 * breath, twist=4 * wave(t, .15), neck=3 * breath, look=12 * wave(t, .45), tilt=3 * wave(t, .7), jaw=3 + 3 * wave(t, .1, 2))
        miss = stand(b, feet, .25, 16)
        for s, f in (("l", 0), ("r", .3)):
            b.arm(s, 2 * wave(t, f) - 2 * breath, 2.5 * breath + 2, bend=3 * wave(t, f + .2), fist=5 * wave(t, f, 2))
        b.cloth(1.5 * wave(t, .1), 2.5 * wave(t))
        b.chains(t, 3.5)
        return miss
    raise_, bend, low = path((0, 0), (.14, -8), (.42, 158), (.50, 160), (.62, 34), (.74, 30), (1, 0)), path((0, 4), (.42, -24), (.50, -26), (.62, 46), (.74, 44), (1, 4)), path((0, 0), (.42, 3), (.50, 3), (.62, -30), (.74, -28), (1, 0))

    def smash(t):
        a, c = float(raise_(t)), float(bend(t))
        hit = np.exp(-((t - .64) / .03) ** 2)
        trunk(b, [mid[0], mid[1] + 9 * step(t, .48, .62) * (1 - step(t, .76, 1)), .545 * t_ + float(low(t))], lean=c * .35, chest=c * .8, neck=-c * .1 + 12 * step(t, .1, .4) * (1 - step(t, .5, .62)), jaw=3 + 34 * step(t, .25, .5) * (1 - step(t, .8, 1)))
        miss = stand(b, feet, .45, 18)
        for s in "lr":
            b.arm(s, a + 3 * hit, 12 * np.sin(np.pi * np.clip(t / .5, 0, 1)) - 9 * step(t, .5, .62) * (1 - step(t, .76, 1)), bend=34 * step(t, .15, .42) * (1 - step(t, .50, .62)) + 8 * hit, wrist=10 * step(t, .2, .42) * (1 - step(t, .5, .62)))
        b.cloth(c * .35, 0, legs=14 * step(t, .5, .62) * (1 - step(t, .76, 1)))
        b.chains(t * 2, 10 + 30 * np.exp(-((t - .6) / .12) ** 2))
        return miss
    # the sweep: the right arm swings wide across the front, the whole trunk turns with it
    swing, reach_ = path((0, 0), (.30, -46), (.38, -48), (.56, 48), (.70, 52), (1, 0)), path((0, 0), (.30, 1), (.60, 1), (1, 0))

    def sweep(t):
        w, u = float(swing(t)), float(reach_(t))
        trunk(b, [mid[0], mid[1] + 8 * step(t, .38, .56) * (1 - step(t, .75, 1)), (.545 - .045 * u) * t_], lean=8 * u, roll=-4 * u, yaw=w * .35, chest=10 * u, twist=w, neck=8 * u, jaw=3 + 24 * u)
        miss = stand(b, feet, .45, 18)
        b.arm("r", 40 * u + w * .5, 48 * u - max(w, 0) * .55, bend=22 * u, wrist=-8 * u)
        b.arm("l", -16 * u, 26 * u, bend=26 * u)
        b.cloth(4 * u, -w * .12, legs=10 * u)
        b.chains(t * 2, 34 * u)
        return miss
    up = path((0, 0), (.18, -1.0), (.36, 1), (.76, 1), (1, 0))

    def roar(t):
        u, shake = float(up(t)), np.clip(float(up(t)), 0, 1) ** 2
        trunk(b, [mid[0], mid[1] - 3 * u, (.545 + .012 * u) * t_], lean=-3 * u, chest=-22 * u, neck=26 * u + shake * 1.5 * wave(t, 0, 17), look=shake * 8 * wave(t, .2, 3), jaw=3 + 41 * max(u, 0))
        miss = stand(b, feet, .3, 18)
        for s in "lr":
            b.arm(s, -10 * u + shake * 2 * wave(t, .1, 12), 32 * u, bend=22 * u + shake * 2 * wave(t, .4, 14), fist=6 * u)
        b.cloth(-4 * u)
        b.chains(t * 3, 14 * shake)
        return miss
    return dict(Idle=act(b, 5.0, idle), Trudge=gait(b, trudge), Charge=gait(b, charge), Smash=act(b, 2.4, smash), Roar=act(b, 3.2, roar), Sweep=act(b, 1.9, sweep), Hurt=hurt(b, feet, .545, .3, 18), Death=fall(b, feet, .545, .35, 3.2, .115, .28)), dict(Idle=0, Trudge=trudge["speed"], Charge=charge["speed"], Smash=0, Roar=0, Sweep=0, Hurt=0, Death=0)


def make():
    return {"Ghoul": ghoul(), "Undead": undead()}


if __name__ == "__main__":
    (HERE / "Saved/monsters").mkdir(parents=True, exist_ok=True)
    for name, (moves, speed) in make().items():
        for n, (tracks, worst) in moves.items():
            print(f"{name} {n}: {len(tracks) - 1} pictures, {speed[n] / 100:.1f} m/s, a foot on the ground is at most {worst:.1f} cm away from its place")
        (HERE / f"Saved/monsters/{name}.json").write_text(json.dumps(dict(bones=NAMES, fps=FPS, speed=speed, moves={n: np.round(m[0], 5).tolist() for n, m in moves.items()})))
