"""The fighting movements of the war-mode princess (runs from outside, about half a minute).

    python figure/war_moves.py    -> Saved/warrior/Princess.json, and how the weapons lie in her hands: Saved/warrior/held.json

Stance, SlashA (from her upper right), SlashB (back across), SlashC (both hands, from above), Shoot (bow), Throw (the crescent blade), Dash, Hurt, Death:
each is a list of poses in time: hips, trunk, both hands, the blade's direction, both feet; arms and legs are computed. Walk, Run, Jump and Fall
are the plain figure's (figure/war_walks.py), with a hand that really holds the sword. Centimetres, x to her left, y forward, z up; degrees.

The hands: every finger bends until it lies on the handle, the thumb closes over them. The arm is chosen so that the blade points where it should and
the wrist never bends farther than a wrist can (LIMIT); how the elbow stands and how the blade is rolled is searched for the whole movement at once, so
nothing jumps. Reads ../sources/warrior/warrior_rest.npz (figure/war_bones.py) and Saved/warrior/walks.json."""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
from scipy.optimize import minimize
from scipy.spatial.transform import Rotation as R
from scipy.spatial.transform import Slerp

HERE = Path(__file__).resolve().parents[1]
SOURCE = HERE.parent / "sources/warrior"
FPS = 30
unit = lambda v: np.asarray(v, "f8") / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)
turn = lambda x=0, y=0, z=0: R.from_euler("zyx", [-z, y, x], degrees=True)          # x: what points forward goes up; y: her left side goes down; z: turns to her left
soft = lambda t: t * t * (3 - 2 * t)
FINGERS = ("index", "middle", "ring", "pinky")
LIMIT = dict(out=40, in_=36, little=32, thumb=18, twist=80)                          # how far a wrist goes: back, palm side, to the little finger, to the thumb; and the forearm's turn
# handles: radius, how far the blade leans to the knuckles (a handle lies across the palm), and where the fist is on it
HANDLES = dict(sword=(1.75, 24, -1.5), second=(1.75, 20, -10.8), bow=(1.7, 6, 0), crescent=(1.5, 18, 0))
FREE = dict(index=(-6, 2, 0), middle=(2, 6, 4), ring=(9, 10, 6), pinky=(14, 14, 8), thumb=(-4, 4, 6))                                # a hand at rest
READY = dict(index=(8, 12, 8), middle=(16, 18, 12), ring=(22, 22, 14), pinky=(26, 24, 14), thumb=(2, 10, 12))                       # half closed, ready to seize
HOOK = dict(index=(-12, 46, 34), middle=(-12, 48, 36), ring=(-10, 48, 36), pinky=(24, 48, 30), thumb=(4, 14, 16))                    # three fingers on the string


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
        at = lambda n: self.p0[self.no[n]]
        self.hand, self.grips = {}, {}
        for s in "rl":
            wrist, knuckles = at(f"hand_{s}"), np.mean([at(f"{f}_01_{s}") for f in FINGERS], 0)
            ahead = unit(knuckles - wrist)
            tips = np.mean([at(f"{n}_03_{s}") for n in FINGERS], 0) - knuckles
            palm = unit(tips - ahead * (tips @ ahead))
            thumb = at(f"index_01_{s}") - at(f"pinky_01_{s}")
            thumb = unit(thumb - ahead * (thumb @ ahead))
            palm = unit(palm - thumb * (palm @ thumb))
            self.hand[s] = dict(ahead=ahead, palm=palm, thumb=thumb, wrist=wrist, fore=unit(wrist - at(f"lowerarm_{s}")), upper=unit(at(f"lowerarm_{s}") - at(f"upperarm_{s}")))
            v, w = at(f"lowerarm_{s}") - at(f"upperarm_{s}"), wrist - at(f"lowerarm_{s}")
            n = np.cross(v, w)
            self.hand[s] |= dict(la=np.linalg.norm(v), lb=np.linalg.norm(w), hinge=unit(n if np.linalg.norm(n) > .02 * np.linalg.norm(v) * np.linalg.norm(w) else np.cross(v, [0, 1, 0])))
        for s, kinds in (("r", ("sword",)), ("l", ("second", "bow", "crescent"))):
            for k in kinds:
                self.grips[k] = self.grasp(s, *HANDLES[k])
        for name, table in (("free", FREE), ("ready", READY), ("hook", HOOK)):
            for s in "rl":
                h = self.hand[s]
                bend = np.cross(h["ahead"], h["palm"])
                over = unit(bend * .8 + h["thumb"] * (-.6))
                self.grips[name + "_" + s] = dict(turns={f"{f}_0{i + 1}_{s}": R.from_rotvec((over if f == "thumb" else bend) * np.radians(a)) for f, row in table.items() for i, a in enumerate(row)},
                                                  axis=h["thumb"], place=h["wrist"] + h["ahead"] * 7.5 + h["palm"] * 1.5, along=0)

    def depth(self, i):
        return 0 if self.parent[i] < 0 else 1 + self.depth(self.parent[i])

    # --- hands -----------------------------------------------------------------------------------------------------
    def grasp(self, s, r, lean, along):
        """A handle of radius r in the fist: where it lies, and how far every joint bends until the finger rests on it."""
        h, at = self.hand[s], lambda n: self.p0[self.no[n]]
        a = np.radians(lean)
        axis = h["thumb"] * np.cos(a) + h["ahead"] * np.sin(a)
        place = h["wrist"] + h["ahead"] * 5.7 + h["palm"] * (.75 + r)
        far = lambda q: np.linalg.norm((q - place) - np.outer((q - place) @ axis, axis), axis=-1)
        bend, turns, skin = np.cross(h["ahead"], h["palm"]), {}, r + .82
        rows = []
        for f in FINGERS:
            q = [at(f"{f}_0{i}_{s}") for i in (1, 2, 3)]
            rows.append((q[0], [q[1] - q[0], q[2] - q[1], unit(q[2] - q[1]) * 2.1]))
        usual = np.array([38., 55., 36.])                                            # how a fist shares the bend between its joints

        def close(v):
            """All four fingers at once: on the handle, not in it, and next to each other in a like way."""
            v, c = v.reshape(4, 3) * 50, 0
            for (here, bones), row in zip(rows, v):
                for bone, angle, touch in zip(bones, np.cumsum(row), (.1, 1., 1.)):
                    way = R.from_rotvec(bend * np.radians(angle)).apply(bone)
                    d = far(here + np.outer(np.linspace(.2, 1, 6), way))
                    c += 14 * (np.maximum(skin - d, 0) ** 2).sum() + touch * np.maximum(d[2:].min() - skin, 0) ** 2 * 3
                    here = here + way
            return c + .5 * (((v - usual) / 30) ** 2).sum() + .6 * ((np.diff(v, axis=0) / 20) ** 2).sum() + 20 * (np.maximum(-5 - v, 0) / 10).sum()
        v = minimize(close, np.tile(usual / 50, 4), method="L-BFGS-B").x.reshape(4, 3) * 50
        self.closed = np.round(v).astype(int).tolist()
        for f, row in zip(FINGERS, v):
            turns |= {f"{f}_0{i + 1}_{s}": R.from_rotvec(bend * np.radians(angle)) for i, angle in enumerate(row)}
        joints = [at(f"thumb_0{i}_{s}") for i in (1, 2, 3)]
        bones = [joints[1] - joints[0], joints[2] - joints[1], unit(joints[2] - joints[1]) * 2.2]
        side = unit(np.cross(bones[0], bones[1]))
        goal = place + axis * 3.9 + (r + .95) * (h["palm"] * .96 + h["ahead"] * .28)

        def chain(v):
            one = R.from_rotvec(v[:3])
            two = one * R.from_rotvec(side * v[3])
            three = two * R.from_rotvec(side * v[4])
            q = [joints[0]]
            for turned, b in zip((one, two, three), bones):
                q.append(q[-1] + turned.apply(b))
            return np.array(q)

        def cost(v):
            q = chain(v)
            inside = np.concatenate([q[i] + np.outer(np.linspace(.2, 1, 5), q[i + 1] - q[i]) for i in range(3)])
            return ((q[3] - goal) ** 2).sum() + 12 * (np.maximum(r + .9 - far(inside), 0) ** 2).sum() + .8 * (v[:3] ** 2).sum() + .6 * ((v[3:] - .3) ** 2).sum()
        v = minimize(cost, np.zeros(5), method="Powell", options=dict(maxiter=4000)).x
        turns |= {f"thumb_01_{s}": R.from_rotvec(v[:3]), f"thumb_02_{s}": R.from_rotvec(side * v[3]), f"thumb_03_{s}": R.from_rotvec(side * v[4])}
        return dict(turns=turns, axis=axis, place=place, along=along)

    # --- the whole figure ------------------------------------------------------------------------------------------
    def start(self):
        n = len(self.names)
        self.whole, self.at = [None] * n, [None] * n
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
        bend = unit(np.cross(v, w)) if np.linalg.norm(np.cross(v, w)) > .02 * la * lb else unit(np.cross(v, [0, -1, 0] if a.startswith("thigh") else [0, 1, 0]))
        now = np.cross(joint - root, end - joint)
        now = unit(now) if np.linalg.norm(now) > 1e-6 else unit(np.cross(joint - root, -pole))
        onto = lambda p, q: R.from_matrix(np.stack([unit(q), now, np.cross(unit(q), now)], 1) @ np.stack([unit(p), bend, np.cross(unit(p), bend)], 1).T)
        self.set(a, whole=onto(v, joint - root))
        self.set(b, whole=onto(w, end - joint))
        return float(np.linalg.norm(np.asarray(goal) - end))

    def leg(self, s, x, y, lift=0, tip=0, out=10, knee=.25):
        """The sole at x, y; lift: cm over the floor; tip: heel up (minus: toes up); out: toes outward."""
        side = 1 if s == "l" else -1
        foot, ball = self.p0[self.no[f"foot_{s}"]], self.p0[self.no[f"ball_{s}"]]
        way = turn(z=side * out)
        d = way * turn(-tip)
        rest = np.array([foot[0], foot[1], 0])
        goal = np.array([x, y, lift]) + way.apply(ball - rest) + d.apply(foot - ball)
        miss = self.limb(f"thigh_{s}", f"calf_{s}", f"foot_{s}", goal, way.apply([side * knee, 1, .15]))
        self.set(f"foot_{s}", whole=d)
        self.set(f"ball_{s}", whole=way * turn(-tip * .25) if tip > 0 else d)
        return miss

    def shoulder(self, s, goal):
        """The collarbone goes a little with a raised or stretched arm."""
        side = 1 if s == "l" else -1
        chest = self.whole[self.no["spine_05"]]
        root, = self.solve(f"upperarm_{s}")
        d = chest.inv().apply(np.asarray(goal) - root)
        self.set(f"clavicle_{s}", whole=chest * turn(0, -side * 22 * np.clip(d[2] / 45, -.15, 1), -side * 14 * np.clip(d[1] / 50, -.4, 1)))

    def forearm(self, s, root, wrist, elbow):
        """Turns of upper arm and forearm (hinge axis included) for arrays of places."""
        h = self.hand[s]
        v, w = unit(elbow - root), unit(wrist - elbow)
        n = np.cross(v, w)
        n = unit(n)
        base = lambda p, q: np.stack([p, q, np.cross(p, q)], -1)
        up = base(v, unit(n - v * (n * v).sum(-1, keepdims=True))) @ base(h["upper"], h["hinge"]).T
        low = base(w, unit(n - w * (n * w).sum(-1, keepdims=True))) @ base(h["fore"], unit(h["hinge"] - h["fore"] * (h["hinge"] @ h["fore"]))).T
        return up, low

    def bent(self, s, low, hand):
        """How the hand stands to the forearm, in degrees: back (+) or palm side, to the little finger (+) or the thumb, and the forearm's turn."""
        h = self.hand[s]
        fore = low @ h["fore"]
        a, p, t = (np.einsum("...i,...i", fore, hand @ h[k]) for k in ("ahead", "palm", "thumb"))
        back, little = np.degrees(np.arctan2(p, a)), np.degrees(np.arctan2(t, np.hypot(a, p)))
        palm = h["palm"] - h["fore"] * (h["palm"] @ h["fore"])
        was, now = unit(low @ palm), hand @ h["palm"]
        now = unit(now - fore * np.einsum("...i,...i", now, fore)[..., None])
        twist = np.degrees(np.arctan2(np.einsum("...i,...i", np.cross(was, now), fore), np.einsum("...i,...i", was, now)))
        return back, little, twist * (1 if s == "r" else -1)

    def search(self, s, roots, chests, places, blades, edges, poles, grip, weight):
        """For a whole movement: how far the elbow is swung round and the blade rolled, in every picture."""
        h, g, n = self.hand[s], self.grips[grip], len(roots)
        swing, roll = np.radians(np.arange(-90, 91, 9.)), np.radians(np.arange(-180, 180, 12.))
        ground = frame(g["axis"], h["ahead"])
        arm = g["place"] - h["wrist"]
        cost = np.zeros((n, len(swing), len(roll)))
        for k in range(n):
            b = unit(blades[k])
            d0 = frame(b, edges[k]) @ ground.T
            hands = np.einsum("rij,jk->rik", R.from_rotvec(np.outer(roll, b)).as_matrix(), d0)                 # roll, 3, 3
            wrist = places[k] - hands @ arm
            _, elbow = self.elbows(h, roots[k], wrist, poles[k], swing)                                        # swing, roll, 3
            _, low = self.forearm(s, roots[k], wrist[None], elbow)
            back, little, twist = self.bent(s, low, hands[None])
            over = lambda v, most: np.maximum(v / most - .75, 0) ** 2 * 30
            c = (back / 30) ** 2 * .35 + (little - 6) ** 2 / 900 * .35 + (twist / 60) ** 2 * .3
            c += over(back, LIMIT["out"]) + over(-back, LIMIT["in_"]) + over(little, LIMIT["little"]) + over(-little, LIMIT["thumb"]) + over(np.abs(twist), LIMIT["twist"])
            c += (swing[:, None] / 1.0) ** 2 * .45 + (roll / .7) ** 2 * weight[k]
            q = np.einsum("ji,srj->sri", chests[k][0], elbow - chests[k][1])                                   # the elbow does not go into the chest
            c += np.maximum(1 - np.sqrt((q[..., 0] / 17) ** 2 + ((q[..., 1] - 2) / 14) ** 2), 0) * 12 * (np.abs(q[..., 2]) < 30)
            c += np.maximum(np.linalg.norm(wrist - roots[k], axis=1) - (h["la"] + h["lb"]) * .985, 0) ** 2 * .12
            cost[k] = c
        ds, dr = (swing[:, None] - swing[None]) ** 2 * 9, np.angle(np.exp(1j * (roll[:, None] - roll[None]))) ** 2 * 9
        best, came = cost[0], []
        for k in range(1, n):
            one = best[None] + ds[:, :, None]                                                                 # from every elbow before to every one now
            j, a = one.argmin(1), one.min(1)
            m = (a[:, None] + dr[None]).argmin(2)
            best = (a[:, None] + dr[None]).min(2) + cost[k]
            came.append((j, m))
        i, m = np.unravel_index(best.argmin(), best.shape)
        way = [(i, m)]
        for j, back_ in reversed(came):
            m = back_[i, m]
            i = j[i, m]
            way.append((i, m))
        way = np.array(way[::-1])
        smooth = lambda v: gaussian_filter1d(v, 1.3, mode="nearest") if len(v) > 3 else v
        return smooth(swing[way[:, 0]]), smooth(np.unwrap(roll[way[:, 1]]))

    @staticmethod
    def elbows(h, root, wrist, pole, swing):
        """Elbow places round the line from shoulder to wrist; 0 is towards the pole."""
        d = wrist - root
        far = np.clip(np.linalg.norm(d, axis=-1, keepdims=True), abs(h["la"] - h["lb"]) * 1.05, (h["la"] + h["lb"]) * .997)
        u = unit(d)
        pole = np.broadcast_to(np.asarray(pole, "f8"), u.shape)
        e = unit(pole - u * (pole * u).sum(-1, keepdims=True))
        f = np.cross(u, e)
        x = (h["la"] ** 2 - h["lb"] ** 2 + far ** 2) / (2 * far)
        high = np.sqrt(np.maximum(h["la"] ** 2 - x ** 2, 0))
        c, t = np.cos(swing), np.sin(swing)
        shape = (len(swing),) + (1,) * u.ndim if np.ndim(swing) else ()
        c, t = (np.reshape(q, shape) for q in (c, t))
        return root + u * far, root + u * x + (e * c + f * t) * high

    def put_arm(self, s, place, blade, edge, pole, grip, swing, roll):
        """Sets the arm for one picture; bends the wrist back where it would go too far. Returns where the fist and the handle really are."""
        h, g = self.hand[s], self.grips[grip]
        d = R.from_rotvec(unit(blade) * roll).as_matrix() @ frame(unit(blade), edge) @ frame(g["axis"], h["ahead"]).T
        root, = self.solve(f"upperarm_{s}")
        for _ in range(4):                                                            # hand and arm settle on each other
            wrist, elbow = self.elbows(h, root, np.asarray(place) - d @ (g["place"] - h["wrist"]), pole, swing)
            up, low = self.forearm(s, root, wrist, elbow)
            d = self.within(s, low, d)
        return self.finish(s, root, wrist, elbow, up, low, d, grip)

    def within(self, s, low, d):
        back, little, twist = (float(v) for v in self.bent(s, low, d))
        a, b, c = np.clip(back, -LIMIT["in_"], LIMIT["out"]), np.clip(little, -LIMIT["thumb"], LIMIT["little"]), np.clip(twist, -LIMIT["twist"] - 8, LIMIT["twist"] + 8)
        return self.posed(s, low, a, b, c) if max(abs(a - back), abs(b - little), abs(c - twist)) > .3 else d

    def posed(self, s, low, back, little, twist):
        """A hand that stands so to its forearm (the reverse of bent)."""
        h = self.hand[s]
        x, y = np.radians(back), np.radians(little)
        fore = h["ahead"] * np.cos(y) * np.cos(x) + h["palm"] * np.cos(y) * np.sin(x) + h["thumb"] * np.sin(y)      # the forearm seen from the hand
        palm = h["palm"] - h["fore"] * (h["palm"] @ h["fore"])
        way = unit(low @ h["fore"])
        goal = frame(way, R.from_rotvec(way * np.radians(twist * (1 if s == "r" else -1))).apply(low @ palm))
        return goal @ frame(fore, h["palm"]).T

    def finish(self, s, root, wrist, elbow, up, low, d, grip):
        h, g = self.hand[s], self.grips[grip]
        _, _, twist = self.bent(s, low, d)
        twist = float(twist) * (1 if s == "r" else -1)
        fore, over = low @ h["fore"], up @ h["upper"]
        up, low, hand = R.from_matrix(up), R.from_matrix(low), R.from_matrix(d)
        self.set(f"upperarm_{s}", whole=up)
        self.set(f"lowerarm_{s}", whole=low)
        for bone, part in (("twist_02", .5), ("twist_01", 1.0)):                         # the forearm turns little by little
            self.set(f"lowerarm_{bone}_{s}", whole=R.from_rotvec(fore * np.radians(twist * part)) * low)
        collar = self.fixed[f"clavicle_{s}"][1]
        q = (collar.inv() * up).as_quat()
        own = 2 * np.arctan2(q[:3] @ h["upper"], q[3])
        own = (own + np.pi) % (2 * np.pi) - np.pi
        for bone, part in (("twist_01", .85), ("twist_02", .42)):                        # the upper arm stays with the shoulder above
            self.set(f"upperarm_{bone}_{s}", whole=R.from_rotvec(over * -own * part) * up)
        self.set(f"hand_{s}", whole=hand)
        for bone, q in g["turns"].items():
            self.set(bone, q)
        return dict(fist=wrist + hand.apply(g["place"] - h["wrist"]), axis=hand.apply(g["axis"]), ahead=hand.apply(h["ahead"]), bent=self.bent(s, low.as_matrix(), d), miss=0)

    def loose_arm(self, s, wrist, pole, twist, back, grip):
        """An arm without a handle: the hand goes on in line with the forearm."""
        h = self.hand[s]
        root, = self.solve(f"upperarm_{s}")
        wrist, elbow = self.elbows(h, root, np.asarray(wrist, "f8"), pole, 0.0)
        up, low = self.forearm(s, root, wrist, elbow)
        return self.finish(s, root, wrist, elbow, up, low, self.posed(s, low, back, 4, twist), grip)

    def rows(self):
        self.solve()
        out = []
        for i, up in enumerate(self.parent):
            back = (self.whole[up] * self.r0[up]).inv() if up >= 0 else R.identity()
            out.append(np.r_[back.apply(self.at[i] - (self.at[up] if up >= 0 else 0)), (back * self.whole[i] * self.r0[i]).as_quat()])
        return np.array(out)


