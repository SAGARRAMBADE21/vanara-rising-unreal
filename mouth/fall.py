"""The valley mouth, step 4: boulders along the way from the valley to the spot. They fall and roll like all others (corner/fall.py) and get rarer towards the valley.
blender -b --python mouth/fall.py -> mouth/rocks.json: [rock, u, v, z (metres of the spot), quaternion x y z w, size]"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
code = open(os.path.join(ROOT, "corner", "fall.py"), encoding="utf8").read()
a, b = code.index("    gy, gx = np.gradient(z); steep"), code.index("E_ = 150 if PART")
code = code[:a] + '''    line = np.array([(X_0 - p["x"], Y_0 - p["y"], p["width"]) for p in json.load(open(os.path.join(ROOT, "mouth/river.json")))])[::-1]
    river = lambda x, y: abs(y - np.interp(x, line[:, 0], line[:, 1])) - np.interp(x, line[:, 0], line[:, 2]) / 2      # metres to the water
    heaps = 0
    while heaps < 22:
        cx, cy = u(X0 + 12, X1 - 12), u(Y0 + 12, Y1 - 12); d = river(cx, cy)
        if d < 5 or rng.random() > (1 - (cx - X0) / (X1 - X0)) ** 1.3 * (1.0 if d < 40 else .55): continue
        big = u(3.0, 7.5) * (1.1 - .45 * (cx - X0) / (X1 - X0)); drop(pick(CLOSED), cx, cy, big, 0); heaps += 1
        for n_, low, high, off, up in ((rng.integers(0, 3), .45, .75, .8, 1), (rng.integers(2, 6), .14, .4, .9, 1.5)):
            for _ in range(n_):
                w = u(0, 6.283); q = big * u(.6, off + .3); drop(pick(CLOSED), cx + q * math.cos(w), cy + q * math.sin(w), big * u(low, high), u(0, up), False)
        for _ in range(rng.integers(3, 8)):
            w = u(0, 6.283); q = big * u(.5, 1.3); drop(pick(SMALL), cx + q * math.cos(w), cy + q * math.sin(w), u(.3, .9), u(0, 1), False)
    for _ in range(70):                                                    # single stones at the water
        x, side = u(X0 + 5, X1 - 6), rng.choice((-1, 1)); drop(pick(SMALL), x, np.interp(x, line[:, 0], line[:, 1]) + side * (np.interp(x, line[:, 0], line[:, 2]) / 2 + u(.3, 5)), u(.3, 1.2), .2, False)
''' + code[b:]
for was, now in (('"Saved/corner_z.npy"', '"Saved/mouth/z.npy"'), ('"tower": 3}', '"tower": 3, "way": 21}'), ('"tower": (-20, 48, -62, -8)}', '"tower": (-20, 48, -62, -8), "way": (118, 372, -110, 110)}'),
                 ('"corner/rocks%s.json" % (PART and "_" + PART)', '"mouth/rocks.json"'), ('"Saved/corner/fall%s.blend" % PART', '"Saved/mouth/fall.blend"')):
    if code.count(was) != 1:
        raise RuntimeError("corner/fall.py has changed: " + was)
    code = code.replace(was, now)
sys.argv = ["blender", "--", "way"]
import json
g = json.load(open(os.path.join(ROOT, "mouth", "ground.json")))
exec(compile(code, "fall.py", "exec"), dict(__name__="fall", __file__=os.path.join(ROOT, "corner", "fall.py"), X_0=g["x0"], Y_0=g["y0"]))
