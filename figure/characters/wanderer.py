"""2. The old mountain wanderer: wool coat, turban, grey beard, a blanket over the shoulder and a long stick."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from people import *
OUT = sys.argv[sys.argv.index("--") + 1]
H = start()
b, rig, P = human(H, "wanderer", dict(gender=1.0, age=.86, muscle=.52, weight=.44, height=.62, proportions=.6, race=dict(asian=.36, caucasian=.50, african=.14)),
    targets=[("nose-scale-vert-incr", .4), ("nose-hump-incr", .55), ("l-cheek-bones-incr", .6), ("r-cheek-bones-incr", .6), ("l-cheek-volume-decr", .5), ("r-cheek-volume-decr", .5), ("head-age-incr", .5), ("eyebrows-angle-down", .2)],
    skin="old_asian_male", clothes=["male_casualsuit05", "shoes01"], brows="eyebrow006", lashes="eyelashes01")
relax(rig, spread=16, step_=1.0, turn_head=14, nod=2, right=((.42, -.30, -1), (.05, -1, .02)), grip=2.0)
strip_hidden(b, P); suit, shoes = P["male_casualsuit05"], P["shoes01"]
for o in [b, suit, shoes] + [P[k] for k in ("high-poly", "eyebrow006", "eyelashes01", "teeth_base")]: bake(o)
skin(b, "old_asian_male", tint=(.80, .68, .58), rough=.52, dirt=.18, sat=.80); subsurf(b)
J = {k: np.array(rig.matrix_world @ rig.pose.bones[k].head) for k in ("neck01", "head", "upperarm01.L", "upperarm01.R", "wrist.R", "wrist.L", "finger3-1.R", "finger2-1.R", "finger5-1.R", "finger3-3.R", "upperleg01.L", "lowerleg01.L", "lowerleg01.R", "foot.L", "foot.R", "eye.L", "eye.R", "oris05", "oris01", "jaw", "spine03")}
print({k: v.round(3).tolist() for k, v in J.items()})
me = suit.data; me.materials.clear()
me.materials.append(garment("coat", "male_casualsuit05", srgb(92, 70, 50), .045, 1.0, rough=.95, weave=260, dusty=.25, wear=.5))
me.materials.append(garment("under", "male_casualsuit05", srgb(176, 160, 128), .07, .45, dusty=.25))
me.materials.append(garment("pants", "male_casualsuit05", srgb(104, 92, 74), .13, .55, dusty=.3, low=.5))
uv = me.uv_layers.active.data
# loose pieces: coat, shirt front, trousers by their place in the picture
im = picture(next(p for p in (DATA / "clothes/male_casualsuit05").iterdir() if "diffuse" in p.name)); W, Hh = im.size; px = np.empty(W * Hh * 4, np.float32); im.pixels.foreach_get(px); px = px.reshape(Hh, W, 4)
for q in me.polygons:
    u = sum((uv[i].uv for i in q.loop_indices), Vector((0, 0))) / q.loop_total; x, y = int(u.x % 1 * (W - 1)), int(u.y % 1 * (Hh - 1)); c = px[max(0, y - 14):y + 15, max(0, x - 14):x + 15, :3].mean((0, 1))
    q.material_index = 2 if u.y < .44 and u.x < .6 else 1 if c[0] > c[1] * 1.25 else 0
subsurf(suit); subsurf(shoes)
shoes.data.materials.clear(); shoes.data.materials.append(leather("boot", srgb(74, 48, 32))); shoes.data.materials.append(cloth_mat("sock", srgb(140, 126, 98), weave=300))
for q in shoes.data.polygons: u = shoes.data.uv_layers.active.data[q.loop_start].uv; q.material_index = 1 if u.x > .835 and u.y > .74 else 0
# --- beard, moustache, brows
E = (J["eye.L"] + J["eye.R"]) / 2; Mo = J["oris05"] if J["oris05"][2] < E[2] - .04 else E - [0, 0, .075]
h0 = J["head"]; co = np.array([b.matrix_world @ v.co for v in b.data.vertices]); face = co[(np.abs(co[:, 0] - E[0]) < .02) & (co[:, 1] < E[1] + .01) & (co[:, 2] < E[2] - .03) & (co[:, 2] > E[2] - .17)]
f = face[face[:, 2].argsort()]; prof = [(round(float(z0 - E[2]), 3), round(float(f[np.abs(f[:, 2] - z0) < .003][:, 1].min()), 3)) for z0 in np.arange(E[2] - .13, E[2] - .03, .006) if (np.abs(f[:, 2] - z0) < .003).any()]
print("eye", E.round(3), "mouth", Mo.round(3), "profile", prof)
yaw = math.radians(14); Rz = np.array([[math.cos(yaw), math.sin(yaw), 0], [-math.sin(yaw), math.cos(yaw), 0], [0, 0, 1]])
def loc(p): return (p - E) @ Rz.T                          # face coordinates: x sideways, y back, z up, from between the eyes
ss = lambda x, a, c: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (c - a), 0, 1))
def beard(p, n):
    q = loc(p); x, y, z = np.abs(q[:, 0]), q[:, 1], q[:, 2]; edge = -.052 + .55 * np.maximum(x - .030, 0) - .010 * (x < .03)
    w = ss(-z, -edge - .004, -edge + .008) * ss(-y, -.085, -.065) * ss(z, -.150, -.125)
    lips = np.sqrt((x / .028) ** 2 + ((z + .078) / .0085) ** 2); w *= ss(lips, .85, 1.15)
    under = np.sqrt((x / .016) ** 2 + ((z + .094) / .006) ** 2); return w * (0.35 + .65 * ss(under, .8, 1.3))
def way(p, n):
    q = loc(p); s = np.sign(q[:, 0]); x, z = np.abs(q[:, 0]), q[:, 2]; mo = (z > -.072) & (x < .036)
    d = np.stack([s * np.where(mo, .9, .10), np.where(mo, .1, -.10), np.where(mo, -.55, -1.0)], 1); return d @ Rz
def lng(p, n):
    q = loc(p); x, z = np.abs(q[:, 0]), q[:, 2]; mo = (z > -.072) & (x < .036); return np.where(mo, .026, .022 + .060 * ss(-z, .080, .115) * (1 - ss(x, .02, .055)))
hm = hair_mat("beard", (.055, .045, .038), grey=.72, rough=.4)
grow(b, beard, 15000, hm, lng, way, pts=8, r=.00006, lift=.35, curl=.16, seed=5, fall=.004)
def brow(p, n): q = loc(p); x = np.abs(q[:, 0]); return np.exp(-((q[:, 2] - .021 + 4 * np.maximum(x - .036, 0) ** 2 * 20) / .0042) ** 2) * ss(x, .010, .016) * (1 - ss(x, .046, .054)) * (q[:, 1] < .02)
def bway(p, n): q = loc(p); return np.stack([np.sign(q[:, 0]), 0 * q[:, 0], .15 + 0 * q[:, 0]], 1) @ Rz
grow(b, brow, 900, hm, .012, bway, r=.00006, lift=.5, curl=.2, seed=6)
P["eyebrow006"].hide_render = True
# --- turban
T0 = tree(b); top = co[:, 2].max(); C = np.array([E[0], E[1] + .088, 0]); C = E + np.array([0, .092, 0]) @ Rz
tb = cloth_mat("turban", srgb(140, 40, 28), weave=650, wear=.45, dusty=.18, bump=.6); hz = top - E[2]
for i, (z0, rx, ry, wd, tf, ts, th) in enumerate([(.050, .083, .104, .040, -12, 9, .022), (.062, .088, .108, .042, -14, -10, .022), (.074, .091, .111, .042, -16, 12, .022), (.087, .092, .111, .044, -14, -13, .022),
        (.099, .089, .108, .044, -13, 13, .022), (.111, .083, .101, .044, -11, -13, .022), (.122, .073, .090, .044, -10, 12, .022), (.131, .058, .073, .044, -9, -10, .024), (.138, .038, .050, .042, -8, 9, .026)]):
    o = band("turban%d" % i, C + [0, 0, z0], rx, ry, wd, th, tb, tilt=(tf, ts), pleat=2.6, deep=.0034, seed=i)
bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=1, location=C + [0, .006, .085]); o = bpy.context.object; o.scale = (.088, .106, .072); o.data.materials.append(tb); bpy.ops.object.shade_smooth()
T = tree(suit, b); hang = C + [.045, .085, .06]
strap("turbantail", [hang, hang + [.012, .035, -.05], hang + [.02, .055, -.14], hang + [.025, .075, -.25], hang + [.02, .080, -.36]], .075, tb, normal=(.15, 1, .1), thick=.003, across=12)
# --- sash and blanket
hipz = J["upperleg01.L"][2] + .10
girth = outline(T, (0, J["spine03"][1], hipz), .235, .012, .17)
wrap("sash", lambda t: np.array([0, J["spine03"][1], hipz]), girth, .085, 2.6, cloth_mat("sash", srgb(38, 58, 72), weave=500, wear=.4, bump=.6), rise=.012, pleat=3, deep=.004, grow=.004, seed=9, n=520)
strap("sashend", [(-.10, -.20, hipz), (-.105, -.225, hipz - .06), (-.115, -.225, hipz - .20), (-.12, -.215, hipz - .34)], .07, bpy.data.materials["sash"], normal=(-.2, -1, .1), thick=.004, across=12)
wool = cloth_mat("blanket", srgb(150, 132, 100), weave=230, wear=.3, bump=.9, stripes=(1, 9.0, .22, srgb(98, 36, 26)))
A = J["upperarm01.L"]; topz = A[2] + .105
def lay(u, v):                                              # over the left shoulder, long side front to back
    s = (u - .5) * 1.75; fold = .010 * math.sin(v * 24 + 2 * math.sin(u * 5)); x = A[0] - .035 + (v - .5) * .24
    y = s if abs(s) < .16 else math.copysign(.16 + (abs(s) - .16) * .25, s); z = topz - .25 * max(0, x - .12) - (0 if abs(s) < .16 else (abs(s) - .16) * .96); return (x, A[1] + y * 1.15, z + fold)
bl = sheet("blanket", lay, 84, 20, wool)
pn = [(.6 if abs(i / 83 - .5) < .02 else 0) for i in range(84) for j in range(20)]
drape(bl, [suit, b], 42, None, thick=.006, mass=.5, bend=2.0, gap=.008)
# --- stick
g = (J["finger2-1.R"] + J["finger5-1.R"]) / 2; w0 = J["wrist.R"]; f3 = J["finger3-3.R"]; at = (g * .55 + f3 * .45) + [0, 0, -.004]; print("stick at", at.round(3))
rng = np.random.default_rng(3); st = [np.array([at[0] + .010 * math.sin(k * 1.7) + .02 * (t - .6), at[1] + .008 * math.sin(k * 2.3 + 1) - .03 * (t - .6), 1.62 * t]) for k, t in enumerate(np.linspace(0, 1, 13))]
k0 = min(range(13), key=lambda k: abs(st[k][2] - at[2])); sh = at - st[k0]; sh[2] = 0; st = [p + sh for p in st]
tube("stick", st, [.0115, .012, .0125, .014, .0135, .016, .019], wood_mat("stick", srgb(120, 84, 52), (22, 22, 2.2)), n=160, sides=14)
# --- wound cloth round the calves
lw = cloth_mat("legwrap", srgb(66, 52, 42), weave=260, bump=.9, dusty=.45)
for k in ("L", "R"):
    lo, hi = J["foot." + k] + [0, 0, .02], J["foot." + k] * .2 + J["lowerleg01." + k] * .8; way_ = lambda t, lo=lo, hi=hi: lo + (hi - lo) * t
    wrap("legwrap", way_, outline(T, way_, .13, .003, .06), .05, 9, lw, n=420, m=8, pleat=1, deep=.0008, grow=.0003, seed=3 + (k == "R"))
# --- shoulder bag on the other hip
bg = cloth_mat("bag", srgb(70, 40, 34), weave=300, bump=.8); T = tree(suit, b)
h = T.find_nearest(Vector((-.30, .02, hipz - .16))); p = np.array(h[0]) + np.array(h[1]) * .045; yaw_ = math.degrees(math.atan2(h[1][0], -h[1][1]))
sag = lambda v: np.stack([v[:, 0] * (1 - .16 * v[:, 2]) , v[:, 1] * (1 - .45 * np.clip(v[:, 2], -.2, 1)), v[:, 2] - .10 * (1 - v[:, 0] ** 2) * (v[:, 2] < 0) + .06 * v[:, 0] ** 2], 1)
rumple(blob("bag", (.25, .10, .25), p + [0, 0, -.06], bg, 3.2, (0, 0, yaw_), k=5, shape=sag), .030, .10, 12); rumple(blob("bagflap", (.245, .085, .13), p + np.array(h[1]) * .012 + [0, 0, .0], bg, 3.5, (0, 0, yaw_), k=5), .016, .08, 13)
strap("bagstrap", [p + [0, .06, .05], (-.14, .19, hipz + .16), (.0, .20, J["upperarm01.L"][2] - .06), (.085, .10, A[2] + .065), (.095, -.02, A[2] + .075), (.05, -.16, A[2] - .06), (-.06, -.20, hipz + .18), p + [0, -.06, .05]], .038, bg, T, off=.012, thick=.004, n=140)
bpy.ops.wm.save_as_mainfile(filepath=str(SOURCES / "characters/wanderer.blend"), compress=True)
cam = stage(samples=12)
shoot(cam, OUT + "_a.png", (0, .0, .93), 2.12, az=-20, size=(500, 800)); shoot(cam, OUT + "_c.png", tuple(E - [0, -.04, .06]), .60, az=-8, size=(500, 800))
