"""The fighting movements of the war-mode princess (runs from outside, a few seconds).

    python figure/war_moves.py    -> Saved/warrior/Princess.json, and how the weapons lie in her hands: Saved/warrior/held.json

Walking, running, jumping and falling come from Unreal's plain figure; here are only: Stance, SlashA (from her upper right), SlashB (back
across), SlashC (both hands, from above), Shoot (bow), Throw (the crescent blade), Dash, Hurt. Each is a list of poses in time: hips, trunk, both
hands, the blade's direction, both feet; arms and legs are computed. Centimetres, x to her left, y forward, z up; degrees.
Reads ../sources/warrior/warrior_rest.npz (figure/war_bones.py)."""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.spatial.transform import Rotation as R

HERE = Path(__file__).resolve().parents[1]
SOURCE = HERE.parent / "sources/warrior"
FPS = 30
unit = lambda v: np.asarray(v, "f8") / (np.linalg.norm(v) + 1e-12)
turn = lambda x=0, y=0, z=0: R.from_euler("zyx", [z, y, x], degrees=True)          # x: what points forward goes up; y: her left side goes down; z: turns to her left
FINGERS = ("index", "middle", "ring", "pinky")


def frame(a, b):
    """A turn whose first axis is a, and whose second lies towards b."""
    a = unit(a)
    b = unit(b - a * (a @ b))
    return np.stack([a, b, np.cross(a, b)], 1)


