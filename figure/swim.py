"""Makes the figure's swimming movements: python figure/swim.py, after unreal/bones.py. Writes Saved/swim.json for unreal/swim.py.
Hands and feet follow drawn paths; elbows, knees and the turning of every bone are computed from them. All in the figure's own space:
y forward, z up, x to its left, centimetres. The water stands at height WATER."""
import json

import numpy as np
from scipy.interpolate import CubicSpline
from scipy.spatial.transform import Rotation as R

WATER = 130.0
FPS = 30
bones = json.load(open("Saved/bones.json"))
rest = {n: (np.array(b["all"][:3]), R.from_quat(b["all"][3:])) for n, b in bones.items()}
local = {n: (np.array(b["local"][:3]), R.from_quat(b["local"][3:])) for n, b in bones.items()}
unit = lambda v: v / np.linalg.norm(v)
turn = lambda axis, degrees: R.from_rotvec(np.radians(degrees) * np.asarray(axis, float))
X, Y, Z = np.eye(3)
SPINE = ["spine_01", "spine_02", "spine_03", "spine_04", "spine_05"]
PARENT = {"pelvis": "root", "neck_01": "spine_05", "neck_02": "neck_01", "head": "neck_02", **dict(zip(SPINE, ["pelvis"] + SPINE))}
for s in "lr":
    PARENT |= {f"clavicle_{s}": "spine_05", f"upperarm_{s}": f"clavicle_{s}", f"lowerarm_{s}": f"upperarm_{s}", f"hand_{s}": f"lowerarm_{s}", f"thigh_{s}": "pelvis", f"calf_{s}": f"thigh_{s}", f"foot_{s}": f"calf_{s}", f"ball_{s}": f"foot_{s}"}


def loop(phases, points):
    """A smooth closed path through points at the given parts of the cycle."""
    p = np.asarray(points, float)
    c = CubicSpline([*phases, 1 + phases[0]], np.r_[p, p[:1]], bc_type="periodic")
    return lambda t: c((t - phases[0]) % 1 + phases[0])


class Pose:
    def __init__(self):
        self.at, self.way = {"root": np.zeros(3)}, {"root": rest["root"][1]}

    def set(self, bone, change, at=None):
        """`change`: how the bone is turned away from its resting pose."""
        mother = PARENT[bone]
        self.at[bone] = self.at[mother] + self.way[mother].apply(local[bone][0]) if at is None else at
        self.way[bone] = change * rest[bone][1]

    def limb(self, upper, lower, end, goal, pole):
        """Turns upper and lower so that the end reaches the goal, with elbow or knee on the side of the pole."""
        a, b, c = (rest[n][0] for n in (upper, lower, end))
        one, two = np.linalg.norm(b - a), np.linalg.norm(c - b)
        start = self.at[PARENT[upper]] + self.way[PARENT[upper]].apply(local[upper][0])
        d = goal - start
        far = np.clip(np.linalg.norm(d), abs(one - two) * 1.05, (one + two) * 0.992)
        d = unit(d)
        p = unit(pole - d * (pole @ d))
        x = (one ** 2 - two ** 2 + far ** 2) / (2 * far)
        joint = start + d * x + p * np.sqrt(max(one ** 2 - x ** 2, 0))
        tip = start + d * far
        frame = lambda u, n: np.c_[u, n, np.cross(u, n)]
        u, l, u2, l2 = unit(b - a), unit(c - b), unit(joint - start), unit(tip - joint)
        n, n2 = unit(np.cross(u, l)), unit(np.cross(u2, l2))
        first, second = R.from_matrix(frame(u2, n2) @ frame(u, n).T), R.from_matrix(frame(l2, n2) @ frame(l, n).T)
        self.set(upper, first)
        self.set(lower, second)
        return second

    def out(self):
        """Every bone relative to its mother."""
        got = {}
        for b, m in PARENT.items():
            where = self.way[m].inv().apply(self.at[b] - self.at[m]) if b == "pelvis" else local[b][0]
            got[b] = np.r_[where, (self.way[m].inv() * self.way[b]).as_quat()]
        return got


def blend(a, b, part):
    return a * R.from_rotvec((a.inv() * b).as_rotvec() * part)


# hand of the crawl, seen from the shoulder: forward, up, outward; then where the elbow points
HAND = loop([0.0, 0.13, 0.27, 0.41, 0.54, 0.64, 0.75, 0.88], [(49, 3, 1), (52, -9, 4), (33, -36, 8), (3, -47, -3), (-30, -36, 3), (-45, -4, 13), (-17, 21, 31), (26, 22, 20)])
ELBOW = loop([0.0, 0.15, 0.3, 0.45, 0.6, 0.72, 0.86], [(0, 0.7, 0.7), (0, 0.6, 0.8), (0.2, 0.5, 0.9), (0.1, 0.3, 1), (-0.2, 0.7, 0.8), (-0.2, 1, 0.5), (0, 1, 0.5)])


