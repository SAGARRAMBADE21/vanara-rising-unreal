"""The test spot, step 4: the scanned rocks fall on the land and roll until they lie. Blender's rigid bodies, so nothing hangs in the air and heaps rest on each other.
blender -b --python corner/fall.py [-- north|south|tower] -> corner/rocks.json, or rocks_north.json / rocks_south.json for the hills behind, rocks_tower.json for the heap at the foot of the rock tower: [rock, x, y, z (metres), quaternion x y z w, size]"""
import json, math, os, sys
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
z = np.load(os.path.join(ROOT, "Saved/corner_z.npy")); H = 504
rocks = json.load(open(os.path.join(ROOT, "Saved/corner/rocks_mesh.json"))); PART = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else ""; rng = np.random.default_rng({"": 5, "north": 11, "south": 12, "tower": 3}[PART])
X0, X1, Y0, Y1 = {"": (-62, 62, -62, 62), "north": (-125, 75, -165, -12), "south": (-75, 105, 14, 150), "tower": (-20, 48, -62, -8)}[PART]      # metres of land
g = z[H + Y0:H + Y1 + 1, H + X0:H + X1 + 1]; n, rows = X1 - X0 + 1, Y1 - Y0 + 1
V = [(x + X0, -(y + Y0), float(g[y, x])) for y in range(rows) for x in range(n)]; F = [(y * n + x, (y + 1) * n + x, (y + 1) * n + x + 1, y * n + x + 1) for y in range(rows - 1) for x in range(n - 1)]
me = bpy.data.meshes.new("land"); me.from_pydata(V, [], F); land = bpy.data.objects.new("land", me); sc.collection.objects.link(land)
bpy.ops.rigidbody.world_add(); sc.rigidbody_world.substeps_per_frame = 12; sc.rigidbody_world.solver_iterations = 25
def body(o, kind, shape, mass=1.0):
    bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.rigidbody.object_add(type=kind); b = o.rigid_body
    b.collision_shape = shape; b.friction = 1.0; b.restitution = 0.0; b.use_margin = True; b.collision_margin = 0.02; b.mass = mass
    if kind == "ACTIVE": b.linear_damping, b.angular_damping = .25, .55
    o.select_set(False)
body(land, "PASSIVE", "MESH")
at = lambda x, y: float(z[int(round(y)) + H, int(round(x)) + H])
meshes = {}
ways = np.random.default_rng(1).standard_normal((160, 3))
for k, r in rocks.items():                                                 # only the outermost points are needed for the fall
    v = np.array(r["v"]); m = bpy.data.meshes.new(k); m.from_pydata([(a, -b, c) for a, b, c in v[np.unique((v @ ways.T).argmax(0))]], [], []); meshes[k] = (m, np.ptp(v, axis=0), v.mean(0))
CLOSED = [k for k in meshes if k.startswith(("Mossy_Forest_Boulder", "Nordic_Beach", "Tundra"))]; SMALL = [k for k in meshes if k.startswith("rock_moss")]; OLD = []                          # the orange sandstone blocks of the valley do not fit to grey granite
print("closed", CLOSED, "small", len(SMALL), "old", OLD)
made = []
def drop(kind, x, y, long_, up, flat=True):
    """long_: longest side in metres; up: height of the fall."""
    m, d, c = meshes[kind]; s = long_ / d.max(); o = bpy.data.objects.new("r%03d" % len(made), m); sc.collection.objects.link(o); o.scale = (s, s, s); o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = Quaternion((0, 0, 1), rng.uniform(0, 6.283)) @ Quaternion((1, 0, 0), rng.normal(0, .16 if flat else 1.6)) @ Quaternion((0, 1, 0), rng.normal(0, .16 if flat else 1.6))
    o.location = (x, -y, at(x, y) + long_ * .45 + up); bpy.context.view_layer.update(); body(o, "ACTIVE", "CONVEX_HULL", max(.05, long_ ** 3 * .4)); made.append((o, kind, s)); return o
pick = lambda a: a[rng.integers(len(a))]
u = lambda a, b: float(rng.uniform(a, b))
if PART == "tower":                                                           # the big scanned cliff stands; what lies already stays where it is, new rocks fall round its foot
    TOWER = json.load(open(os.path.join(ROOT, "corner/tower.json"))); r, (tx, ty, tz, turn, ts) = rocks[TOWER["kind"]], TOWER["at"]
    def fixed(name, r, place, shape):
        m = bpy.data.meshes.new(name); m.from_pydata([(a, -b, c) for a, b, c in r["v"]], [], np.array(r["f"]).reshape(-1, 3).tolist()); o = bpy.data.objects.new(name, m); sc.collection.objects.link(o); o.matrix_world = place; bpy.context.view_layer.update(); body(o, "PASSIVE", shape)
    fixed("tower", r, Matrix.Translation((tx, -ty, tz)) @ Matrix.Rotation(-math.radians(turn), 4, "Z") @ Matrix.Scale(ts, 4), "MESH")
    for f in ("rocks", "rocks_north"):
        for i, (k, x, y, h, qx, qy, qz, qw, s) in enumerate(json.load(open(os.path.join(ROOT, f"corner/{f}.json")))):
            if X0 < x < X1 and Y0 < y < Y1: fixed(f"{f}{i}", rocks[k], Matrix.Translation((x, -y, h)) @ Quaternion((qw, -qx, qy, -qz)).to_matrix().to_4x4() @ Matrix.Scale(s, 4), "CONVEX_HULL")
    for n_, low, high, off, up in ((9, 2.6, 5.0, 2.2, .5), (24, .9, 2.4, 2.0, 1.5), (34, .3, .95, 2.6, 1.0)):
        for _ in range(n_):
            a = u(0, 6.283); c, s_ = math.cos(math.radians(turn)), math.sin(math.radians(turn)); reach = 1 / math.hypot(math.cos(a) / 9.2, math.sin(a) / 6.4) + abs(rng.normal(0, off)); lx, ly = reach * math.cos(a), reach * math.sin(a)
            drop(pick(CLOSED if low > .5 else SMALL), tx + lx * c - ly * s_, ty + lx * s_ + ly * c, u(low, high), up, low > 2)
