"""3. The masked wanderer: hooded cloak, carved wooden mask, layers of worn cloth, a staff with a small lamp. The face is never seen."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from people import *
OUT = sys.argv[sys.argv.index("--") + 1]
H = start()
b, rig, P = human(H, "masked", dict(gender=.6, age=.5, muscle=.5, weight=.4, height=.66, proportions=.7, race=dict(asian=.34, caucasian=.33, african=.33)), skin="young_asian_male", clothes=["male_casualsuit01", "shoes01"])
relax(rig, spread=17, step_=1.0, turn_head=-8, nod=5, left=((.40, -.34, -1), (.02, -1, .10)), curl=1.9, grip=.55)
strip_hidden(b, P); suit, shoes = P["male_casualsuit01"], P["shoes01"]
for o in [b, suit, shoes]: bake(o)
for k in ("high-poly", "eyebrow001", "eyelashes01", "teeth_base"): P[k].hide_render = True
dark = cloth_mat("dark", srgb(40, 38, 40), weave=600, wear=.4, dusty=.35); suit.data.materials.clear(); suit.data.materials.append(dark); subsurf(suit)
shoes.data.materials.clear(); shoes.data.materials.append(leather("boot", srgb(60, 42, 32))); subsurf(shoes)
glove = leather("glove", srgb(72, 50, 36), .7); b.data.materials.clear(); b.data.materials.append(glove); subsurf(b)
J = {k: np.array(rig.matrix_world @ rig.pose.bones[k].head) for k in ("neck01", "head", "upperarm01.L", "upperarm01.R", "lowerarm01.L", "lowerarm01.R", "wrist.L", "wrist.R", "finger2-1.L", "finger5-1.L", "finger3-3.L", "upperleg01.L", "lowerleg01.L", "lowerleg01.R", "foot.L", "foot.R", "eye.L", "eye.R", "spine03")}
E = (J["eye.L"] + J["eye.R"]) / 2; print("eye", E.round(3), "sh", J["upperarm01.L"].round(3), "neck", J["neck01"].round(3)); T = tree(suit, b)
yaw = math.radians(-8); Rz = np.array([[math.cos(yaw), -math.sin(yaw), 0], [math.sin(yaw), math.cos(yaw), 0], [0, 0, 1]])      # face -> world
# ------------------------------------------------------------------ the mask: a leaf-shaped face with carved lines
n1, n2 = 260, 200; V = []; uv = []; dep = np.zeros((n1, n2))
ss = lambda x, a, c: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (c - a), 0, 1)); g = lambda d, w: np.exp(-(d / w) ** 2)
u = np.linspace(-1, 1, n2)[None]; v = np.linspace(0, 1, n1)[:, None]                                      # v: 0 chin, 1 top
half = .092 * np.clip(np.sin(np.pi * np.clip(v * .90 + .035, 0, 1)) ** .62 * (1 + .10 * np.sin(np.pi * v)) , .001, 1) * (1 - .10 * ss(v, .75, 1)); X = u * half; Z = -.125 + .27 * v
Y = .060 * (np.abs(X) / .092) ** 2.0 + .030 * (2 * v - 1.05) ** 2
xm, zm = np.abs(X) * 1000, Z * 1000
h = 13 * g(xm, 8 + .08 * np.maximum(20 - zm, 0)) * ss(zm, -48, -30) * (1 - ss(zm, 25, 60)) + 5 * g(xm, 13) * g(zm + 38, 10)                 # nose ridge
br = 26 + 9 * np.sin(np.clip(xm / 70, 0, 1) * np.pi) ; h += 7.5 * g(zm - br, 7) * ss(xm, 2, 10) * (1 - ss(xm, 66, 84))                 # brows
eye = np.sqrt(((xm - 34) / 21) ** 2 + ((zm - 4 - .10 * (xm - 34)) / 6.5) ** 2); h -= 5 * (1 - ss(eye, .9, 2.6)); h += 2.4 * g(eye - 1.55, .28)
h += 5.5 * g(np.sqrt(((xm - 46) / 26) ** 2 + ((zm + 30) / 17) ** 2), .85)                                                              # cheeks
li = np.sqrt((xm / 24) ** 2 + ((zm + 66) / 8) ** 2); h += 4.5 * g(li - .7, .5); h -= 4 * g(zm + 66 - .004 * xm ** 2, 1.6) * (1 - ss(xm, 18, 25))
line = lambda d, w=1.5, k=2.6: -k * g(d, w)
top = ss(zm, 44, 54)
for r0 in (20, 32, 44, 56): h += line(np.hypot(xm, (zm - 60) * 1.0) - r0 * .62 - 4, 1.3, 2.2) * top                                   # rings on the brow: a sun
h += 6 * g(np.hypot(xm, zm - 74), 9); h += line(np.hypot(xm, zm - 74) - 13, 1.4, 2.8)
for i in range(4): h += line(zm + 46 + i * 9 - .012 * (xm - 30) ** 2 - .55 * (xm - 40), 1.3, 2.4) * ss(xm, 44, 50) * (1 - ss(xm, 74, 80)) # cheek strokes
h += line(xm - (half * 1000 - 7), 1.6, 3)
rng = np.random.default_rng(1); chips = rng.normal(0, 1, (n1, n2))
for _ in range(3): chips = (chips + np.roll(chips, 1, 0) + np.roll(chips, -1, 0) + np.roll(chips, 1, 1) + np.roll(chips, -1, 1)) / 5
h += chips * .5
hole = eye < 1.0; pts = np.stack([X, Y - h / 1000 - .020, np.broadcast_to(Z, X.shape)], 2); base = E @ np.eye(3) + Rz @ np.array([0, -.052, .012])
pts = pts @ Rz.T + base; idx = np.arange(n1 * n2).reshape(n1, n2)
F = [(idx[i, j], idx[i, j + 1], idx[i + 1, j + 1], idx[i + 1, j]) for i in range(n1 - 1) for j in range(n2 - 1) if not (hole[i, j] and hole[i, j + 1] and hole[i + 1, j] and hole[i + 1, j + 1])]
mm = wood_mat("mask", srgb(150, 112, 72), (18, 18, 2.4)); n = mm.node_tree
mk = mesh("mask", pts.reshape(-1, 3), F, mm); at = mk.data.attributes.new("paint", "FLOAT_COLOR", "POINT")
red = np.maximum.reduce([(zm > 40) & (np.hypot(xm, zm - 74) < 12), (eye > 1.05) & (eye < 1.75), (np.abs(zm + 66 - .004 * xm ** 2) < 6) & (xm < 22)]); white = ((zm - br > -5) & (zm - br < 5) & (xm > 6) & (xm < 70)) | ((xm < 5) & (zm > -30) & (zm < 38)) | ((zm < -34) & (xm > 46) & (np.sin((zm - .55 * (xm - 40) - .012 * (xm - 30) ** 2) / 9 * 6.28 + 2.0) > .2) & (xm < half * 1000 - 9))
groove = np.clip(-(h - np.minimum(h, 0) * 0 - sum(np.roll(h, s, a) for s in (5, -5) for a in (0, 1)) / 4) * .55, 0, 1)
c = np.stack([red * 1., white * 1., groove, np.ones_like(groove)], 2); at.data.foreach_set("color", c.astype(np.float32).ravel())
q = Nodes("tmp"); q.m, q.t, q.b = mm, n, n.nodes["Principled BSDF"]; old = q.b.inputs["Base Color"].links[0].from_socket; sp = q.add("ShaderNodeSeparateColor", {0: q.add("ShaderNodeAttribute", attribute_name="paint").outputs[0]}); worn = q.ramp(q.noise(55, 8, .75, q.obj()), (.40, (0, 0, 0)), (.55, (1, 1, 1)))
k = q.mix(q.math("MULTIPLY", sp.outputs[0], worn), old, srgb(142, 36, 22)); k = q.mix(q.math("MULTIPLY", sp.outputs[1], worn), k, srgb(214, 200, 170)); k = q.mix(q.math("MULTIPLY", sp.outputs[2], .85), k, (.012, .008, .005)); q.set(Base_Color=k)
s_ = mk.modifiers.new("t", "SOLIDIFY"); s_.thickness = .008; s_.offset = -1
black = Nodes("black"); black.set(Base_Color=(.002, .002, .002), Roughness=1.0)
bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=E + Rz @ np.array([0, .055, .01])); o = bpy.context.object; o.scale = (.088, .085, .115); o.data.materials.append(black.m)
# ------------------------------------------------------------------ hood and cloak: one cloth from the brow to the calves, then gravity
outer = cloth_mat("cloak", srgb(58, 78, 72), weave=420, wear=.45, second=srgb(74, 72, 56), dusty=.35, bump=.8); inner = cloth_mat("inner", srgb(150, 96, 42), weave=500, wear=.4, dusty=.3)
sh = J["upperarm01.L"][2]; ny = J["neck01"][1]; A = 150; rows = 86
hc = E + Rz @ np.array([0, .062, .018])                         # middle of the head
def cloak(t, a):
    """t: 0 crown .. 1 hem, a: -1..1 round from front edge to front edge"""
    open_ = np.interp(t, [0, .10, .24, .32, .45, 1], [.42, .42, .30, .10, .17, .30]) * np.pi        # half gap in front
    ph = np.pi + a * (np.pi - open_)                                                               # 0 = front, pi = back
    z = np.interp(t, [0, .04, .10, .18, .27, .33, .40, .52, 1], [hc[2] + .175, hc[2] + .168, hc[2] + .110, hc[2] - .01, hc[2] - .135, sh + .105, sh + .03, sh - .20, .34])
    r = np.interp(t, [0, .04, .10, .18, .27, .33, .40, .52, 1], [.012, .075, .128, .138, .112, .140, .255, .285, .36])
    ry = np.interp(t, [0, .10, .27, .33, .40, .52, 1], [.012, .150, .125, .135, .165, .215, .33])
    cx = np.interp(t, [0, .27, .36, 1], [hc[0], hc[0], 0, 0]); cy = np.interp(t, [0, .10, .27, .36, 1], [hc[1] + .02, hc[1] + .005, hc[1] + .03, ny + .035, ny + .03])
    fold = np.interp(t, [0, .3, .45, 1], [0, .004, .012, .040]) * (np.sin(ph * 11 + 1.3 * np.sin(ph * 3)) + .5 * np.sin(ph * 19 + 1)); z += np.interp(t, [0, .9, 1], [0, 0, .035]) * np.sin(ph * 2.5 + .7)
    return (cx + (r + fold) * math.sin(ph), cy - (ry + fold) * math.cos(ph) - .03 * math.exp(-((t - .10) / .09) ** 2) * max(0, math.cos(ph)), z)
ck = mesh("cloak", [cloak(i / (rows - 1), j / (A - 1) * 2 - 1) for i in range(rows) for j in range(A)], [(i * A + j, i * A + j + 1, (i + 1) * A + j + 1, (i + 1) * A + j) for i in range(rows - 1) for j in range(A - 1)], outer)
pin = [max(0, 1 - i / (rows - 1) / .05) * .9 for i in range(rows) for j in range(A)]
# tunic below, falling from the belt
hipz = J["upperleg01.L"][2] + .09; ty = J["spine03"][1]; B = 130; R2 = 46
gi = outline(T, (0, ty, hipz + .03), .235, .008, .16); r0 = np.array([gi(0, j / B * 6.283, 0) for j in range(B)])
for _ in range(3): r0 = (np.roll(r0, 1) + 2 * r0 + np.roll(r0, -1)) / 4
def skirt(i, j):
    a, k = j / B * 6.283, i / (R2 - 1); r = r0[j] + .055 * k + (.003 + .015 * k) * (math.sin(17 * a + math.sin(2 * a)) + .4 * math.sin(29 * a)); return (r * math.sin(a), ty - r * math.cos(a), hipz + .03 - .50 * k + .02 * math.sin(3 * a) * k)
tn = mesh("tunic", [skirt(i, j) for i in range(R2) for j in range(B)], [(i * B + j, i * B + (j + 1) % B, (i + 1) * B + (j + 1) % B, (i + 1) * B + j) for i in range(R2 - 1) for j in range(B)], inner)
drape(tn, [suit, b], 26, [1 if i < 3 else 0 for i in range(R2) for j in range(B)], thick=.003, mass=.3, bend=.6, self_=False, gap=.004, quality=5)
drape(ck, [suit, b, mk], 34, pin, thick=.004, mass=.4, bend=1.2, self_=False, gap=.007, quality=5)
# ------------------------------------------------------------------ belt, wraps, amulets
wrap("belt", lambda t: np.array([0, ty, hipz + .02]), outline(tree(suit, b), (0, ty, hipz + .02), .235, .016, .16), .07, 2.5, cloth_mat("beltcloth", srgb(118, 34, 26), weave=500, wear=.4), rise=.01, pleat=3, deep=.004, grow=.004, seed=2, n=420)
strap("beltend", [(.05, ty - .19, hipz + .02), (.055, ty - .205, hipz - .06), (.06, ty - .215, hipz - .22), (.055, ty - .22, hipz - .40)], .06, bpy.data.materials["beltcloth"], normal=(.1, -1, .1), thick=.004, across=10)
bone = Nodes("bone"); bone.set(Base_Color=srgb(196, 178, 142), Roughness=.55); br_ = metal("brass", srgb(170, 124, 62)); cord = leather("cord", srgb(60, 40, 28))
nb = [np.array([.10 * math.sin(a), ny - .02 - .155 * math.cos(a) * 1, sh + .02 - .11 * math.cos(a)]) for a in np.linspace(-1.5, 1.5, 30)]
for i, p in enumerate(smooth_line(nb, 26)):
    if 4 < i < 21: bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=.0085 if i % 3 else .012, location=p + [0, -.02, 0]); o = bpy.context.object; o.data.materials.append(bone.m if i % 3 else br_); bpy.ops.object.shade_smooth()
lw = cloth_mat("legwrap", srgb(104, 92, 70), weave=260, bump=.9, dusty=.45)
for k in ("L", "R"):
    lo, hi = J["foot." + k] + [0, 0, .02], J["foot." + k] * .15 + J["lowerleg01." + k] * .85; way_ = lambda t, lo=lo, hi=hi: lo + (hi - lo) * t
    wrap("legwrap", way_, outline(T, way_, .13, .003, .06), .05, 9, lw, n=420, m=8, pleat=1, deep=.0008, grow=.0003, seed=3 + (k == "R"))
# ------------------------------------------------------------------ staff with a lamp
at = ((J["finger2-1.L"] + J["finger5-1.L"]) / 2 * .55 + J["finger3-3.L"] * .45); print("staff", at.round(3)); st = [np.array([at[0] + .008 * math.sin(i * 1.9), at[1] + .007 * math.sin(i * 2.4 + 1), 1.98 * i / 12]) for i in range(13)]; i0 = int(round(at[2] / 1.98 * 12)); sh_ = at - st[i0]; sh_[2] = 0; st = [p + sh_ for p in st]
sw = wood_mat("staff", srgb(96, 70, 46), (22, 22, 2)); tube("staff", st, [.012, .013, .014, .0135, .015, .016], sw, n=160, sides=14); tp = st[-1]
hk = [tp + [0, 0, -.02], tp + [.012, -.02, .06], tp + [.01, -.075, .10], tp + [0, -.13, .075], tp + [0, -.135, .03]]; tube("crook", hk, [.0145, .013, .011, .009, .006], sw, n=60, sides=12); lp = tp + [0, -.135, -.075]
tube("chain", [tp + [0, -.135, .035], lp + [0, 0, .055]], .0018, br_, n=12)
for zz, r in ((.045, .030), (-.050, .034)):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=.012, vertices=8, location=lp + [0, 0, zz]); o = bpy.context.object; o.data.materials.append(br_); m = o.modifiers.new("b", "BEVEL"); m.width = .002
bpy.ops.mesh.primitive_cone_add(radius1=.030, radius2=.006, depth=.03, vertices=8, location=lp + [0, 0, .066]); bpy.context.object.data.materials.append(br_)
for i in range(8): a = i * math.pi / 4; tube("bar", [lp + [.029 * math.sin(a), .029 * math.cos(a), -.046], lp + [.027 * math.sin(a), .027 * math.cos(a), .042]], .0016, br_, n=4)
fl = Nodes("flame"); fl.set(Emission_Color=(1, .52, .16), Emission_Strength=28.0); bpy.ops.mesh.primitive_uv_sphere_add(radius=.011, location=lp + [0, 0, -.012]); o = bpy.context.object; o.scale = (1, 1, 1.9); o.data.materials.append(fl.m)
l = bpy.data.objects.new("lamp", bpy.data.lights.new("lamp", "POINT")); l.data.energy = 5; l.data.color = (1, .55, .22); l.data.shadow_soft_size = .02; l.location = lp + [0, 0, .02]; bpy.context.scene.collection.objects.link(l)
bpy.ops.wm.save_as_mainfile(filepath=str(SOURCES / "characters/masked.blend"), compress=True)
cam = stage(samples=12)
shoot(cam, OUT + "_a.png", (0, .0, 1.02), 2.3, az=18, size=(500, 800)); shoot(cam, OUT + "_c.png", tuple(E - [0, 0, .05]), .60, az=-4, size=(500, 800))