# --- a movement is a table of poses ---------------------------------------------------------------------------------
# hips: side, forward, up (cm from standing); lean: forward, roll, turn of the hips; chest: bend forward, turn; head: up, turn
# R: middle of the right fist; B: where the blade points; E: where its edge looks; EW: how much the edge matters
# A hand that only goes along (the free left one; the right one in the moves with along=True) is given as if she stood in REST, and turns with her chest.
# L: left wrist; LT: turn of the left forearm (+: palm down), LB: its hand bent back; LA, LE: as B and E when it holds something; RP, LP: where the elbows look; l, r: feet side, forward, lift, heel up
REST = dict(hips=(0, 0, -6), lean=(4, 0, -14), chest=(5, -12), head=(0, 0), R=(-29, 33, 101), B=(.12, .60, .79), E=(.12, .80, -.58), EW=(.15,), RP=(-.75, -.50, -.60),
            L=(25, 24, 110), LT=(-5,), LB=(8,), LA=(.1, .45, .9), LE=(-.45, .85, -.3), LP=(.50, -.75, -.43), l=(15, 16, 0, 0), r=(-19, -20, 0, 8))


def play(f, seconds, keys, breath=0.0, left=((0, "ready"),), right=((0, "sword"),), along=False):
    """keys: time (0-1) -> what differs from the key before. left, right: from when on a hand holds what."""
    now, table = dict(REST), {}
    for t, change in keys:
        now = {**now, **change}
        table[t] = dict(now)
    if len(table) > 1:                                                               # it starts and ends softly
        table |= {.35 * sorted(table)[1] * .25: table[0], 1 - .03: table[1]}
    ts = sorted(table)
    course = {k: PchipInterpolator(ts, np.array([np.ravel(table[t][k]) for t in ts], "f8")) if len(ts) > 1 else (lambda v: (lambda t: np.ravel(v).astype("f8")))(table[ts[0]][k]) for k in REST}
    frames, worst, trunks, cs = round(seconds * FPS), 0, [], []
    for n in range(frames + 1):
        t = n / frames
        c = {k: v(t) for k, v in course.items()}
        b = np.sin(2 * np.pi * t) * breath
        c["R"], c["L"] = c["R"] + [0, 0, b * 1.0], c["L"] + [0, 0, b * 1.2]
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
        speed = (course["hips"](min(t + .02, 1)) - course["hips"](max(t - .02, 0)))[1] * .5                    # the hair lags behind
        swing = (course["chest"](min(t + .03, 1)) - course["chest"](max(t - .05, 0)))[1]
        for s in "rml":
            for k in range(1, 5):
                f.set(f"hair_{s}_0{k}", turn(-np.clip(speed * 2.2, -14, 14) * k / 4 + tilt * .12, np.clip(-swing * .22, -12, 12) * k / 4, 0))
        trunks.append(dict(f.fixed))
        cs.append(c)
    return arms(f, trunks, cs, left, right, along), worst


