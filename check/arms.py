"""Do her arms jump, and do her wrists stay human? python check/arms.py   (reads Saved/warrior/Princess.json, a second)

Prints for every movement the largest turn of each arm bone from one picture to the next, in degrees, and when. Above about 80 something flips (the left arm in the dash reaches 73)."""
import json

import numpy as np
from scipy.spatial.transform import Rotation as R

data = json.load(open("Saved/warrior/Princess.json"))
names = data["bones"]
for move, rows in data["moves"].items():
    rows, told = np.array(rows), []
    for s in "rl":
        for bone in ("upperarm", "lowerarm", "hand"):
            q = R.from_quat(rows[:, names.index(f"{bone}_{s}"), 3:])
            step = np.degrees((q[:-1].inv() * q[1:]).magnitude())
            told.append(f"{bone}_{s} {step.max():3.0f} at {step.argmax() / max(len(step), 1):.2f}")
    print(f"{move:8s}", " | ".join(told))