def crawl(t):
    pose = Pose()
    side = np.sin(2 * np.pi * (t - 0.02))                                    # rolls towards the arm that reaches forward: left arm at t = 0
    pitch = 74
    ahead = turn(X, -pitch).apply(Z)                                         # the long axis of the body
    roll = lambda d: turn(ahead, d)
    lean = lambda degrees: turn(X, -degrees)
    hips = np.array((0, -34 + 1.0 * np.sin(4 * np.pi * t), WATER - 25 + 1.2 * np.sin(4 * np.pi * t + 1)))
    pose.set("pelvis", roll(-12 * np.cos(2 * np.pi * (t - 0.1))) * lean(pitch + 4), hips)
    for i, b in enumerate(SPINE):
        k = (i + 1) / 5
        pose.set(b, roll(-(12 + 14 * k) * np.cos(2 * np.pi * (t - 0.1 + 0.03 * k))) * turn(Z, 4 * k * side) * lean(pitch + 4 - 14 * k))
    chest = pose.way["spine_05"] * rest["spine_05"][1].inv()
    face = turn(Z, 3 * side) * lean(8)                                       # the face looks ahead over the water
    for b, k in (("neck_01", 0.35), ("neck_02", 0.65), ("head", 1.0)):
        pose.set(b, blend(chest, face, k))
    for s, out, phase in (("l", 1, t), ("r", -1, t + 0.5)):
        f, u, o = HAND(phase)
        reach = np.clip(f / 50, -1, 1)
        pose.set(f"clavicle_{s}", chest * turn(X, 0) * turn(Y, -out * (10 + 12 * reach)))      # the shoulder goes along
        shoulder = pose.at[f"clavicle_{s}"] + pose.way[f"clavicle_{s}"].apply(local[f"upperarm_{s}"][0])
        ef, eu, eo = ELBOW(phase)
        low = pose.limb(f"upperarm_{s}", f"lowerarm_{s}", f"hand_{s}", shoulder + np.array((out * o, f, u)), np.array((out * eo, ef, eu)))
        pose.set(f"hand_{s}", low)
        beat = np.sin(2 * np.pi * (3 * t + (0 if s == "l" else 0.5)))
        late = np.sin(2 * np.pi * (3 * t + (0 if s == "l" else 0.5)) - 0.9)
        hip = pose.at["pelvis"] + pose.way["pelvis"].apply(local[f"thigh_{s}"][0])
        shin = pose.limb(f"thigh_{s}", f"calf_{s}", f"foot_{s}", hip + np.array((out * 3, -81 + 1.5 * abs(late), -9 + 14 * late)), np.array((out * 0.15, 0.1, -1)))
        pose.set(f"foot_{s}", shin * turn(X, -52 - 10 * beat))              # toes stretched
        pose.set(f"ball_{s}", shin * turn(X, -58 - 12 * beat))
    return pose.out()


def tread(t):
    pose = Pose()
    w = 2 * np.pi * t
    pose.set("pelvis", turn(Z, 4 * np.sin(w)) * turn(X, -16 + 2 * np.sin(2 * w)), np.array((0, -6, WATER - 70 + 1.8 * np.sin(2 * w))))
    for i, b in enumerate(SPINE):
        k = (i + 1) / 5
        pose.set(b, turn(Z, 4 * np.sin(w) * (1 - 1.6 * k)) * turn(X, -16 + 7 * k + 2 * np.sin(2 * w)))
    chest = pose.way["spine_05"] * rest["spine_05"][1].inv()
    face = turn(X, 1.5 * np.sin(2 * w + 0.5))
    for b, k in (("neck_01", 0.35), ("neck_02", 0.65), ("head", 1.0)):
        pose.set(b, blend(chest, face, k))
    for s, out, shift in (("l", 1, 0.0), ("r", -1, 0.06)):
        a = 2 * np.pi * (2 * t + shift)                                      # hands stroke the water sideways, out and in again
        pose.set(f"clavicle_{s}", chest * turn(Y, -out * 6))
        shoulder = pose.at[f"clavicle_{s}"] + pose.way[f"clavicle_{s}"].apply(local[f"upperarm_{s}"][0])
        goal = shoulder + np.array((out * (17 + 17 * np.sin(a)), 33 - 7 * np.sin(a), -20 + 3.5 * np.cos(a)))
        low = pose.limb(f"upperarm_{s}", f"lowerarm_{s}", f"hand_{s}", goal, np.array((out * 0.9, -0.5, -0.45)))
        pose.set(f"hand_{s}", low * turn(Y, out * 22 * np.cos(a)))
        b = 2 * np.pi * (2 * t + (0 if s == "l" else 0.5))                   # legs circle one after the other
        hip = pose.at["pelvis"] + pose.way["pelvis"].apply(local[f"thigh_{s}"][0])
        shin = pose.limb(f"thigh_{s}", f"calf_{s}", f"foot_{s}", hip + np.array((out * (10 + 9 * np.cos(b)), -6 + 13 * np.sin(b), -66 + 9 * np.cos(b + 0.6))), np.array((out * 0.55, 1, 0.1)))
        pose.set(f"foot_{s}", shin * turn(X, -18 - 14 * np.sin(b)))
        pose.set(f"ball_{s}", shin * turn(X, -22 - 16 * np.sin(b)))
    return pose.out()


def save(moves, file):
    """moves: (name, pose at a part of the cycle, seconds); also used by figure/ride.py."""
    result = {}
    for name, make, seconds in moves:
        frames = round(seconds * FPS)
        poses = [make(i / frames) for i in range(frames + 1)]
        names = list(poses[0])
        tracks = {}
        for b in names:
            k = np.array([p[b] for p in poses])
            for i in range(1, len(k)):                                       # the shorter way round between two pictures
                if k[i, 3:] @ k[i - 1, 3:] < 0:
                    k[i, 3:] *= -1
            tracks[b] = np.round(k, 5).tolist()
        result[name] = dict(frames=frames, tracks=tracks)
        v = np.array([[p[b][3:] for b in names] for p in poses])
        print(name, frames, "pictures; largest turn from one to the next: %.0f degrees" % np.degrees(2 * np.arccos(np.clip(np.abs((v[1:] * v[:-1]).sum(-1)), 0, 1))).max())
    json.dump(result, open(file, "w"))


if __name__ == "__main__":
    save((("Crawl", crawl, 1.2), ("Tread", tread, 2.4)), "Saved/swim.json")
