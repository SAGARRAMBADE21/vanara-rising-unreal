"""How the elf sits on the unicorn: python figure/ride.py -> Saved/unicorn/ride.json, for figure/unicorn.py.
Uses the tools of figure/swim.py with her own bones, read from ../sources/elf/elf_bones.glb. The seat is at height 0:
in the game her mesh hangs on the unicorn's saddle bone. Her train lies over its back and falls down behind."""
import json
import struct
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R

import swim
from swim import PARENT, SPINE, X, Y, Z, blend, turn

HERE = Path(__file__).resolve().parents[1]


def her_bones():
    """Local and whole places of her bones; the file has y and z swapped, and metres."""
    data = open(HERE.parent / "sources/elf/elf_bones.glb", "rb")
    head = data.read(20)
    nodes = json.loads(data.read(struct.unpack("<I", head[12:16])[0]))["nodes"]
    swap = np.eye(3)[[0, 2, 1]]
    local, whole, up = {}, {}, {}
    for n in nodes:
        for c in n.get("children", []):
            up[nodes[c]["name"]] = n["name"]
    for n in nodes:
        if "translation" in n:
            local[n["name"]] = (swap @ np.array(n["translation"]) * 100, R.from_matrix(swap @ R.from_quat(n["rotation"]).as_matrix() @ swap))
    for n in [n["name"] for n in nodes if n["name"] in local]:
        p, r = local[n]
        whole[n] = (whole[up[n]][0] + whole[up[n]][1].apply(p), whole[up[n]][1] * r) if n in up else (p, r)
    return local, whole, up


swim.local, swim.rest, up = her_bones()
local, rest = swim.local, swim.rest
TRAIN = [f"train_{c}" for c in "abcdefgh"]
SEAT = 11.0                                                       # her hips above the back of the unicorn
CHAINS = ("a", "b", "c", "d", "e", "f", "g", "h")


def start_angles():
    """For every chain and piece of the train: how far it is lifted backwards, and turned outwards. Fitted to the unicorn by figure/ride_fit.py."""
    out = np.zeros((8, 4, 2))
    for i, c in enumerate(CHAINS):
        a = rest[f"train_{c}_01"][0] - rest["pelvis"][0]
        behind = np.clip(-a[1] / (np.hypot(a[0], a[1]) + 1e-6), 0, 1)
        for j in range(4):
            out[i, j] = ((88, 84, 62, 25)[j] * behind + (25, 12, 4, 0)[j] * (1 - behind), np.sign(a[0]) * (1 - behind) * (30, 14, 4, 0)[j])
    return out


FITTED = HERE / "figure/ride_train.json"


def begins(hips_turn):
    """Where each chain of the train begins while she sits, seen from the hips: standing it hangs a hand below them, which would be
    inside the unicorn; so it moves up under the leaves of her belt."""
    out = []
    for c in CHAINS:
        a = rest[f"train_{c}_01"][0] - rest["pelvis"][0]
        behind = np.clip(-a[1] / (np.hypot(a[0], a[1]) + 1e-6), 0, 1)
        shift = np.array([np.sign(a[0]) * 5 * (1 - behind), -5 * behind, 10 + 8 * behind])
        out.append(local[f"train_{c}_01"][0] + hips_turn.inv().apply(shift))
    return np.array(out)


def seat(t, much, angles=None):
    """much: 0 calm, 1 in a gallop: she leans forward and rises and falls against the back of the unicorn."""
    pose = swim.Pose()
    w = 2 * np.pi * t
    lean = 4 + 20 * much
    pose.set("pelvis", turn(X, -lean * .6 + 3 * much * np.sin(w)), np.array((0, 0, SEAT + 5 * much * (1 + np.sin(w + .6)) + .5 * np.sin(w))))
    for i, b in enumerate(SPINE):
        k = (i + 1) / 5
        pose.set(b, turn(X, -lean * (.6 + .4 * k) + 4 * much * np.sin(w - .5 * k) + (1 - much) * 1.0 * np.sin(w - k)))
    chest = pose.way["spine_05"] * rest["spine_05"][1].inv()
    face = turn(X, -2 + 2 * much * np.sin(w - 1))
    for b, k in (("neck_01", .35), ("neck_02", .65), ("head", 1.0)):
        pose.set(b, blend(chest, face, k))
    for s, out in (("l", 1), ("r", -1)):
        pose.set(f"clavicle_{s}", chest * turn(Y, -out * 2))
        shoulder = pose.at[f"clavicle_{s}"] + pose.way[f"clavicle_{s}"].apply(local[f"upperarm_{s}"][0])
        hands = np.array((out * 9, 40 + 9 * much, 26 + 6 * much + 3 * much * np.sin(w + 1)))                  # in the mane
        low = pose.limb(f"upperarm_{s}", f"lowerarm_{s}", f"hand_{s}", hands, np.array((out * .8, -.5, -.6)))
        pose.set(f"hand_{s}", low * turn(X, -10))
        hip = pose.at["pelvis"] + pose.way["pelvis"].apply(local[f"thigh_{s}"][0])
        foot = np.array((out * 37, 6 - 12 * much, -60 + 9 * much + 2 * much * np.sin(w)))
        pose.limb(f"thigh_{s}", f"calf_{s}", f"foot_{s}", foot, np.array((out * .75, 1.0, .35)))
        pose.set(f"foot_{s}", turn(Z, -out * 14) * turn(X, 6))
        pose.set(f"ball_{s}", turn(Z, -out * 14) * turn(X, 4))
    got = pose.out()
    # the train lies on the back and falls over the croup; in a gallop the wind lifts it
    if angles is None:
        angles = np.array(json.loads(FITTED.read_text())) if FITTED.exists() else start_angles()
    hips_turn = pose.way["pelvis"]
    first = begins(hips_turn)
    for i, c in enumerate(CHAINS):
        mother = hips_turn
        for j in range(4):
            name = f"train_{c}_0{j + 1}"
            flow = much * (7 * np.sin(w - .7 * j) + 11) + (1 - much) * .8 * (1 + np.sin(w - .7 * j))         # only ever away from the back
            mine = turn(Y, angles[i, j, 1]) * turn(X, -(angles[i, j, 0] + flow)) * rest[name][1]
            got[name] = np.r_[first[i] if j == 0 else local[name][0], (mother.inv() * mine).as_quat()]
            mother = mine
    return got


if __name__ == "__main__":
    (HERE / "Saved/unicorn").mkdir(parents=True, exist_ok=True)
    swim.save((("RideCalm", lambda t: seat(t, 0.0), 3.0), ("RideFast", lambda t: seat(t, 1.0), .5)), HERE / "Saved/unicorn/ride.json")