elif not PART:
    # the giants: a heap on the south bank, a block as big as a house in the north, three in the water
    for x, y, l, up in ((6, 13, 8.5, 0), (15, 17, 7.5, 1), (-3, 17, 7.0, 1), (9, 21, 8.0, 5), (2, 24, 6.0, 7), (22, 13, 5.5, 1), (-13, 14, 6.0, 0), (-20, 18, 7.0, 1), (-9, 23, 6.5, 6), (28, 20, 7.0, 2),
                        (-19, -15, 8.0, 0), (-26, -19, 6.0, 1), (-13, -19, 5.0, 3), (17, -15, 4.6, 0), (27, -17, 6.5, 0), (-9, .5, 4.6, 0), (4, -2.5, 3.4, 0), (20, 1.5, 5.0, 0), (-25, 3, 3.8, 0)):
        drop(pick(CLOSED), x + u(-1, 1), y + u(-1, 1), l * u(.92, 1.08), up)
    big = len(made)
    # middle ones round the giants and along the water
    for _ in range(46):
        o = made[rng.integers(big)][0]; a = u(0, 6.283); r = u(3.5, 7); x, y = o.location.x + r * math.cos(a), -o.location.y + r * math.sin(a)
        if abs(x) < 40 and abs(y) < 34: drop(pick(CLOSED + OLD), x, y, u(.9, 2.6) if rng.random() < .75 else u(2.4, 3.6), u(0, 3), False)
    for _ in range(60):
        x, s = u(-34, 34), 1 if rng.random() < .5 else -1; drop(pick(SMALL + OLD), x, s * u(3.5, 9), u(.35, 1.25), u(0, 1), False)
    for _ in range(40):
        o = made[rng.integers(big)][0]; a = u(0, 6.283); r = u(2.5, 5); x, y = o.location.x + r * math.cos(a), -o.location.y + r * math.sin(a)
        if abs(x) < 42 and abs(y) < 38: drop(pick(SMALL), x, y, u(.3, .95), u(0, 3), False)
else:                                                                      # the hills are heaps of boulders: big ones first, smaller ones fall between them
    gy, gx = np.gradient(z); steep = np.degrees(np.arctan(np.hypot(gx, gy))); near = lambda x, y: steep[int(y) + H - 4:int(y) + H + 5, int(x) + H - 4:int(x) + H + 5].mean()
    for want, low, high, up in ((95, 4.5, 9.5, 0), (150, 1.6, 4.5, 4)):
        got = 0
        while got < want:
            x, y = u(X0 + 8, X1 - 8), u(Y0 + 8, Y1 - 8)
            if abs(x) < 34 and abs(y) < 31 or abs(y) < 16 or near(x, y) < rng.uniform(11, 24): continue
            drop(pick(CLOSED), x, y, low + (high - low) * rng.beta(1.4, 2.4), u(0, 1 + up), up == 0); got += 1
E_ = 150 if PART else 170; sc.frame_end = E_; sc.rigidbody_world.point_cache.frame_end = E_
for f in range(1, E_ + 1):
    sc.frame_set(f)
    if f == E_ - 8: before = [o.matrix_world.translation.copy() for o, *_ in made]
out, moving, lost = [], 0, 0
for (o, k, s), b in zip(made, before):
    m = o.matrix_world; t = m.translation; q = m.to_quaternion()
    if t.z < -8 or not (X0 + 3 < t.x < X1 - 3 and Y0 + 3 < -t.y < Y1 - 3): lost += 1; continue
    if (t - b).length > .06: moving += 1
    t = t.copy(); t.z -= .035 * s * meshes[k][1].max()                     # a little into the soft ground
    out.append([k, round(t.x, 3), round(-t.y, 3), round(t.z, 3), round(-q.x, 5), round(q.y, 5), round(-q.z, 5), round(q.w, 5), round(s, 4)])
json.dump(out, open(os.path.join(ROOT, "corner/rocks%s.json" % (PART and "_" + PART)), "w")); print("lying", len(out), "still moving", moving, "lost", lost, "size", round(max(r[8] for r in out), 1))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "Saved/corner/fall%s.blend" % PART))