class Fighter:
    """Bones with turns measured from the rest pose."""

    def __init__(self):
        z = np.load(SOURCE / "warrior_rest.npz")
        self.names, self.parent = [str(n) for n in z["names"]], z["parent"]
        self.no = {n: i for i, n in enumerate(self.names)}
        self.p0, self.r0 = z["rest"][:, :3, 3], R.from_matrix(z["rest"][:, :3, :3])
        self.order = sorted(range(len(self.names)), key=self.depth)
        self.grip = {}
        for s in "rl":                                                              # how a handle lies in each fist
            at = lambda n: self.p0[self.no[n]]
            wrist, knuckles = at(f"hand_{s}"), np.mean([at(f"{f}_01_{s}") for f in FINGERS], 0)
            f = unit(knuckles - wrist)
            tips = np.mean([at(f"{n}_03_{s}") for n in FINGERS], 0) - knuckles
            palm = unit(tips - f * (tips @ f))
            axis = at(f"index_01_{s}") - at(f"pinky_01_{s}")
            axis = unit(axis - f * (axis @ f))
            palm = unit(palm - axis * (palm @ axis))
            self.grip[s] = dict(axis=axis, ahead=f, palm=palm, place=knuckles - f * 0.8 + palm * 2.6)

    def depth(self, i):
        return 0 if self.parent[i] < 0 else 1 + self.depth(self.parent[i])

    def start(self):
        n = len(self.names)
        self.own, self.whole, self.at = [R.identity()] * n, [None] * n, [None] * n
        self.fixed = {}

    def set(self, bone, own=None, whole=None, place=None):
        self.fixed[bone] = (own, whole, place)

    def solve(self, *bones):
        """Places of the named bones with what is set so far."""
        for i in self.order:
            up, (own, whole, place) = self.parent[i], self.fixed.get(self.names[i], (None, None, None))
            above = self.whole[up] if up >= 0 else R.identity()
            self.whole[i] = whole if whole is not None else above * own if own is not None else above
            self.at[i] = np.asarray(place, "f8") if place is not None else (self.at[up] + above.apply(self.p0[i] - self.p0[up]) if up >= 0 else self.p0[i])
        return [self.at[self.no[b]] for b in bones]

    def limb(self, a, b, c, goal, pole):
        """Bends two bones so that the end reaches the goal; the joint between them looks towards the pole."""
        i, j, k = (self.no[n] for n in (a, b, c))
        root, = self.solve(a)
        v, w = self.p0[j] - self.p0[i], self.p0[k] - self.p0[j]
        la, lb, d = np.linalg.norm(v), np.linalg.norm(w), np.asarray(goal, "f8") - root
        far = np.clip(np.linalg.norm(d), abs(la - lb) * 1.05, (la + lb) * .997)
        u = unit(d)
        pole = unit(np.asarray(pole, "f8") - u * (np.asarray(pole, "f8") @ u))
        x = (la * la - lb * lb + far * far) / (2 * far)
        joint, end = root + u * x + pole * np.sqrt(max(la * la - x * x, 0)), root + u * far
        bend = unit(np.cross(v, w)) if np.linalg.norm(np.cross(v, w)) > .02 * la * lb else unit(np.cross(v, [0, -1, 0]))
        now = np.cross(joint - root, end - joint)
        now = unit(now) if np.linalg.norm(now) > 1e-6 else unit(np.cross(joint - root, -pole))
        onto = lambda p, q: R.from_matrix(np.stack([unit(q), now, np.cross(unit(q), now)], 1) @ np.stack([unit(p), bend, np.cross(unit(p), bend)], 1).T)
        bend_b = bend - unit(w) * (bend @ unit(w))
        self.set(a, whole=onto(v, joint - root))
        self.set(b, whole=onto(w, end - joint) if np.linalg.norm(bend_b) > 0 else None)
        return float(np.linalg.norm(np.asarray(goal) - end))

    def leg(self, s, x, y, lift=0, tip=0, out=10, knee=.25):
        """The sole at x, y; lift: cm over the floor; tip: heel up (minus: toes up); out: toes outward."""
        side = 1 if s == "l" else -1
        foot, ball = self.p0[self.no[f"foot_{s}"]], self.p0[self.no[f"ball_{s}"]]
        way = turn(z=-side * out)
        d = way * turn(-tip)
        rest = np.array([foot[0], foot[1], 0])
        goal = np.array([x, y, lift]) + way.apply(ball - rest) + d.apply(foot - ball)
        miss = self.limb(f"thigh_{s}", f"calf_{s}", f"foot_{s}", goal, way.apply([side * knee, 1, .15]))
        self.set(f"foot_{s}", whole=d)
        self.set(f"ball_{s}", whole=way * turn(-tip * .25) if tip > 0 else d)
        return miss

    def arm(self, s, hand, axis, ahead, pole, fist=1.0):
        """hand: the middle of the fist; axis: where the thumb side of the fist points (the blade); ahead: where the knuckles point."""
        g, side = self.grip[s], 1 if s == "l" else -1
        d = R.from_matrix(frame(axis, np.asarray(ahead, "f8")) @ frame(g["axis"], g["ahead"]).T)
        wrist = np.asarray(hand, "f8") - d.apply(g["place"] - self.p0[self.no[f"hand_{s}"]])
        shoulder, = self.solve(f"upperarm_{s}")
        high = np.clip((wrist[2] - shoulder[2]) / 45, -.3, 1)
        chest = self.whole[self.no["spine_05"]]
        front = np.clip(chest.inv().apply(wrist - shoulder)[1] / 50, -.4, 1)
        self.set(f"clavicle_{s}", chest * turn(0, -side * 20 * max(high, -.2), -side * 12 * front))
        miss = self.limb(f"upperarm_{s}", f"lowerarm_{s}", f"hand_{s}", wrist, pole)
        fore = self.fixed[f"lowerarm_{s}"][1]
        way = unit(fore.apply(self.p0[self.no[f"hand_{s}"]] - self.p0[self.no[f"lowerarm_{s}"]]))
        rest = (d * fore.inv()).as_quat()                                            # how far the hand is twisted against the forearm
        angle = 2 * np.arctan2(rest[:3] @ way, rest[3])
        angle = (angle + np.pi) % (2 * np.pi) - np.pi
        self.set(f"lowerarm_{s}", whole=R.from_rotvec(way * np.clip(angle * .55, -1.5, 1.5)) * fore)
        self.set(f"hand_{s}", whole=d)
        curl = np.cross(g["ahead"], g["palm"])
        for k, f in enumerate(FINGERS):
            for n, a in ((1, 52), (2, 62), (3, 36)):
                self.set(f"{f}_0{n}_{s}", self.bend(f"{f}_0{n}_{s}", curl, a * fist))
        for n, a in ((1, 22), (2, 24), (3, 20)):
            self.set(f"thumb_0{n}_{s}", self.bend(f"thumb_0{n}_{s}", np.cross(g["ahead"], g["palm"]) * .6 + g["axis"] * (-.5 if s == "r" else .5), a * fist))
        return miss

    @staticmethod
    def bend(bone, axis, degrees):
        return R.from_rotvec(unit(axis) * np.radians(degrees))

    def rows(self):
        self.solve()
        out = []
        for i, up in enumerate(self.parent):
            back = (self.whole[up] * self.r0[up]).inv() if up >= 0 else R.identity()
            out.append(np.r_[back.apply(self.at[i] - (self.at[up] if up >= 0 else 0)), (back * self.whole[i] * self.r0[i]).as_quat()])
        return np.array(out)