def arms(f, trunks, cs, left, right, along):
    """Adds both arms to the trunk of every picture."""
    n = len(trunks)
    ts = np.linspace(0, 1, n)
    chests = []
    for f.fixed in trunks:
        c, = f.solve("spine_03")
        chests.append((f.whole[f.no["spine_03"]].as_matrix(), c))
    if not hasattr(f, "home"):                                                       # the first movement is the stance
        f.home = chests[0]
    get = lambda k: np.array([c[k] for c in cs])
    since = np.array([m @ f.home[0].T for m, _ in chests])
    with_chest = lambda v, place: np.einsum("nij,nj->ni", since, v - f.home[1] * place) + np.array([c for _, c in chests]) * place
    plans, fists = {}, None
    for s, kinds in (("r", right), ("l", left)):
        for kind in dict.fromkeys(k for _, k in kinds):
            grip = kind if kind in f.grips else f"{kind}_{s}"
            loose = kind in ("free", "ready")
            if kind == "second":                                                     # on the same handle, below the right hand
                places = np.array([q["fist"] + q["axis"] * (f.grips["second"]["along"] - f.grips["sword"]["along"]) for q in fists])
                blades, edges = np.array([q["axis"] for q in fists]), np.array([q["ahead"] for q in fists])
            else:
                places, blades, edges = (get(k) for k in (("R", "B", "E") if s == "r" else ("L", "LA", "LE")))
                if loose or (s == "r" and along):
                    places, blades, edges = with_chest(places, 1), with_chest(blades, 0), with_chest(edges, 0)
            roots = []
            for k in range(n):                                                       # the collarbone first: the arm hangs on it
                f.fixed = dict(trunks[k])
                f.solve()
                f.shoulder(s, places[k])
                trunks[k][f"clavicle_{s}"] = f.fixed[f"clavicle_{s}"]
                roots.append(f.solve(f"upperarm_{s}")[0])
            poles, found = np.einsum("nij,nj->ni", np.array([m for m, _ in chests]), get("RP" if s == "r" else "LP")), None      # the elbows turn with the chest
            if not loose:
                found = f.search(s, np.array(roots), chests, places, blades, edges, poles, grip, get("EW")[:, 0] if kind == "sword" else np.full(n, dict(second=.02, bow=6, hook=1).get(kind, .5)))
            sets, told = [], []
            for k in range(n):
                f.fixed = dict(trunks[k])
                if loose:
                    told.append(f.loose_arm(s, places[k], poles[k], cs[k]["LT"][0], cs[k]["LB"][0], grip))
                else:
                    told.append(f.put_arm(s, places[k], blades[k], edges[k], poles[k], grip, found[0][k], found[1][k]))
                sets.append({b: v for b, v in f.fixed.items() if b not in trunks[k] or b.startswith("clavicle_" + s)})
            plans[s, kind] = sets
            if kind == "sword":
                fists = told
                f.told = told
    out = []
    for k in range(n):
        f.fixed = dict(trunks[k])
        for s, kinds in (("r", right), ("l", left)):
            j = max(i for i, (t, _) in enumerate(kinds) if t <= ts[k] + 1e-6)
            mine = plans[s, kinds[j][1]][k]
            since = (ts[k] - kinds[j][0]) / .16
            if j and since < 1:                                                      # from one hold to the next within a moment
                mine = between(f, plans[s, kinds[j - 1][1]][k], mine, soft(since), trunks[k])
            f.fixed |= mine
        out.append(f.rows())
    return np.array(out)


