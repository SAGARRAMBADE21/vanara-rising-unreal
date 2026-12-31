"""1. The field explorer: a young Indian archaeologist who climbs, measures and draws."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from people import *
OUT = sys.argv[sys.argv.index("--") + 1]
H = start()
b, rig, P = human(H, "explorer", dict(gender=0.0, age=.53, muscle=.66, weight=.42, height=.58, proportions=.85, race=dict(asian=.42, caucasian=.45, african=.13)),
    targets=[("nose-scale-vert-incr", .15), ("chin-width-decr", .2), ("l-cheek-bones-incr", .35), ("r-cheek-bones-incr", .35), ("mouth-scale-horiz-incr", .15), ("nose-point-width-decr", .25)],
    skin="cutoff3d_indian_female_skin", clothes=["male_casualsuit01", "shoes01"], hair="braid01", brows="eyebrow009", lashes="eyelashes03")
relax(rig, spread=15, step_=1.0, turn_head=-12, nod=-2, right=((.30, -.02, -1), (.10, -.55, -.62)))
strip_hidden(b, P); suit, shoes, hair = P["male_casualsuit01"], P["shoes01"], P["braid01"]
for o in [b, suit, shoes, hair] + [P[k] for k in ("high-poly", "eyebrow009", "eyelashes03", "teeth_base")]:
    bake(o)
skin(b, "cutoff3d_indian_female_skin", tint=(.86, .74, .66)); subsurf(b)
# the suit is one piece: trousers are told apart by their place in the picture
me = suit.data; me.materials.clear()
me.materials.append(garment("shirt", "male_casualsuit01", srgb(150, 138, 106), .082, 1.25, dusty=.22))
me.materials.append(garment("trousers", "male_casualsuit01", srgb(74, 72, 56), .105, .9, dusty=.25, low=.42))
me.materials.append(garment("belt", "male_casualsuit01", srgb(92, 56, 32), .03, .7, rough=.5, dusty=.1))
uv = me.uv_layers.active.data
for q in me.polygons:
    u = sum((uv[i].uv for i in q.loop_indices), Vector((0, 0))) / q.loop_total
    q.material_index = 1 if .355 < u.x < .712 else 0
subsurf(suit); subsurf(shoes)
lea = leather("boot", srgb(98, 62, 38)); shoes.data.materials.clear(); shoes.data.materials.append(lea); shoes.data.materials.append(cloth_mat("sock", srgb(116, 108, 90), weave=300))
for q in shoes.data.polygons: q.material_index = 1 if uv is None or shoes.data.uv_layers.active.data[q.loop_start].uv.x > .835 and shoes.data.uv_layers.active.data[q.loop_start].uv.y > .74 else 0
hm = hair_mat("hair", (.012, .008, .006)); hd = Nodes("hairbase"); hd.set(Base_Color=(.006, .004, .003), Roughness=.5); hair.data.materials.clear(); hair.data.materials.append(hd.m)
strands(hair, np.load(SOURCES / "characters/flow_braid01.npy"), 26000, hm, length=.085, lift=.0035)
T = tree(suit, b); z = lambda o: max((o.matrix_world @ v.co).z for v in o.data.vertices)
J = {k: np.array(rig.matrix_world @ rig.pose.bones[k].head) for k in ("neck01", "clavicle.L", "upperarm01.L", "upperarm01.R", "lowerarm01.L", "wrist.L", "wrist.R", "lowerarm01.R", "spine03", "upperleg01.L", "upperleg01.R", "lowerleg01.L", "foot.L", "foot.R", "lowerleg01.R", "head")}
print({k: v.round(3).tolist() for k, v in J.items()})
sh = J["upperarm01.L"][2]; canvas = cloth_mat("canvas", srgb(96, 84, 56), weave=420, bump=.7, dusty=.3); tan = leather("tan", srgb(134, 88, 50)); brass = metal("brass", (.62, .46, .22)); web = cloth_mat("web", srgb(86, 72, 46), weave=260, bump=.8)
back = max(T.ray_cast(Vector((0, .6, zz)), Vector((0, -1, 0)))[0].y for zz in (sh - .05, sh - .12, sh - .2))
# --- backpack
c = np.array([0, back + .085, sh - .20])
rumple(blob("pack", (.29, .175, .43), c, canvas, 5, k=5), .012, .09, 1)
rumple(blob("lid", (.315, .205, .10), c + [0, .005, .215], canvas, 4, (-6, 0, 0), k=5), .010, .08, 2)
rumple(blob("front", (.22, .07, .20), c + [0, .105, -.08], canvas, 5, k=4), .008, .07, 3)
for s in (1, -1):
    rumple(blob("side", (.07, .12, .20), c + [s * .155, 0, -.10], canvas, 4, k=4), .008, .06, 4)
    x = .072 * s
    strap("lidstrap", [c + [x, -.02, .275], c + [x, .10, .235], c + [x, .118, .14], c + [x, .148, .03], c + [x, .150, -.05]], .022, tan, normal=(0, 1, .2), thick=.003)
    bk = blob("buckle", (.030, .006, .026), c + [x, .142, .075], brass, 8, k=3)
    strap("shoulder", [(.075 * s, back + .02, sh + .005), (.080 * s, .03, sh + .06), (.088 * s, -.05, sh + .03), (.105 * s, -.13, sh - .08), (.125 * s, -.12, sh - .20), (.150 * s, -.03, sh - .30), (.13 * s, back + .02, sh - .37)], .046, web, T, off=.006, thick=.007)
strap("chest", [(-.108, -.14, sh - .115), (0, -.17, sh - .12), (.108, -.14, sh - .115)], .018, web, T, off=.012, thick=.003)
blob("clip", (.03, .008, .02), T.find_nearest(Vector((0, -.2, sh - .12)))[0] + Vector((0, -.016, 0)), brass, 8, k=3)
# bedroll under the lid strap
roll = cloth_mat("roll", srgb(120, 52, 34), weave=300, stripes=(1, 3.0, .12, srgb(206, 176, 112)))
bpy.ops.mesh.primitive_cylinder_add(radius=.062, depth=.40, vertices=48, location=c + [0, .01, .315], rotation=(0, math.pi / 2, 0)); r = bpy.context.object; r.data.materials.append(roll)
m = r.modifiers.new("b", "BEVEL"); m.width = .016; m.segments = 4; bpy.ops.object.shade_smooth(); rumple(r, .008, .06, 7, 0)
sp = [(0, (.004 + .0078 * a / 6.28) * math.sin(a), (.004 + .0078 * a / 6.28) * math.cos(a)) for a in np.linspace(0, 6.28 * 7, 160)]
for s in (1, -1): tube("spiral", np.array(sp) + c + [s * .199, .01, .315], .0022, roll, n=300)
for s in (1, -1): tube("rollstrap", [c + [s * .10, .01 + .066 * math.sin(a), .315 + .066 * math.cos(a)] for a in np.linspace(0, 6.28, 20)], .005, tan)
# rope on the side of the pack
rng = np.random.default_rng(2); rp = []
for i in range(6):
    for a in np.linspace(0, 6.28, 26, endpoint=False):
        rp.append(c + [-.20 - .012 * (i % 3) - .006 * math.sin(a * 2 + i), .01 + (.075 + .007 * rng.normal() * .4 + .004 * i) * math.sin(a) + .003 * i, -.05 + (.135 + .006 * i) * math.cos(a)])
rm = rope_mat("rope"); tube("rope", rp, .0055, rm, n=1500, sides=8)
tube("ropetie", [c + [-.215 + .028 * math.cos(a), .01 + .022 * math.sin(a), .068 + .004 * a] for a in np.linspace(0, 6.28 * 4, 60)], .0055, rm, n=400)
# --- scarf round the neck
sc_ = cloth_mat("scarf", srgb(176, 116, 34), weave=700, wear=.4, stripes=(0, 1.6, .10, srgb(112, 30, 22)), bump=.6)
n0 = J["neck01"]; nk = np.array([0, n0[1] - .012, n0[2] - .022])
wrap("scarf", lambda t: nk + [0, .004, .0], lambda t, a, s: .070 + .024 * math.cos(a) + .030 * (.5 - s), .062, 2.3, sc_, rise=.014, pleat=2.5, deep=.006, tilt=.010, grow=.006, seed=4)
strap("scarfend", [nk + [.030, -.088, -.00], nk + [.040, -.125, -.04], nk + [.050, -.152, -.12], nk + [.046, -.166, -.24]], .070, sc_, normal=(.1, -1, .15), thick=.004, across=12)
# --- wraps round the forearms, pouch, notebook, knife
for k in ("L", "R"):
    A, B = J["lowerarm01." + k], J["wrist." + k]
    d = (B - A) / np.linalg.norm(B - A)
hipz = J["upperleg01.L"][2] + .07
for s, w in ((1, .10), (-1, .085)):
    h = T.find_nearest(Vector((.20 * s, -.06, hipz - .02))); p = np.array(h[0]) + np.array(h[1]) * .026; yaw = math.degrees(math.atan2(h[1][0], -h[1][1]))
    rumple(blob("pouch", (w, .045, .115), p + [0, 0, -.045], tan, 5, (0, 0, yaw), k=4), .006, .05, 8); rumple(blob("flap", (w + .008, .052, .05), p + [0, 0, -.004], tan, 4, (0, 0, yaw), k=4), .004, .05, 9)
    blob("stud", (.012, .006, .012), p + np.array(h[1]) * .028 + [0, 0, -.022], brass, 3, (0, 0, yaw), k=3)
strap("hipbelt", [(.17 * math.sin(a), -.02 - .14 * math.cos(a), hipz + .0 - .012 * math.sin(a)) for a in np.linspace(0, 6.283, 40)], .038, tan, T, off=.008, thick=.004, n=140)
# --- gaiters: wound cloth from the boots to the calf
for k in ("L", "R"):
    A, B = J["foot." + k] + [0, 0, -.005], J["foot." + k] * .55 + J["lowerleg01." + k] * .45
    def rad(t, a, s, A=A, B=B):
        c0 = A + (B - A) * t; o = c0 + np.array([math.sin(a), -math.cos(a), 0]) * .2; d = np.array([-math.sin(a), math.cos(a), 0]); h = T.ray_cast(Vector(o), Vector(d))
        return .2 - h[3] + .004 if h[0] is not None and h[3] < .19 else .055
    wrap("gaiter", lambda t, A=A, B=B: A + (B - A) * t, rad, .036, 9, cloth_mat("gaiter", srgb(120, 104, 76), weave=350, bump=.7, dusty=.5), rise=0, n=360, m=8, pleat=1, deep=.0006, grow=0.0005, seed=3 + (k == "R"))
bpy.ops.wm.save_as_mainfile(filepath=str(SOURCES / "characters/explorer.blend"), compress=True)
cam = stage(samples=20)
shoot(cam, OUT + "_a.png", (0, .03, .86), 1.95, az=24, size=(600, 900)); shoot(cam, OUT + "_b.png", (0, .03, .86), 1.95, az=150, size=(600, 900)); shoot(cam, OUT + "_c.png", (0, 0, 1.50), .55, az=22, size=(600, 900))
