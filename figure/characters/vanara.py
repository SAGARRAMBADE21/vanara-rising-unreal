"""4. The Vanara scout: one of the monkey people of Kishkindha, coloured like the langurs that live there: silver-gold coat, dark face and hands."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from people import *
OUT = sys.argv[sys.argv.index("--") + 1]
H = start(); HN = SOURCES / "hanuman_new/cache"
b, rig, P = human(H, "vanara", dict(gender=1.0, age=.48, muscle=.86, weight=.36, height=.50, proportions=.75, race=dict(asian=.34, caucasian=.33, african=.33)),
    targets=[("l-hand-scale-incr", .5), ("r-hand-scale-incr", .5), ("l-foot-scale-incr", .35), ("r-foot-scale-incr", .35), ("torso-vshape-incr", .4)], skin="young_african_male")
turn(rig, "spine04", (1, 0, 0), 5); turn(rig, "spine02", (1, 0, 0), 5); turn(rig, "neck01", (1, 0, 0), -4)
relax(rig, spread=22, step_=1.4, curl=1.5, bend=-.42, right=((.42, .02, -1), (.12, -.75, -.72)))
strip_hidden(b, P); bake(b)
for k in ("high-poly", "eyebrow001", "eyelashes01", "teeth_base"): bpy.data.objects.remove(P[k])
J = {k: np.array(rig.matrix_world @ rig.pose.bones[k].head) for k in ("neck01", "neck02", "head", "upperarm01.L", "upperarm01.R", "lowerarm01.L", "lowerarm01.R", "wrist.L", "wrist.R", "upperleg01.L", "lowerleg01.L", "lowerleg01.R", "foot.L", "foot.R", "spine03", "spine05")}
print({k: v.round(3).tolist() for k, v in J.items()})
# ---- the head
h = np.load(SOURCES / "characters/ape_head.npz"); S = .79; ya = math.radians(-16); R = np.array(Matrix.Rotation(ya, 3, "Z") @ Matrix.Rotation(math.radians(3), 3, "X"))
place = lambda p: (np.asarray(p, float) - h["jhead"]) * S @ R.T + J["head"] + [0, -.022, .012]
zcut = J["neck02"][2] + .035
import bmesh
bm = bmesh.new(); bm.from_mesh(b.data); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z > zcut and abs(v.co.x) < .13 and v.co.z > J["upperarm01.L"][2] + .02], context="VERTS"); bm.to_mesh(b.data); bm.free(); subsurf(b)
fur = srgb(150, 128, 98)
bs = Nodes("under"); ob = bs.obj(); zz = bs.add("ShaderNodeAttribute", attribute_name="dark").outputs[2]
c = bs.mix(zz, srgb(96, 78, 58), srgb(38, 32, 30)); hh = bs.math("ADD", bs.noise(300, 4, .7, ob), bs.math("MULTIPLY", bs.add("ShaderNodeTexVoronoi", {"Scale": 700, "Vector": ob}).outputs[0], .7))
bs.set(Base_Color=bs.mix(bs.noise(30, 6, .7, ob), c, tuple(x * .8 for x in srgb(60, 48, 40))), Roughness=.55, Normal=bs.bump(hh, .35, .001)); b.data.materials.clear(); b.data.materials.append(bs.m)
hd = mesh("face", place(h["v"]), h["f"]); fc = Nodes("facedark"); ob = fc.obj(); f1 = fc.noise(55, 6, .7, ob)
cav = fc.add("ShaderNodeNewGeometry").outputs["Pointiness"]; c = fc.mix(f1, srgb(44, 36, 34), srgb(78, 62, 56)); c = fc.mix(fc.ramp(cav, (.46, (1, 1, 1)), (.52, (0, 0, 0))), c, srgb(20, 15, 14))
fh = fc.math("ADD", fc.noise(420, 4, .7, ob), fc.math("MULTIPLY", fc.add("ShaderNodeTexVoronoi", {"Scale": 900, "Vector": ob}).outputs[0], .8))
fc.set(Base_Color=c, Roughness=fc.math("ADD", .34, fc.math("MULTIPLY", f1, .2)), Normal=fc.bump(fh, .30, .0009), Subsurface_Weight=.05, Subsurface_Scale=.008); hd.data.materials.append(fc.m)
# eyes: amber
E0, r0 = h["eye"], float(h["eyer"])
ey = Nodes("eye"); g = ey.add("ShaderNodeTexGradient", {"Vector": ey.add("ShaderNodeMapping", {"Vector": ey.add("ShaderNodeTexCoord").outputs["Object"]}).outputs[0]}, gradient_type="SPHERICAL")
ang = ey.add("ShaderNodeVectorMath", {0: ey.add("ShaderNodeTexCoord").outputs["Object"]}, operation="NORMALIZE").outputs[0]; yy = ey.math("MULTIPLY", ey.add("ShaderNodeSeparateXYZ", {0: ang}).outputs[1], -1)
rad = ey.math("ADD", yy, ey.math("MULTIPLY", ey.noise(9, 5, .8, ey.obj()), .010)); col = ey.ramp(rad, (0, srgb(150, 128, 112)), (.80, srgb(176, 156, 138)), (.835, (.012, .006, .003)), (.86, srgb(176, 96, 24)), (.955, srgb(214, 140, 40)), (.968, (.002, .002, .002)))
ey.set(Base_Color=col, Roughness=.08, Coat_Weight=1.0, Coat_Roughness=.02)
for s in (1, -1):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=32, radius=r0 * S, location=place(E0 * [s, 1, 1])); o = bpy.context.object; o.rotation_euler = (math.radians(4), 0, ya * .7); o.data.materials.append(ey.m); bpy.ops.object.shade_smooth()
# ---- fur of the head: the combed strands made for the earlier trial, shorter and in other colours
sil = hair_mat("silver", srgb(168, 146, 112), rough=.38, vary=.22, grey=.25); drk = hair_mat("darkfur", srgb(70, 54, 42), rough=.4, vary=.2)
def old(name, n, cut=None, mat=sil, thick=1.4, seed=0):
    q = np.load(HN / f"hair_{name}.npz"); p, r = q["p"], q["r"]; i = np.random.default_rng(seed).permutation(len(p))[:n]; p, r = p[i], r[i]
    if cut: p, r = p[:, :cut], r[:, :cut] * np.linspace(1, .35, cut)
    hair_curves("fur_" + name, place(p.reshape(-1, 3)).reshape(p.shape), r * S * thick, mat); return p
old("head", 26000, 15); old("face", 42000); old("beard", 16000); old("brow", 800, mat=drk); old("lash", 297, mat=drk)
# ---- fur of the body
ss = lambda x, a, c: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (c - a), 0, 1))
def seg(p, a, c): t = np.clip(((p - a) @ (c - a)) / ((c - a) @ (c - a)), 0, 1); return np.linalg.norm(p - a - t[:, None] * (c - a), axis=1)
def paws(p):
    d = np.minimum(np.linalg.norm(p - J["wrist.L"], axis=1) * (1 + 3 * (p[:, 2] > J["wrist.L"][2] + .02)), np.linalg.norm(p - J["wrist.R"], axis=1) * (1 + 3 * (p[:, 2] > J["wrist.R"][2] + .05))); return np.maximum(1 - ss(d, .10, .19), 1 - ss(p[:, 2], .05, .13))
co = np.array([v.co for v in b.data.vertices]); at = b.data.attributes.new("dark", "FLOAT", "POINT"); at.data.foreach_set("value", paws(co).astype(np.float32))
A = {k: (J["upperarm01." + k], J["lowerarm01." + k], J["wrist." + k]) for k in "LR"}; tz = J["upperleg01.L"][2]
def flow_(p, n):
    d = np.tile([0., .10, -1.], (len(p), 1))
    for k, m in (("L", 1), ("R", -1)):
        a, e, w = A[k]; lo = (seg(p, e, w) < .075) & (p[:, 0] * m > .17); up = (seg(p, a, e) < .085) & ~lo & (p[:, 0] * m > .15); d[up] = (e - a) / np.linalg.norm(e - a); d[lo] = (w - e) / np.linalg.norm(w - e) + [0, .5, -.25]
    return d
def long_(p, n):
    l = np.full(len(p), .017); f = np.maximum(seg(p, A["L"][1], A["L"][2]) < .08, seg(p, A["R"][1], A["R"][2]) < .08); l += .020 * f * ss(n[:, 1], -.2, .6); l += .030 * ss(p[:, 2], J["upperarm01.L"][2] - .05, J["upperarm01.L"][2] + .05) * ss(p[:, 1], -.10, .02); return l + .010 * (p[:, 2] < .45) * ss(n[:, 1], 0, .7)
def thick_(p, n):
    front = (1 - ss(np.abs(p[:, 0]), .09, .16)) * (n[:, 1] < -.2) * (p[:, 2] > tz) * (p[:, 2] < J["neck01"][2] - .02); return (1 - .55 * front) * (1 - paws(p) * .97)
grow(b, thick_, 150000, sil, long_, flow_, pts=6, r=.00010, lift=.42, curl=.16, seed=21, fall=.002)
grow(b, lambda p, n: paws(p) * (p[:, 2] > .09) * .6 + .02, 9000, drk, .009, flow_, pts=5, r=.00008, lift=.4, curl=.2, seed=22)
# ---- tail
bs_ = np.array([.0, .115, tz + .055]); tl = smooth_line([bs_, bs_ + [.02, .10, -.03], bs_ + [.10, .22, -.22], bs_ + [.24, .30, -.42], bs_ + [.42, .30, -.42], bs_ + [.52, .26, -.22], bs_ + [.50, .22, .02], bs_ + [.40, .20, .10], bs_ + [.33, .19, .03]], 200)
tr = np.interp(np.linspace(0, 1, 200), [0, .1, .8, 1], [.027, .021, .015, .010]); tube("tail", tl, tr, bs.m, n=200, sides=16, smooth_=False)
rng = np.random.default_rng(8); N = 62000; t = rng.random(N) ** .9; i = (t * 198).astype(int); T_ = np.gradient(tl, axis=0); T_ /= np.linalg.norm(T_, axis=1, keepdims=True); q = rng.normal(0, 1, (N, 3)); q -= T_[i] * (q * T_[i]).sum(1, keepdims=True); q /= np.linalg.norm(q, axis=1, keepdims=True)
L_ = (.022 + .030 * ss(t, .72, .97)) * np.clip(rng.normal(1, .2, N), .5, 1.5); s = np.linspace(0, 1, 6)[None, :, None]
hair_curves("tailfur", (tl[i] + (tl[i + 1] - tl[i]) * rng.random((N, 1)) + q * tr[i][:, None] * .95)[:, None] + L_[:, None, None] * (T_[i][:, None] * s * .85 + q[:, None] * (.62 * s - .30 * s ** 2) + rng.normal(0, .13, (N, 1, 3)) * s ** 2), (.0001 * np.linspace(1, .3, 6))[None], sil)
# ---- wrap round the hips
T = tree(b); hipz = tz + .085; ty = J["spine05"][1] + .012; B, R2 = 132, 40; gi = outline(T, (0, ty, hipz), .22, .014, .15); r0_ = np.array([gi(0, j / B * 6.283, 0) for j in range(B)])
for _ in range(4): r0_ = (np.roll(r0_, 1) + 2 * r0_ + np.roll(r0_, -1)) / 4
def skirt(i, j):
    a, k = j / B * 6.283, i / (R2 - 1); r = r0_[j] + .050 * k + (.003 + .014 * k) * (math.sin(15 * a + math.sin(2 * a)) + .4 * math.sin(27 * a)); return (r * math.sin(a), ty - r * math.cos(a), hipz + .02 - (.40 + .05 * math.cos(a)) * k)
cl = cloth_mat("wrap", srgb(46, 74, 66), weave=420, wear=.45, dusty=.35, bump=.8)
sk = mesh("wrap", [skirt(i, j) for i in range(R2) for j in range(B)], [(i * B + j, i * B + (j + 1) % B, (i + 1) * B + (j + 1) % B, (i + 1) * B + j) for i in range(R2 - 1) for j in range(B)], cl)
drape(sk, [b], 24, [1 if i < 3 else 0 for i in range(R2) for j in range(B)], thick=.004, mass=.3, bend=.6, self_=False, gap=.006, quality=5)
sash = cloth_mat("sash", srgb(178, 108, 34), weave=480, wear=.4, bump=.7)
wrap("sash", lambda t: np.array([0, ty, hipz + .012]), outline(T, (0, ty, hipz + .01), .22, .024, .15), .075, 2.4, sash, rise=.01, pleat=3, deep=.004, grow=.004, seed=2, n=420)
strap("sashend", [(.07, ty - .16, hipz), (.078, ty - .185, hipz - .07), (.085, ty - .20, hipz - .20), (.08, ty - .195, hipz - .33)], .065, sash, normal=(.2, -1, .1), thick=.004, across=10)
strap("sashend2", [(.09, ty - .155, hipz), (.115, ty - .175, hipz - .07), (.125, ty - .18, hipz - .16), (.13, ty - .175, hipz - .25)], .05, sash, normal=(.5, -1, .1), thick=.004, across=10)
# ---- leather, seeds and a gourd
lea = leather("leather", srgb(108, 68, 40)); cordm = leather("cord", srgb(62, 40, 26)); seed_ = Nodes("seed"); seed_.set(Base_Color=srgb(120, 40, 24), Roughness=.3); bone = Nodes("bone"); bone.set(Base_Color=srgb(206, 188, 150), Roughness=.5)
for k in "LR":
    lo, hi = J["wrist." + k] * .82 + J["lowerarm01." + k] * .18, J["wrist." + k] * .34 + J["lowerarm01." + k] * .66
    ax = (hi - lo); way_ = lambda t, lo=lo, hi=hi: lo + (hi - lo) * t
    if k == "L": wrap("bracer", way_, outline(T, way_, .09, .008, .045), .034, 6, lea, n=300, m=8, pleat=1, deep=.0008, grow=.0004, seed=6)
sho = J["upperarm01.L"][2]
strap("belt", [(-.17, .02, hipz + .10), (-.10, -.13, hipz + .20), (.0, -.17, sho - .12), (.085, -.10, sho + .035), (.10, .02, sho + .065), (.06, .13, sho - .06), (-.08, .16, hipz + .22), (-.17, .06, hipz + .11)], .034, lea, T, off=.018, thick=.005, n=150)
nk = np.array([0, J["neck01"][1] - .01, sho + .03])
for m_, dr, r in ((seed_.m, .115, (.0075, .0075, .006)), (bone.m, .165, (.006, .009, .006))):
    line_ = []
    for a in np.linspace(-2.3, 2.3, 40):
        p = nk + [(.085 + dr * .25) * math.sin(a), -(.085 + dr * .12) * math.cos(a) - .01, -dr * max(0, math.cos(a)) ** 1.2 + .035]; q = T.find_nearest(Vector(p)); d = (p - np.array(q[0])) @ np.array(q[1]); line_.append(p + np.array(q[1]) * max(0, .020 - d) if q[3] < .1 else p)
    beads("beads", even(line_, .0135), r, m_)
gp = np.array(T.find_nearest(Vector((-.25, .0, hipz - .03)))[0]) + [-.065, 0, -.05]; gm = Nodes("gourd"); f = gm.noise(20, 6, .7, gm.obj()); gm.set(Base_Color=gm.mix(f, srgb(92, 52, 22), srgb(190, 130, 62)), Roughness=.35)
lathe("gourd", [(.001, -.075), (.030, -.070), (.050, -.045), (.054, -.015), (.040, .012), (.026, .030), (.030, .050), (.028, .066), (.014, .078), (.012, .100), (.001, .101)], gp, gm.m, n=40); subsurf(bpy.data.objects["gourd"], 2); tube("gourdcord", [gp + [.027 * math.sin(a), -.027 * math.cos(a), .032 + .002 * a] for a in np.linspace(0, 6.28 * 2, 30)] + [gp + [.03, 0, .06], gp + [.06, 0, .13]], .0025, cordm)
bpy.ops.wm.save_as_mainfile(filepath=str(SOURCES / "characters/vanara.blend"), compress=True)
cam = stage(samples=12); q = place(h["eye"] * [0, 1, 1])
shoot(cam, OUT + "_a.png", (.08, .05, .88), 2.0, az=-24, size=(500, 800)); shoot(cam, OUT + "_c.png", tuple(q - [0, 0, .05]), .62, az=-10, size=(500, 800))