def between(f, a, b, part, trunk):
    """Halfway between two arms: every bone turns on the shortest way."""
    turns, now = [], f.fixed
    for one in (a, b):
        f.fixed = {**trunk, **one}
        f.solve()
        turns.append({n: f.whole[f.no[n]] for n in one})
    f.fixed = now
    return {n: (None, Slerp([0, 1], R.concatenate([turns[0][n], turns[1][n]]))(part), None) for n in b}


def moves(f):
    two = lambda hand, blade, edge: dict(R=hand, B=blade, E=edge)
    return dict(
        Stance=play(f, 3.0, [(0, {})], breath=1.0),
        SlashA=play(f, .90, [(0, {}), (.20, dict(hips=(-4, -6, -8), lean=(-2, 2, -26), chest=(-6, -34), R=(-40, 0, 160), B=(-.15, -.55, .80), E=(-.35, .75, .45), EW=(.3,), RP=(-.9, -.25, -.35), L=(22, 38, 120), LT=(50,), r=(-19, -20, 0, 0))),
                               (.34, dict(hips=(2, 12, -12), lean=(10, 0, 4), chest=(8, 10), R=(-12, 54, 134), B=(-.05, .62, .78), E=(.60, .55, -.55), EW=(.9,), RP=(-.8, -.2, -.6), L=(33, 16, 112), LT=(10,), l=(16, 34, 0, 0), r=(-19, -20, 0, 20))),
                               (.45, dict(hips=(4, 18, -15), lean=(16, -2, 18), chest=(12, 34), R=(18, 50, 98), B=(.66, .74, -.10), E=(.55, -.45, -.70), RP=(-.6, -.1, -.8), L=(36, 10, 108), LT=(0,), r=(-18, -16, 0, 32))),
                               (.60, dict(R=(27, 38, 90), B=(.90, .34, -.26), E=(.25, -.80, -.55), EW=(.4,))),
                               (1, REST)]),
        SlashB=play(f, .85, [(0, dict(hips=(4, 14, -12), lean=(10, 0, 16), chest=(8, 30), R=(25, 37, 96), B=(.88, .40, -.10), E=(.25, -.80, -.55), RP=(-.6, -.1, -.8), L=(36, 10, 108), LT=(0,), l=(16, 34, 0, 0), r=(-18, -16, 0, 26))),
                               (.18, dict(hips=(5, 8, -11), lean=(4, 0, 24), chest=(2, 42), R=(25, 26, 122), B=(.68, -.42, .60), E=(.30, .60, .25), EW=(.2,), RP=(-.5, .4, -.7), L=(30, 20, 112))),
                               (.34, dict(hips=(0, 20, -13), lean=(10, 0, 0), chest=(8, -4), R=(2, 58, 124), B=(.48, .84, .25), E=(-.80, .55, -.20), EW=(.9,), RP=(-.8, .1, -.6), L=(33, 14, 114), LT=(10,), r=(-20, 8, 5, 20))),
                               (.47, dict(hips=(-4, 26, -13), lean=(10, 2, -20), chest=(6, -34), R=(-44, 42, 126), B=(-.55, .80, .22), E=(-.80, -.50, -.15), RP=(-.7, -.4, -.6), L=(36, 10, 116), LT=(20,), r=(-22, 40, 0, 0), l=(16, 30, 0, 18))),
                               (.62, dict(R=(-52, 26, 122), B=(-.88, .36, .30), E=(-.40, -.85, -.10), EW=(.4,))),
                               (1, {**REST, "hips": (0, 20, -6), "l": (15, 30, 0, 8), "r": (-19, 4, 0, 0)})]),
        SlashC=play(f, 1.15, [(0, dict(l=(15, 16, 0, 0))), (.26, dict(hips=(0, -4, 8), lean=(-10, 0, -6), chest=(-16, -8), head=(6, 0), **two((-6, 12, 178), (.02, -.62, .78), (0, .75, .60)), EW=(.6,), RP=(-.95, .25, -.1), L=(6, 12, 168), LP=(.95, .25, -.1), l=(14, 26, 20, 10), r=(-16, -10, 0, 34))),
                                (.38, dict(hips=(0, 24, 0), lean=(12, 0, 0), chest=(12, 0), **two((-5, 54, 152), (.0, .42, .91), (0, .90, -.42)), EW=(1,), L=(8, 44, 142), RP=(-.9, .0, -.45), LP=(.9, .0, -.45), l=(15, 58, 6, 0), r=(-17, -6, 0, 42))),
                                (.50, dict(hips=(0, 36, -28), lean=(26, 0, 0), chest=(22, 0), head=(6, 0), **two((-4, 74, 84), (.0, .96, .10), (0, .05, -1)), L=(10, 62, 88), RP=(-.9, -.2, -.5), LP=(.9, -.2, -.5), l=(15, 66, 0, 0), r=(-18, -14, 0, 46))),
                                (.68, dict(L=(24, 30, 104), **two((-4, 72, 76), (.0, .97, -.10), (0, -.1, -1)))),
                                (1, {**REST, "hips": (0, 20, -6), "l": (15, 40, 0, 0), "r": (-19, -2, 0, 8)})], left=((0, "ready"), (.10, "second"), (.72, "ready"))),
        Shoot=play(f, 1.25, [(0, {}), (.18, dict(hips=(-2, -2, -5), lean=(0, 0, -44), chest=(0, -22), L=(6, 58, 138), LA=(0, .04, 1), LE=(0, 1, -.04), LP=(.7, .1, -.7), R=(0, 46, 136), B=(.1, .05, .99), E=(.5, .86, 0), RP=(-.8, -.3, -.1), l=(13, 20, 0, 0), r=(-16, -24, 0, 0))),
                               (.52, dict(lean=(-2, 0, -52), chest=(-4, -30), L=(4, 62, 143), R=(-7, 6, 149), B=(.12, 0, .99), E=(.3, .95, 0), RP=(-.9, -.35, .15))),
                               (.60, {}),
                               (.66, dict(R=(-22, -8, 147), E=(-.2, .9, .3), chest=(-3, -34))),
                               (.80, dict(L=(8, 58, 138))), (1, REST)], left=((0, "bow"),), right=((0, "hook"),)),
        Throw=play(f, .80, [(0, {}), (.26, dict(hips=(-4, 0, -8), lean=(4, 0, -34), chest=(6, -34), L=(-16, 34, 122), LA=(-.35, .30, .88), LE=(-.85, .40, -.3), LP=(.7, .3, -.6), R=(-42, 10, 98), l=(16, 22, 0, 0))),
                              (.42, dict(hips=(2, 10, -9), lean=(8, 0, 6), chest=(4, 16), L=(36, 62, 136), LA=(.45, .45, .77), LE=(.5, .80, -.2), LP=(.7, -.1, -.7), LT=(40,), LB=(0,), R=(-42, 4, 94), l=(16, 32, 0, 0), r=(-19, -18, 0, 22))),
                              (.55, dict(L=(46, 36, 134), LE=(.85, .5, .1), chest=(4, 24))), (1, REST)], left=((0, "crescent"), (.44, "free"), (.75, "ready")), along=True),
        Dash=play(f, .55, [(0, {}), (.22, dict(hips=(0, 16, -30), lean=(30, 0, 0), chest=(16, 0), head=(4, 0), R=(-44, 4, 96), B=(-.45, .72, .52), E=(-.1, .5, -.8), RP=(-.5, -.85, .1), L=(38, -12, 92), LT=(20,), LP=(.5, -.85, .1), l=(13, 52, 0, 0), r=(-14, -52, 0, 55))),
                             (.62, {}), (1, REST)], left=((0, "free"),), along=True),
        Hurt=play(f, .50, [(0, {}), (.22, dict(hips=(0, -12, -12), lean=(-10, 3, 8), chest=(-20, 16), head=(-8, 8), R=(-44, 16, 98), L=(33, 26, 124), LT=(30,), LB=(20,), r=(-19, -34, 0, 0))), (1, REST)], left=((0, "free"),), along=True),
        Death=play(f, 1.6, [(0, {}), (.14, dict(hips=(0, -8, -12), lean=(-6, 2, 0), chest=(-16, 6), head=(-12, 0), R=(-40, 18, 92), L=(33, 22, 116), LT=(30,))),
                              (.40, dict(hips=(0, -6, -48), lean=(10, 0, -4), chest=(14, -4), head=(-16, 6), R=(-36, 20, 56), B=(-.40, .85, -.20), E=(-.2, -.2, -1), L=(28, 26, 92), LT=(50,), l=(13, -44, 2, 82), r=(-16, -48, 2, 82))),
                              (.66, dict(hips=(2, 6, -66), lean=(56, 2, -8), chest=(16, -4), head=(-24, 14), R=(-38, 62, 22), B=(-.55, .83, -.02), L=(30, 30, 122), l=(14, -66, 2, 86), r=(-16, -70, 2, 86))),
                              (.84, dict(hips=(4, 14, -78), lean=(82, 2, -8), chest=(2, 0), head=(-10, 40), R=(-42, 66, 9), B=(-.60, .80, .0), L=(40, 15, 128))),
                              (1, dict(hips=(4, 15, -79), head=(-4, 50)))], left=((0, "free"),)))