# --- a movement is a table of poses ---------------------------------------------------------------------------------
# hips: side, forward, up (cm from standing); lean: forward, roll, turn of the hips; chest: bend forward, turn; head: up, turn
# R, L: middle of the fist; B: where the blade points; E: where its edge looks; l, r: feet side, forward, lift, heel up
REST = dict(hips=(0, 0, -6), lean=(4, 0, -14), chest=(5, -12), head=(0, 0), R=(-30, 34, 100), B=(.10, .62, .78), E=(.15, .80, -.58), L=(30, 20, 104), LA=(.1, .45, .9), LE=(-.45, .85, -.3), l=(15, 16, 0, 0), r=(-19, -20, 0, 8))


FINE = 1                                                       # more pictures per second, only for the light trails


def play(f, seconds, keys, loop=False, breath=0.0, fist=(1.0, .45)):
    """keys: time (0-1) -> what differs from the key before."""
    now, table = dict(REST), {}
    for t, change in keys:
        now = {**now, **change}
        table[t] = dict(now)
    ts = sorted(table)
    course = {k: PchipInterpolator(ts, np.array([np.ravel(table[t][k]) for t in ts], "f8")) if len(ts) > 1 else (lambda v: (lambda t: np.ravel(v).astype("f8")))(table[ts[0]][k]) for k in REST}
    frames, out, worst = round(seconds * FPS) * FINE, [], 0
    for n in range(frames + 1):
        t = n / frames
        c = {k: v(t) for k, v in course.items()}
        b = np.sin(2 * np.pi * t) * breath
        f.start()
        hips = f.p0[f.no["pelvis"]] + c["hips"] + [b * 1.2, 0, b * .7]
        lean = turn(-c["lean"][0], c["lean"][1], c["lean"][2])
        f.set("pelvis", whole=lean, place=hips)
        for k in range(1, 6):
            f.set(f"spine_0{k}", turn(-(c["chest"][0] + b * 1.2) / 5, -c["lean"][1] * .22, c["chest"][1] / 5))
        facing = c["lean"][2] + c["chest"][1]                                            # the head stays on the enemy
        tilt = c["lean"][0] + c["chest"][0]
        for bone, part in (("neck_01", .25), ("neck_02", .25), ("head", .5)):
            f.set(bone, turn(part * (tilt * .85 + c["head"][0]), 0, part * (-facing * .9 + c["head"][1])))
        worst = max(worst, f.leg("l", *c["l"][:2], c["l"][2], c["l"][3]), f.leg("r", *c["r"][:2], c["r"][2], c["r"][3], out=26))
        f.arm("r", c["R"] + [0, 0, b * 1.5], c["B"], c["E"], (-.75, -.45, -.62), fist[0])
        f.arm("l", c["L"] + [0, 0, b * 1.5], c["LA"], c["LE"], (.75, -.35, -.62), fist[1])
        speed = (course["hips"](min(t + .02, 1)) - course["hips"](max(t - .02, 0)))[1] * .5                    # the hair lags behind
        swing = (course["chest"](min(t + .03, 1)) - course["chest"](max(t - .05, 0)))[1]
        for s in "rml":
            for k in range(1, 5):
                f.set(f"hair_{s}_0{k}", turn(-np.clip(speed * 2.2, -14, 14) * k / 4 + tilt * .12, np.clip(-swing * .22, -12, 12) * k / 4, 0))
        out.append(f.rows())
    return np.array(out), worst