def walks(f):
    """The plain figure's own walks, with her sword in the hand: the arm swings less, the blade stays clear of her legs."""
    path, out = HERE / "Saved/warrior/walks.json", {}
    if not path.exists():
        print("Saved/warrior/walks.json is missing: no walking with the sword")
        return out
    data = json.loads(path.read_text())
    rest = np.array([f.r0[i].as_quat() for i in range(len(f.names))])
    for name, walk in data["walks"].items():
        trunks, cs, frames = [], [], walk["local"]
        for row in frames:
            have = {n: r for n, r in zip(data["names"], row) if r is not None and n in f.no}
            whole, at = [None] * len(f.names), [None] * len(f.names)                     # exactly as Unreal plays it on her bones: turns of the plain figure, lengths of her own
            for i in f.order:
                u, n = f.parent[i], f.names[i]
                back = f.r0[u].inv() if u >= 0 else R.identity()
                own = R.from_quat(have[n][3:7]) if n in have and n != "root" else back * f.r0[i]
                place = back.apply(f.p0[i] - (f.p0[u] if u >= 0 else 0))
                if n == "pelvis":
                    place = place + np.array(have[n][:3]) - np.array(data["ref"][data["names"].index(n)][:3])
                whole[i], at[i] = (own, place) if u < 0 else (whole[u] * own, at[u] + whole[u].apply(place))
            f.start()
            for i, n in enumerate(f.names):
                f.set(n, whole=whole[i] * f.r0[i].inv(), place=at[i])
            trunks.append(dict(f.fixed))
            g, h = f.grips["sword"], f.hand["r"]
            k = f.no["hand_r"]
            cs.append(dict(R=at[k] + (whole[k] * f.r0[k].inv()).apply(g["place"] - h["wrist"]), L=at[f.no["hand_l"]], chest=at[f.no["spine_03"]], turned=(whole[f.no["spine_03"]] * f.r0[f.no["spine_03"]].inv()).as_matrix()))
        out[name] = with_sword(f, name, trunks, cs)
    return out


CARRY = dict(Walk=((-31, 17, 91), (-.22, .86, -.46), .45), Run=((-34, 20, 101), (-.30, .88, -.30), .55), Jump=((-38, 16, 108), (-.45, .80, -.25), .5), Fall=((-42, 14, 112), (-.50, .80, -.15), .5))      # right fist, blade, part of the plain figure's swing


def with_sword(f, name, trunks, cs):
    n = len(trunks)
    plain = np.array([c["R"] - c["chest"] for c in cs])
    chest = np.array([c["chest"] for c in cs])
    drop = [b for b in f.names if b.endswith("_r") and any(k in b for k in ("arm", "hand", "index", "middle", "ring", "pinky", "thumb"))]
    place, blade, swing = CARRY[name]
    places = chest + np.array(place) - f.p0[f.no["spine_03"]] + (plain - plain.mean(0)) * swing
    step = (plain - plain.mean(0))[:, 1] / 30                                              # the tip nods with the arm
    blades = np.array([unit(np.array(blade) + [0, 0, .25 * v]) for v in step])
    roots, pole, edge = [], (-.55, -.80, -.25), (.1, -.3, -1.)
    for k, t in enumerate(trunks):
        for b in f.names:
            if "twist" in b or b in drop:
                t.pop(b, None)
        f.fixed = t
        f.solve()
        f.shoulder("r", places[k])
        roots.append(f.solve("upperarm_r")[0])
    loop = name != "Jump"
    order = np.tile(np.arange(n), 3) if loop else np.arange(n)                             # three rounds: the middle one begins as it ends
    many = lambda v: np.tile(v, (len(order), 1))
    found = f.search("r", np.array(roots)[order], [(cs[k]["turned"], cs[k]["chest"]) for k in order], places[order], blades[order], many(edge), many(pole), "sword", np.full(len(order), .1))
    found = [v[n:2 * n] if loop else v for v in found]
    out = []
    for k, t in enumerate(trunks):
        f.fixed = t
        f.put_arm("r", places[k], blades[k], edge, pole, "sword", found[0][k], found[1][k])
        out.append(f.rows())
    return np.array(out)