def moves(f):
    two = lambda hand, blade: dict(R=hand, B=blade, L=tuple(np.array(hand) - unit(blade) * 13), LA=blade)          # both hands on the handle
    return dict(
        Stance=play(f, 3.0, [(0, {})], loop=True, breath=1.0),
        SlashA=play(f, .90, [(0, {}), (.20, dict(hips=(-4, -6, -8), lean=(-2, 2, -26), chest=(-6, -34), R=(-44, -10, 160), B=(-.30, -.78, .55), E=(-.25, .35, .90), L=(26, 40, 122), r=(-19, -20, 0, 0))),
                               (.34, dict(hips=(2, 12, -12), lean=(10, 0, 4), chest=(8, 10), R=(-14, 62, 138), B=(.05, .96, .28), E=(.72, .10, -.68), L=(34, 12, 108), l=(16, 34, 0, 0), r=(-19, -20, 0, 20))),
                               (.45, dict(hips=(4, 18, -15), lean=(16, -2, 18), chest=(12, 34), R=(30, 42, 88), B=(.80, .42, -.42), E=(.35, -.72, -.60), L=(38, -12, 104), r=(-18, -16, 0, 32))),
                               (.60, dict(R=(33, 34, 86), B=(.86, .18, -.47), E=(.15, -.85, -.50))),
                               (1, REST)]),
        SlashB=play(f, .85, [(0, dict(hips=(4, 14, -12), lean=(10, 0, 16), chest=(8, 30), R=(30, 36, 96), B=(.84, .25, -.30), E=(.30, -.80, -.45), L=(36, -6, 104), l=(16, 34, 0, 0), r=(-18, -16, 0, 26))),
                               (.18, dict(hips=(5, 8, -11), lean=(4, 0, 24), chest=(2, 42), R=(38, 16, 118), B=(.55, -.80, .22), E=(.72, .40, .1), L=(30, -20, 108))),
                               (.34, dict(hips=(0, 20, -13), lean=(10, 0, 0), chest=(8, -4), R=(4, 66, 124), B=(.10, .99, .05), E=(-.98, .1, .05), L=(40, 0, 110), r=(-20, 8, 5, 20))),
                               (.47, dict(hips=(-4, 26, -13), lean=(10, 2, -20), chest=(6, -34), R=(-52, 40, 128), B=(-.90, .38, .16), E=(-.35, -.90, .1), L=(38, 26, 116), r=(-22, 40, 0, 0), l=(16, 30, 0, 18))),
                               (.62, dict(R=(-56, 26, 126), B=(-.96, .05, .22), E=(-.05, -.98, .1))),
                               (1, {**REST, "hips": (0, 20, -6), "l": (15, 30, 0, 8), "r": (-19, 4, 0, 0)})]),
        SlashC=play(f, 1.15, [(0, dict(l=(15, 16, 0, 0))), (.26, dict(hips=(0, -4, 8), lean=(-10, 0, -6), chest=(-16, -8), head=(6, 0), **two((-4, -4, 186), (.05, -.80, .55)), E=(0, .5, .85), LE=(0, .5, .85), l=(14, 26, 20, 10), r=(-16, -10, 0, 34))),
                                (.40, dict(hips=(0, 26, 0), lean=(14, 0, 0), chest=(14, 0), **two((-2, 62, 152), (.0, .80, .60)), E=(0, .6, -.8), LE=(0, .6, -.8), l=(15, 58, 6, 0), r=(-17, -6, 0, 42))),
                                (.48, dict(hips=(0, 36, -28), lean=(26, 0, 0), chest=(22, 0), head=(6, 0), **two((0, 74, 74), (.0, .88, -.48)), E=(0, -.48, -.88), LE=(0, -.48, -.88), l=(15, 66, 0, 0), r=(-18, -14, 0, 46))),
                                (.66, dict(**two((0, 72, 70), (.0, .86, -.50)))),
                                (1, {**REST, "hips": (0, 20, -6), "l": (15, 40, 0, 0), "r": (-19, -2, 0, 8)})], fist=(1.0, .95)),
        Shoot=play(f, 1.25, [(0, {}), (.18, dict(hips=(-2, -2, -5), lean=(0, 0, -44), chest=(0, -22), L=(10, 60, 138), LA=(0, .05, 1), LE=(-.45, .89, 0), R=(0, 46, 136), B=(.2, .1, .97), E=(.5, .86, 0), l=(13, 20, 0, 0), r=(-16, -24, 0, 0))),
                               (.52, dict(lean=(-2, 0, -52), chest=(-4, -30), L=(8, 68, 144), R=(-9, -2, 148), B=(.25, 0, .97), E=(.3, .95, 0))),
                               (.60, {}),
                               (.66, dict(R=(-26, -14, 146), E=(-.2, .9, .3), chest=(-3, -34))),
                               (.80, dict(L=(12, 64, 138))), (1, REST)], fist=(.85, 1.0)),
        Throw=play(f, .80, [(0, {}), (.26, dict(hips=(-4, 0, -8), lean=(4, 0, -34), chest=(6, -34), L=(-22, 30, 122), LA=(-.3, .2, .9), LE=(-.9, .3, -.2), R=(-46, 6, 96), l=(16, 22, 0, 0))),
                              (.42, dict(hips=(2, 10, -9), lean=(8, 0, 6), chest=(4, 16), L=(36, 70, 138), LA=(.5, .2, .85), LE=(.5, .85, .1), R=(-44, 0, 92), l=(16, 32, 0, 0), r=(-19, -18, 0, 22))),
                              (.55, dict(L=(56, 46, 140), LE=(.85, .5, .1), chest=(4, 24))), (1, REST)], fist=(1.0, .5)),
        Dash=play(f, .55, [(0, {}), (.22, dict(hips=(0, 16, -30), lean=(30, 0, 0), chest=(16, 0), head=(4, 0), R=(-42, -26, 84), B=(-.35, -.90, .15), E=(-.1, .1, -.98), L=(40, -18, 88), LE=(.2, -.6, -.75), l=(13, 52, 0, 0), r=(-14, -52, 0, 55))),
                             (.62, {}), (1, REST)]),
        Hurt=play(f, .50, [(0, {}), (.22, dict(hips=(0, -12, -12), lean=(-10, 3, 8), chest=(-20, 16), head=(-8, 8), R=(-46, 14, 96), L=(40, 22, 128), r=(-19, -34, 0, 0))), (1, REST)]))