def held(f):
    """How the weapons sit in the hands, in the axes of the hand bones: a place, and the directions of the weapon's own axes."""
    out = {}
    for name, s in (("sword", "r"), ("bow", "l"), ("crescent", "l")):
        g, h, i = f.grips[name], f.hand[s], f.no[f"hand_{s}"]
        up = g["axis"]
        right = -h["ahead"]                                                        # the cutting edge lies on the weapon's left; the string of the bow looks at the archer
        right = unit(right - up * (right @ up))
        back = f.r0[i].inv()
        out[name] = dict(bone=f"hand_{s}", place=back.apply(g["place"] - g["axis"] * g["along"] - f.p0[i]).tolist(), up=back.apply(up).tolist(), right=back.apply(right).tolist())
    return out


def main():
    f = Fighter()
    made = moves(f)
    (HERE / "Saved/warrior").mkdir(parents=True, exist_ok=True)
    for n, (rows, worst) in made.items():
        print(f"{n}: {len(rows) - 1} pictures, {(len(rows) - 1) / FPS:.2f} s, a foot misses its place by at most {worst:.1f} cm")
    whole = {n: r for n, (r, _) in made.items()} | walks(f)
    (HERE / "Saved/warrior/Princess.json").write_text(json.dumps(dict(bones=f.names, fps=FPS, moves={n: np.round(r, 5).tolist() for n, r in whole.items()})))
    (HERE / "Saved/warrior/held.json").write_text(json.dumps(held(f)))


if __name__ == "__main__":
    main()