def held(f):
    """How the weapons sit in the hands, in the axes of the hand bones: a place, and the directions of the weapon's own axes."""
    out = {}
    for name, s in (("sword", "r"), ("bow", "l"), ("crescent", "l")):
        g, i = f.grip[s], f.no[f"hand_{s}"]
        up = g["axis"]
        if name == "bow":                                                          # its string looks at the archer: against the knuckles of the key pose
            d = R.from_matrix(frame((0, .05, 1), np.array((-.45, .89, 0))) @ frame(g["axis"], g["ahead"]).T)
            right = d.inv().apply([0, -1, 0])
        else:
            right = -g["ahead"]                                                     # the cutting edge lies on the weapon's left
        up, right = unit(up), unit(right - unit(up) * (right @ unit(up)))
        back = f.r0[i].inv()
        out[name] = dict(bone=f"hand_{s}", place=back.apply(g["place"] - f.p0[i]).tolist(), up=back.apply(up).tolist(), right=back.apply(right).tolist())
    return out


def main():
    f = Fighter()
    made = moves(f)
    (HERE / "Saved/warrior").mkdir(parents=True, exist_ok=True)
    for n, (rows, worst) in made.items():
        print(f"{n}: {len(rows) - 1} pictures, {(len(rows) - 1) / FPS:.2f} s, a foot misses its place by at most {worst:.1f} cm")
    (HERE / "Saved/warrior/Princess.json").write_text(json.dumps(dict(bones=f.names, fps=FPS, moves={n: np.round(r, 5).tolist() for n, (r, _) in made.items()})))
    (HERE / "Saved/warrior/held.json").write_text(json.dumps(held(f)))


if __name__ == "__main__":
    main()
