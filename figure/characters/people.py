"""Shared tools for the character previews: a human from the free (CC0) MakeHuman parts, a relaxed stance, materials, light and camera."""
import bpy, os, sys, importlib, math
import numpy as np
from mathutils import Vector, Matrix, Quaternion
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCES = HERE.parents[2] / "sources"
DATA = Path(os.environ["APPDATA"]) / "Blender Foundation/Blender/5.3/extensions/.user/blender_org/mpfb/data"
GAMES = HERE.parents[2]


def start():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    k = "bl_ext.blender_org.mpfb"
    if k not in bpy.context.preferences.addons: bpy.ops.preferences.addon_enable(module=k)
    return importlib.import_module(k + ".services.humanservice").HumanService


def find(kind, name):
    return str(next((DATA / kind / name).glob("*.mhclo" if kind != "skins" else "*.mhmat")))


def human(H, name, shape, targets=(), skin=None, clothes=(), hair=None, brows="eyebrow001", lashes="eyelashes01"):
    """shape: MakeHuman's macro values. Returns the body, the bones and the parts by name."""
    i = H._create_default_human_info_dict()
    p = i["phenotype"]; race = shape.pop("race", None)
    p.update(shape)
    if race: p["race"] = race
    i["name"] = name; i["targets"] = [dict(target=t, value=v) for t, v in targets]; i["rig"] = "default"
    s = H.get_default_deserialization_settings(); s["subdiv_levels"] = 0; s["load_clothes"] = False
    b = H.deserialize_from_dict(i, s)
    parts = {}
    for kind, n in [("eyes", "high-poly"), ("eyebrows", brows), ("eyelashes", lashes), ("teeth", "teeth_base"), ("hair", hair)] + [("clothes", c) for c in clothes]:
        if n: parts[n] = H.add_mhclo_asset(find(kind, n), b, asset_type=kind, subdiv_levels=0)
    if skin: H.set_character_skin(find("skins", skin), b, skin_type="MAKESKIN")
    rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    return b, rig, parts


def turn(rig, bone, axis, deg):
    """Turn a bone about a world axis through its head."""
    bpy.context.view_layer.update()
    p = rig.pose.bones[bone]
    m = rig.matrix_world @ p.matrix
    r = Matrix.Rotation(math.radians(deg), 4, Vector(axis)); c = Matrix.Translation(m.translation)
    p.matrix = rig.matrix_world.inverted() @ (c @ r @ c.inverted() @ m)
    bpy.context.view_layer.update()


def bake(o):
    """Freeze shape keys, bones and the rest into the mesh."""
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    m = o.matrix_world.copy(); o.modifiers.clear(); o.parent = None
    if o.data.shape_keys: o.shape_key_clear()
    o.data = me; o.matrix_world = m
    for q in me.polygons: q.use_smooth = True
    return o


def picture(path, data=False):
    im = bpy.data.images.load(str(path), check_existing=True)
    if data: im.colorspace_settings.name = "Non-Color"
    return im


class Nodes:
    """Short way to write a material."""
    def __init__(self, name):
        self.m = bpy.data.materials.new(name); self.m.use_nodes = True; self.t = self.m.node_tree
        self.b = self.t.nodes["Principled BSDF"]
    def add(self, kind, _in=None, **k):
        n = self.t.nodes.new(kind)
        for a, v in k.items(): setattr(n, a, v)
        for a, v in (_in or {}).items():
            if isinstance(v, bpy.types.NodeSocket): self.t.links.new(v, n.inputs[a])
            else: n.inputs[a].default_value = v
        return n
    def set(self, **k):
        for a, v in k.items():
            i = self.b.inputs[a.replace("_", " ")]
            if isinstance(v, bpy.types.NodeSocket): self.t.links.new(v, i)
            else: i.default_value = (*v, 1) if a.endswith("Color") and len(v) == 3 else v
        return self
    def math(self, op, a, b=0.0, clamp=False):
        return self.add("ShaderNodeMath", {0: a, 1: b}, operation=op, use_clamp=clamp).outputs[0]
    def mix(self, f, a, b, how="MIX"):
        n = self.t.nodes.new("ShaderNodeMix"); n.data_type = "RGBA"; n.blend_type = how
        for i, v in ((0, f), (6, a), (7, b)):
            if isinstance(v, bpy.types.NodeSocket): self.t.links.new(v, n.inputs[i])
            else: n.inputs[i].default_value = v if i == 0 else (*v, 1)
        return n.outputs[2]
    def ramp(self, f, *stops):
        n = self.add("ShaderNodeValToRGB", {0: f}); e = n.color_ramp.elements
        while len(e) < len(stops): e.new(0.5)
        for q, (p, c) in zip(e, stops): q.position = p; q.color = (*c, 1) if len(c) == 3 else c
        return n.outputs[0]
    def noise(self, scale, detail=6, rough=.6, vec=None, kind="ShaderNodeTexNoise"):
        d = {"Scale": scale, "Detail": detail, "Roughness": rough}
        if vec is not None: d["Vector"] = vec
        return self.add(kind, d).outputs[0]
    def obj(self): return self.add("ShaderNodeTexCoord").outputs["Object"]
    def bump(self, h, strength=.3, dist=.002, normal=None):
        d = {"Height": h, "Strength": strength, "Distance": dist}
        if normal is not None: d["Normal"] = normal
        return self.add("ShaderNodeBump", d).outputs[0]


srgb = lambda r, g, b: tuple((x / 255) ** 2.2 for x in (r, g, b))


def fabric(name, folder, colour, dirt=srgb(70, 55, 38), keep=.0, rough=.88, weave=900, contrast=1.0, dust=.35):
    """A photographed garment in another colour: its light and dark stay, its hue goes. Woven threads and dust are added."""
    n = Nodes(name); d = DATA / "clothes" / folder
    pic = next(p for p in d.iterdir() if "diffuse" in p.name.lower()); nor = [p for p in d.iterdir() if "normal" in p.name.lower()]
    im = picture(pic); a = np.empty(len(im.pixels), np.float32); im.pixels.foreach_get(a); a = a.reshape(-1, 4)
    tex = n.add("ShaderNodeTexImage", image=im)
    grey = n.add("ShaderNodeRGBToBW", {0: tex.outputs[0]}).outputs[0]
    return n, tex, grey, (picture(nor[0], True) if nor else None)


def finish(n, base, rough, height=None, nor=None, strength=.35, dist=.0006, nstr=1.0):
    nn = None
    if nor is not None:
        t = n.add("ShaderNodeTexImage", image=nor); nn = n.add("ShaderNodeNormalMap", {"Strength": nstr, "Color": t.outputs[0]}).outputs[0]
    if height is not None: nn = n.bump(height, strength, dist, nn)
    n.set(Base_Color=base, Roughness=rough)
    if nn is not None: n.set(Normal=nn)
    return n.m


def stage(size=(700, 1300), samples=48, back=None):
    sc = bpy.context.scene
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (.42, .50, .60, 1); bg.inputs[1].default_value = .45
    def lamp(name, at, to, size, power, col):
        l = bpy.data.objects.new(name, bpy.data.lights.new(name, "AREA")); l.data.size = size; l.data.energy = power; l.data.color = col
        l.location = at; l.rotation_euler = (Vector(at) - Vector(to)).to_track_quat("Z", "Y").to_euler(); sc.collection.objects.link(l)
    lamp("key", (-2.2, -2.8, 3.2), (0, 0, 1.2), 1.1, 260, (1, .93, .84))
    lamp("rim", (2.0, 2.4, 2.9), (0, 0, 1.3), 1.1, 190, (.86, .93, 1))
    lamp("rim2", (-2.4, 2.0, 2.2), (0, 0, 1.2), .9, 120, (1, .9, .78))
    lamp("fill", (2.6, -2.6, 1.2), (0, 0, 1.0), 2.4, 45, (.85, .92, 1))
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
    sc.render.engine = "CYCLES"
    pr = bpy.context.preferences.addons["cycles"].preferences
    pr.compute_device_type = "OPTIX"; pr.get_devices()
    for x in pr.devices: x.use = x.type == "OPTIX"
    sc.cycles.device = "GPU"; sc.cycles.samples = samples; sc.cycles.use_denoising = True; sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.cycles.max_bounces = 6; sc.cycles.transparent_max_bounces = 24
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
    sc.render.film_transparent = True
    return cam


def shoot(cam, out, at, span, az=0, el=3, size=None, lens=70, samples=None):
    """span: metres shown from top to bottom."""
    sc = bpy.context.scene
    if size: sc.render.resolution_x, sc.render.resolution_y = size
    if samples: sc.cycles.samples = samples
    a, e = math.radians(az), math.radians(el)
    d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 24; cam.data.lens = lens
    cam.location = Vector(at) + d * (span * lens / 24); cam.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    sc.render.filepath = str(out); bpy.ops.render.render(write_still=True)


# ------------------------------------------------------------------ stance
def aim(rig, bone, to, end=None):
    """Turn a bone so that the line from its head to the head of `end` (or to its own tail) points along `to`."""
    bpy.context.view_layer.update()
    p = rig.pose.bones[bone]; h = rig.matrix_world @ p.head
    e = rig.matrix_world @ (rig.pose.bones[end].head if end else p.tail)
    q = (e - h).rotation_difference(Vector(to).normalized() * (e - h).length)
    m = rig.matrix_world @ p.matrix; c = Matrix.Translation(h)
    p.matrix = rig.matrix_world.inverted() @ (c @ q.to_matrix().to_4x4() @ c.inverted() @ m)
    bpy.context.view_layer.update()


def relax(rig, spread=13, curl=1.0, bend=-.30, turn_head=0, nod=0, step_=.0, left=None, right=None, grip=1.0):
    """Arms hang, fingers half closed, weight on one leg. left/right: own (upper arm, forearm) directions."""
    s = math.sin(math.radians(spread)); c = -math.cos(math.radians(spread))
    for k, own, m in (("L", left, 1), ("R", right, -1)):
        turn(rig, "clavicle." + k, (0, 1, 0), 5 * m)
        up, low = own or ((s, .05, c), (s * .55, bend, c))
        aim(rig, "upperarm01." + k, (up[0] * m, up[1], up[2]), "lowerarm01." + k); aim(rig, "lowerarm01." + k, (low[0] * m, low[1], low[2]), "wrist." + k)
        W = rig.matrix_world; P = rig.pose.bones
        across = (W @ P["finger2-1." + k].head - W @ P["finger5-1." + k].head).normalized()
        for i, d in enumerate(((12, 12), (22, 30, 20), (28, 34, 22), (33, 38, 24), (38, 42, 26))):
            for j, deg in enumerate(d):
                b = f"finger{i + 1}-{j + (2 if i == 0 else 1)}.{k}"
                turn(rig, b, across, -deg * (curl if m > 0 else curl * grip) * m * (1 if i else .6))
    if step_:
        aim(rig, "upperleg01.R", (-.10, -.16 * step_, -1), "lowerleg01.R"); aim(rig, "lowerleg01.R", (-.02, .10 * step_, -1), "foot.R")
        aim(rig, "upperleg01.L", (.07, .03 * step_, -1), "lowerleg01.L"); aim(rig, "lowerleg01.L", (.02, .05 * step_, -1), "foot.L")
    if turn_head: turn(rig, "neck02", (0, 0, 1), turn_head * .4); turn(rig, "head", (0, 0, 1), turn_head * .6)
    if nod: turn(rig, "head", (1, 0, 0), nod)


def strip_hidden(b, parts):
    """Take away the skin that lies under clothes, and the helper points."""
    kill = [g.index for g in b.vertex_groups if g.name.startswith("Delete.")]
    body = b.vertex_groups["body"].index
    drop = {v.index for v in b.data.vertices if any(g.group in kill for g in v.groups) or not any(g.group == body for g in v.groups)}
    import bmesh
    bm = bmesh.new(); bm.from_mesh(b.data); bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.verts[i] for i in drop], context="VERTS"); bm.to_mesh(b.data); bm.free()


def subsurf(o, k=1):
    m = o.modifiers.new("s", "SUBSURF"); m.levels = m.render_levels = k; return o


# ------------------------------------------------------------------ things made of points
def mesh(name, v, f, mat=None, uv=None, smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, x)) for x in v], [], [tuple(map(int, q)) for q in f]); me.update()
    if uv is not None:
        l = me.uv_layers.new(name="uv"); l.data.foreach_set("uv", np.asarray(uv, np.float32)[np.array([i for q in f for i in q])].ravel())
    for q in me.polygons: q.use_smooth = smooth
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    if mat: me.materials.append(mat)
    return o


def smooth_line(pts, n):
    p = np.asarray(pts, float); q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); out = []
    for t in np.linspace(0, len(p) - 1 - 1e-9, n):
        i = int(t); u = t - i; a, b, c, d = q[i:i + 4]
        out.append(.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3))
    return np.array(out)


def tree(*objs):
    """One search tree over several baked objects."""
    from mathutils.bvhtree import BVHTree
    V, F = [], []
    for o in objs:
        k = len(V); V += [o.matrix_world @ v.co for v in o.data.vertices]; F += [[i + k for i in p.vertices] for p in o.data.polygons]
    return BVHTree.FromPolygons(V, F)


def strap(name, pts, width, mat, bvh=None, off=.004, thick=.003, n=90, normal=None, soft=4, across=4):
    """A band that lies on the surface."""
    L = smooth_line(pts, n); N = np.zeros_like(L)
    for i, p in enumerate(L):
        if bvh is not None:
            h, nn, _, dist = bvh.find_nearest(Vector(p))
            nn = np.array(nn)
            if normal is not None and nn @ np.asarray(normal) < -.3: nn = -nn
            if dist < .07: L[i] = np.array(h) + nn * off
            N[i] = nn
        else: N[i] = normal
    for _ in range(soft):
        for A in (L, N): A[1:-1] = (A[:-2] + 2 * A[1:-1] + A[2:]) / 4
    T = np.gradient(L, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); N -= T * (N * T).sum(1, keepdims=True); N /= np.linalg.norm(N, axis=1, keepdims=True)
    B = np.cross(T, N); s = np.linspace(-.5, .5, across + 1)
    V = np.array([p + b * x * width for p, b in zip(L, B) for x in s]); m = across + 1
    if bvh is not None:
        for i in range(len(V)):
            h, nn, _, dist = bvh.find_nearest(Vector(V[i]))
            sd = (V[i] - np.array(h)) @ np.array(nn)
            if dist < .04 and sd < off * .8: V[i] = V[i] + np.array(nn) * (off * .8 - sd)
    F = [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(n - 1) for j in range(across)]
    ln = np.r_[0, np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))]
    uv = np.array([(x + .5, y) for y in ln / width for x in s])
    o = mesh(name, V, F, mat, uv); q = o.modifiers.new("t", "SOLIDIFY"); q.thickness = thick; q.offset = 1
    q = o.modifiers.new("b", "BEVEL"); q.width = thick * .35; q.segments = 2; q.limit_method = "ANGLE"
    return o, L, N


def tube(name, pts, r, mat, n=200, sides=10, smooth_=True):
    c = bpy.data.curves.new(name, "CURVE"); c.dimensions = "3D"; s = c.splines.new("POLY")
    P = smooth_line(pts, n) if smooth_ else np.asarray(pts); s.points.add(len(P) - 1)
    s.points.foreach_set("co", np.c_[P, np.ones(len(P))].astype(np.float32).ravel())
    if np.ndim(r): s.points.foreach_set("radius", np.interp(np.linspace(0, 1, len(P)), np.linspace(0, 1, len(r)), r).astype(np.float32)); c.bevel_depth = 1
    else: c.bevel_depth = r
    c.bevel_resolution = sides // 2; c.use_fill_caps = True; s.use_smooth = True
    o = bpy.data.objects.new(name, c); bpy.context.scene.collection.objects.link(o); c.materials.append(mat); return o


def blob(name, size, at, mat, power=5., rot=(0, 0, 0), k=4, shape=None):
    """A soft-cornered box, for bags and pouches."""
    bpy.ops.mesh.primitive_cube_add(size=2); o = bpy.context.object; o.name = name
    m = o.modifiers.new("s", "SUBSURF"); m.subdivision_type = "SIMPLE"; m.levels = k; bpy.ops.object.modifier_apply(modifier="s")
    v = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", v); v = v.reshape(-1, 3)
    v /= (np.abs(v) ** power).sum(1, keepdims=True) ** (1 / power)
    if shape: v = shape(v)
    v = v * np.asarray(size) / 2
    o.data.vertices.foreach_set("co", v.ravel()); o.data.update()
    for q in o.data.polygons: q.use_smooth = True
    o.location = at; o.rotation_euler = [math.radians(a) for a in rot]; o.data.materials.append(mat); bpy.context.view_layer.update(); return o


def rumple(o, h=.004, size=.05, seed=0, k=1):
    """Uneven, used surface."""
    if k: subsurf(o, k)
    t = bpy.data.textures.new("r%d" % seed, "CLOUDS"); t.noise_scale = size; t.noise_depth = 3
    m = o.modifiers.new("r", "DISPLACE"); m.texture = t; m.strength = h; m.mid_level = .5; m.texture_coords = "GLOBAL"; return o


def wrap(name, at, radius, width, turns, mat, rise=0., n=420, m=14, pleat=5, deep=.006, seed=1, tilt=0., start=0., grow=.006, squash=1.0, height=None):
    """A long cloth wound round something: at(t)->centre, radius(t, angle)->distance. Pleats run along the cloth."""
    rng = np.random.default_rng(seed); ph = rng.uniform(0, 6.28, 12); V, uv = [], []
    for i in range(n):
        t = i / (n - 1); a = start + t * turns * 2 * np.pi; c = np.asarray(at(t), float)
        for j in range(m):
            s = j / (m - 1) - .5
            r = radius(t, a, s) + grow * t * turns + deep * (np.sin(s * pleat * 6.28 + ph[0] + .8 * np.sin(a * .9 + ph[1])) * .6 + .5 * np.sin(s * pleat * 2.3 * 6.28 + a * 1.1 + ph[2])) + .004 * np.sin(2.3 * a + ph[3] + 5 * s) - .012 * (2 * s) ** 4
            z = (height(t, a) if height else rise * t) + s * width * (1 + .18 * np.sin(1.7 * a + ph[4])) + tilt * np.sin(a + ph[5]) + .004 * np.sin(3.1 * a + ph[6])
            V.append(c + [r * np.sin(a), -r * np.cos(a) * squash, z]); uv.append((s * width * 10, t * turns * 6))
    F = [(i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1) for i in range(n - 1) for j in range(m - 1)]
    o = mesh(name, V, F, mat, uv); q = o.modifiers.new("t", "SOLIDIFY"); q.thickness = .0025; q.offset = 0; subsurf(o, 1); return o


# ------------------------------------------------------------------ hair
def hair_curves(name, P, R, mat):
    """P: hairs x points x 3."""
    h = bpy.data.hair_curves.new(name); m, k = P.shape[:2]; h.add_curves([k] * m)
    h.attributes["position"].data.foreach_set("vector", P.astype(np.float32).ravel())
    a = h.attributes.get("radius") or h.attributes.new("radius", "FLOAT", "POINT")
    a.data.foreach_set("value", np.broadcast_to(R, (m, k)).astype(np.float32).ravel())
    o = bpy.data.objects.new(name, h); bpy.context.scene.collection.objects.link(o); h.materials.append(mat); return o


def hair_mat(name, colour, rough=.32, vary=.25, grey=0.):
    n = Nodes(name); t = n.t; t.nodes.remove(n.b)
    inf = n.add("ShaderNodeHairInfo").outputs["Random"]
    c = n.mix(n.math("MULTIPLY", inf, vary * 2), colour, tuple(min(1, x * 2.6 + .01) for x in colour))
    if grey: c = n.mix(n.math("LESS_THAN", n.math("FRACT", n.math("MULTIPLY", inf, 37.7)), grey), colour, (.52, .50, .47))
    h = n.add("ShaderNodeBsdfHairPrincipled", {"Color": c, "Roughness": rough, "Radial Roughness": .4, "Random Roughness": .3}, parametrization="COLOR")
    t.links.new(h.outputs[0], t.nodes["Material Output"].inputs[0]); return n.m


def flow(png):
    """Direction of the painted strands in a hair picture: angle of the lines, from the picture's own structure (made by flow.py)."""
    return np.load(png)


def strands(o, field, n, mat, length=.07, pts=9, r=.00006, lift=.002, seed=3, wander=.10, down=(0, .25, -1)):
    """Hairs that follow the painted strands on a hair mesh. field: size x size x 2 unit directions in the picture."""
    from mathutils.bvhtree import BVHTree
    from mathutils.geometry import barycentric_transform
    rng = np.random.default_rng(seed); me = o.data; me.calc_loop_triangles(); M = np.array(o.matrix_world)
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    T = np.empty(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get("vertices", T); T = T.reshape(-1, 3)
    LT = np.empty(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get("loops", LT); LT = LT.reshape(-1, 3)
    uv = np.empty(len(me.loops) * 2); me.uv_layers.active.data.foreach_get("uv", uv); uv = uv.reshape(-1, 2)[LT]
    p = co[T]; e1, e2 = p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]; d1, d2 = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
    det = d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]; det = np.where(np.abs(det) < 1e-12, 1e-12, det)
    du = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) / det[:, None]; dv = (e2 * d1[:, 0:1] - e1 * d2[:, 0:1]) / det[:, None]
    nor = np.cross(e1, e2); area = np.linalg.norm(nor, axis=1); nor /= np.maximum(area, 1e-12)[:, None]
    S = field.shape[0]; c = uv.mean(1) % 1; fd = field[((1 - c[:, 1]) * (S - 1)).astype(int), (c[:, 0] * (S - 1)).astype(int)]
    tan = du * fd[:, :1] - dv * fd[:, 1:2]; tan /= np.maximum(np.linalg.norm(tan, axis=1, keepdims=True), 1e-9)
    bvh = BVHTree.FromPolygons([Vector(x) for x in co], T.tolist())
    out = np.zeros((n, pts, 3)); q = rng.choice(len(T), n, p=area / area.sum()); a, b = rng.random(n), rng.random(n); f = a + b > 1; a[f], b[f] = 1 - a[f], 1 - b[f]
    x = p[q, 0] + a[:, None] * e1[q] + b[:, None] * e2[q]; cent = co.mean(0); down = np.asarray(down, float)
    for i in range(n):
        y, k = x[i], q[i]; t = tan[k] * (1 if tan[k] @ down >= 0 else -1); st = length * rng.uniform(.5, 1.3) / pts; up = lift * rng.random() ** 1.5; w = rng.normal(0, wander)
        for j in range(pts):
            nn = nor[k] * (1 if nor[k] @ (y - cent) >= 0 else -1)
            out[i, j] = y + nn * up * (.35 + .65 * j / pts)
            g = tan[k] * (1 if tan[k] @ t >= 0 else -1); t = t * .5 + g * .5 + np.cross(nn, g) * w * .25; t /= np.linalg.norm(t)
            h, _, k2, _ = bvh.find_nearest(Vector(y + t * st))
            if h is None: break
            y, k = np.array(h), k2
    R = r * np.r_[np.linspace(.8, 1, 3), np.linspace(1, .25, pts - 3)]
    return hair_curves(o.name + "_strands", out, R[None], mat)


def grow(o, weight, n, mat, length, direction, pts=7, r=.00005, lift=.45, curl=.25, seed=5, fall=.0):
    """Hairs on the skin: weight(points)->density, length and direction may be functions of the points."""
    rng = np.random.default_rng(seed); me = o.data; me.calc_loop_triangles(); M = np.array(o.matrix_world)
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    no = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("normal", no); no = no.reshape(-1, 3)
    T = np.empty(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get("vertices", T); T = T.reshape(-1, 3)
    p = co[T]; ar = np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1)
    w = ar * np.clip(weight(p.mean(1), no[T].mean(1)), 0, 1); q = rng.choice(len(T), n, p=w / w.sum())
    a, b = rng.random(n), rng.random(n); f = a + b > 1; a[f], b[f] = 1 - a[f], 1 - b[f]; wt = np.stack([1 - a - b, a, b], 1)[..., None]
    x = (p[q] * wt).sum(1); nn = (no[T[q]] * wt).sum(1); nn /= np.linalg.norm(nn, axis=1, keepdims=True)
    d = direction(x, nn) if callable(direction) else np.broadcast_to(np.asarray(direction, float), x.shape)
    d = d - nn * (d * nn).sum(1, keepdims=True) * .85; d /= np.linalg.norm(d, axis=1, keepdims=True)
    L = (length(x, nn) if callable(length) else np.full(n, length)) * np.clip(rng.normal(1, .22, n), .4, 1.6)
    s = np.linspace(0, 1, pts)[None, :, None]; wv = rng.normal(0, curl, (n, 1, 3)); ph = rng.uniform(0, 6.28, (n, 1, 1))
    P = x[:, None] + L[:, None, None] * (d[:, None] * s * (1 - .3 * lift) + nn[:, None] * lift * (s - .6 * s ** 2) + wv * s ** 2 * .6 + wv * .12 * np.sin(s * 7 + ph) - np.array([0, 0, fall]) * s ** 2)
    R = r * np.r_[1, np.linspace(1, .3, pts - 1)]
    return hair_curves(o.name + "_hair%d" % seed, P, R[None], mat)


# ------------------------------------------------------------------ surfaces
def skin(o, folder, tint=(1, 1, 1), rough=.46, sss=.10, dirt=.12, sat=1.0):
    n = Nodes("skin_" + folder); d = DATA / "skins" / folder
    pic = max((p for p in d.iterdir() if p.suffix.lower() in (".png", ".jpg") and not any(w in p.name.lower() for w in ("norm", "bump", "spec"))), key=lambda p: p.stat().st_size)
    uv = n.add("ShaderNodeTexCoord").outputs["UV"]; ob = n.obj()
    t = n.add("ShaderNodeTexImage", image=picture(pic)); c = n.mix(1.0, n.add("ShaderNodeHueSaturation", {"Saturation": sat, "Color": t.outputs[0]}).outputs[0], tint, "MULTIPLY")
    blotch = n.noise(9, 5, .6, ob); c = n.mix(n.math("MULTIPLY", n.math("SUBTRACT", blotch, .45, True), dirt * 4, True), c, srgb(96, 66, 46))
    pores = n.add("ShaderNodeTexVoronoi", {"Scale": 1500, "Vector": ob}).outputs[0]; fine = n.noise(420, 4, .7, ob)
    h = n.math("ADD", n.math("MULTIPLY", pores, .5), n.math("MULTIPLY", fine, .6))
    n.set(Base_Color=c, Roughness=n.math("ADD", n.math("MULTIPLY", n.noise(60, 4, .6, ob), .22), rough - .11), Normal=n.bump(h, .22, .0006), Subsurface_Weight=sss, Subsurface_Radius=(1, .35, .2), Subsurface_Scale=.012)
    n.b.inputs["Specular IOR Level"].default_value = .45
    o.data.materials.clear(); o.data.materials.append(n.m); return n.m


def garment(name, folder, colour, mean, amount=1.0, dust=srgb(128, 104, 74), dusty=.30, low=None, rough=.86, weave=700, wear=.35):
    """A photographed garment in another colour: light and dark of the photo stay, its hue goes. low: height up to which it is dusty."""
    n = Nodes(name); d = DATA / "clothes" / folder; ob = n.obj()
    pic = next(p for p in d.iterdir() if "diffuse" in p.name.lower()); nor = next(p for p in d.iterdir() if "normal" in p.name.lower())
    g = n.add("ShaderNodeRGBToBW", {0: n.add("ShaderNodeTexImage", image=picture(pic)).outputs[0]}).outputs[0]
    g = n.math("POWER", n.math("DIVIDE", g, mean), amount)
    k = n.add("ShaderNodeCombineColor", {0: g, 1: g, 2: g}).outputs[0]; c = n.mix(1.0, k, colour, "MULTIPLY")
    c = n.mix(n.math("MULTIPLY", n.math("SUBTRACT", n.noise(7, 7, .65, ob), .42, True), wear * 3, True), c, tuple(x * .45 for x in colour))
    dst = n.math("MULTIPLY", n.math("SUBTRACT", n.noise(16, 6, .7, ob), .40, True), dusty * 3, True)
    if low:
        z = n.add("ShaderNodeSeparateXYZ", {0: ob}).outputs[2]; f = n.math("SUBTRACT", 1, n.math("DIVIDE", z, low), True)
        dst = n.math("MAXIMUM", dst, n.math("MULTIPLY", n.math("POWER", f, 1.3), n.math("ADD", n.noise(22, 7, .7, ob), .25), True))
    c = n.mix(dst, c, dust)
    nn = n.add("ShaderNodeNormalMap", {"Strength": 1.3, "Color": n.add("ShaderNodeTexImage", image=picture(nor, True)).outputs[0]}).outputs[0]
    th = n.math("ADD", n.noise(weave, 2, .5, ob), n.math("MULTIPLY", n.noise(60, 5, .6, ob), .8))
    n.set(Base_Color=c, Roughness=rough, Normal=n.bump(th, .35, .0012, nn), Sheen_Weight=.25); n.b.inputs["Specular IOR Level"].default_value = .25
    return n.m


def cloth_mat(name, colour, second=None, rough=.9, weave=800, wear=.3, dust=srgb(120, 98, 70), dusty=.25, stripes=None, sheen=.35, bump=.45):
    """Hand-woven cloth without a photo. stripes: (across=0/along=1, how many, width, colour) on the piece's own UV."""
    n = Nodes(name); ob = n.obj(); c = n.mix(n.noise(11, 6, .65, ob), tuple(x * (1 - wear) for x in colour), tuple(min(1, x * (1 + wear)) for x in colour))
    if second is not None: c = n.mix(n.ramp(n.noise(5, 6, .7, ob), (.45, (0, 0, 0)), (.62, (1, 1, 1))), c, second)
    if stripes:
        s = n.add("ShaderNodeSeparateXYZ", {0: n.add("ShaderNodeTexCoord").outputs["UV"]}).outputs[stripes[0]]
        k = n.math("LESS_THAN", n.math("FRACT", n.math("MULTIPLY", s, stripes[1])), stripes[2]); c = n.mix(k, c, stripes[3])
    c = n.mix(n.math("MULTIPLY", n.math("SUBTRACT", n.noise(14, 6, .7, ob), .42, True), dusty * 3, True), c, dust)
    h = n.math("ADD", n.noise(weave, 2, .5, ob), n.math("MULTIPLY", n.noise(90, 5, .6, ob), .9))
    n.set(Base_Color=c, Roughness=rough, Normal=n.bump(h, bump, .0014), Sheen_Weight=sheen); n.b.inputs["Specular IOR Level"].default_value = .2; return n.m


def leather(name, colour, rough=.55, worn=srgb(150, 110, 72)):
    n = Nodes(name); ob = n.obj(); f = n.noise(24, 8, .7, ob); c = n.mix(f, tuple(x * .55 for x in colour), colour)
    c = n.mix(n.ramp(n.noise(60, 8, .75, ob), (.56, (0, 0, 0)), (.75, (.8, .8, .8))), c, worn)
    v = n.add("ShaderNodeTexVoronoi", {"Scale": 420, "Vector": ob}).outputs[0]; h = n.math("ADD", n.math("MULTIPLY", v, .5), f)
    n.set(Base_Color=c, Roughness=n.math("ADD", rough - .1, n.math("MULTIPLY", f, .25)), Normal=n.bump(h, .4, .001)); return n.m


def metal(name, colour, rough=.35, dark=.55):
    n = Nodes(name); ob = n.obj(); f = n.noise(45, 8, .7, ob); n.set(Base_Color=n.mix(n.ramp(f, (.35, (0, 0, 0)), (.65, (1, 1, 1))), tuple(x * (1 - dark) for x in colour), colour), Metallic=1.0, Roughness=n.math("ADD", rough - .1, n.math("MULTIPLY", f, .3)), Normal=n.bump(f, .15, .001)); return n.m


def rope_mat(name, colour=srgb(176, 146, 98)):
    n = Nodes(name); uv = n.add("ShaderNodeTexCoord").outputs["UV"]; s = n.add("ShaderNodeSeparateXYZ", {0: uv})
    w = n.math("SINE", n.math("MULTIPLY", n.math("ADD", n.math("MULTIPLY", s.outputs[0], 90.0), s.outputs[1]), 6.283 * 3)); ob = n.obj()
    c = n.mix(n.math("ADD", n.math("MULTIPLY", w, .35), .5), tuple(x * .35 for x in colour), colour); c = n.mix(n.noise(300, 3, .6, ob), c, tuple(x * .6 for x in colour))
    n.set(Base_Color=c, Roughness=.9, Normal=n.bump(n.math("ADD", w, n.noise(600, 3, .6, ob)), .8, .002)); return n.m


def wood_mat(name, colour=srgb(104, 74, 48), scale=(30, 30, 3)):
    n = Nodes(name); m = n.add("ShaderNodeMapping", {"Vector": n.obj(), "Scale": scale}).outputs[0]; g = n.noise(3, 9, .7, m); f = n.noise(9, 6, .7, m)
    c = n.mix(n.ramp(g, (.3, (0, 0, 0)), (.7, (1, 1, 1))), tuple(x * .3 for x in colour), colour)
    n.set(Base_Color=c, Roughness=.68, Normal=n.bump(n.math("ADD", g, n.math("MULTIPLY", f, .5)), .55, .003)); return n.m


# ------------------------------------------------------------------ falling cloth
def drape(o, on, frames=50, pin=None, thick=.004, mass=.3, bend=.5, stiff=15, self_=True, gap=.005, quality=6, shrink=0.0):
    """Lets a flat piece fall on baked objects, then freezes it. pin: weight for every point."""
    sc = bpy.context.scene; sc.frame_start, sc.frame_end = 1, frames; mods = []
    for q in on:
        m = q.modifiers.new("hit", "COLLISION"); q.collision.thickness_outer = gap; q.collision.cloth_friction = 25; mods.append((q, m))
    m = o.modifiers.new("cloth", "CLOTH"); s = m.settings; s.quality = quality; s.mass = mass; s.air_damping = 1.5
    s.tension_stiffness = s.compression_stiffness = stiff; s.shear_stiffness = 5; s.bending_stiffness = bend; s.bending_damping = .5; s.tension_damping = s.compression_damping = 5; s.shrink_min = shrink
    if pin is not None:
        g = o.vertex_groups.new(name="pin")
        for i, w in enumerate(pin):
            if w > 0: g.add([i], float(w), "REPLACE")
        s.vertex_group_mass = "pin"
    k = m.collision_settings; k.collision_quality = 3; k.distance_min = gap; k.use_self_collision = self_; k.self_distance_min = .004
    m.point_cache.frame_start, m.point_cache.frame_end = 1, frames
    for f in range(1, frames + 1): sc.frame_set(f)
    bake(o); sc.frame_set(1)
    for q, a in mods: q.modifiers.remove(a)
    t = o.modifiers.new("t", "SOLIDIFY"); t.thickness = thick; t.offset = 0; subsurf(o, 1); return o


def sheet(name, at, nu, nv, mat):
    """A cloth from a function (u, v in 0..1) -> point."""
    V = [at(i / (nu - 1), j / (nv - 1)) for i in range(nu) for j in range(nv)]
    F = [(i * nv + j, (i + 1) * nv + j, (i + 1) * nv + j + 1, i * nv + j + 1) for i in range(nu - 1) for j in range(nv - 1)]
    return mesh(name, V, F, mat, [(i / (nu - 1), j / (nv - 1)) for i in range(nu) for j in range(nv)])


def band(name, centre, rx, ry, width, thick, mat, tilt=(0, 0), pleat=4, deep=.004, seed=0, n=160, m=22, twist=.5):
    """One turn of a turban: a flat pleated ring. tilt: (forward, sideways) in degrees."""
    rng = np.random.default_rng(seed); ph = rng.uniform(0, 6.28, 8); V, uv = [], []
    R = np.array(Matrix.Rotation(math.radians(tilt[0]), 3, "X") @ Matrix.Rotation(math.radians(tilt[1]), 3, "Y"))
    for i in range(n):
        a = i / n * 2 * np.pi; o = np.array([np.sin(a), -np.cos(a), 0])
        for j in range(m):
            b = j / m * 2 * np.pi; h = np.sin(b) * width / 2 * (1 + .13 * np.sin(2 * a + ph[0])); s = h / width
            k = thick * np.sign(np.cos(b)) * abs(np.cos(b)) ** .6 / 2 + (deep * (np.sin(s * pleat * 6.28 + ph[1] + twist * np.sin(a * 2 + ph[2])) + .5 * np.sin(s * pleat * 13 + ph[3] + a)) if np.cos(b) > 0 else 0)
            w = .003 * np.sin(3 * a + ph[4]) + .002 * np.sin(7 * a + ph[5])
            V.append(np.asarray(centre) + R @ (o * [rx + k + w, ry + k + w, 0] + [0, 0, h + w])); uv.append((s, i / n * 8))
    F = [(i * m + j, ((i + 1) % n) * m + j, ((i + 1) % n) * m + (j + 1) % m, i * m + (j + 1) % m) for i in range(n) for j in range(m)]
    return subsurf(mesh(name, V, F, mat, uv))


def outline(T, centre, reach=.24, gap=.006, other=.15):
    """For wrap(): distance from the middle to the outside of what is there, seen from inside, so that arms are left out."""
    def f(t, a, s):
        c = np.asarray(centre(t) if callable(centre) else centre, float); d = Vector((math.sin(a), -math.cos(a), 0)); far = None; o = Vector(c); r = 0
        for _ in range(6):
            h = T.ray_cast(o, d, reach - r)
            if h[0] is None: break
            r += h[3]; far = r; o = h[0] + d * .001; r += .001
        return (far if far else other) + gap
    return f


def cuff(name, way, f, width, thick, mat, shape=lambda s, a: 0 * a, n=160, m=26, tilt=0.):
    """A closed ring worn on the body. way(t in 0..1)->middle, f: outline(), shape(s, a)->carving in metres (s: -1..1 across)."""
    V = []
    for i in range(n):
        a = i / n * 2 * np.pi
        for j in range(m):
            b = j / m * 2 * np.pi; s = np.clip(1.15 * np.sin(b), -1, 1); out_ = np.cos(b) > 0; t = .5 + s / 2; c = np.asarray(way(t), float); r = f(t, a, 0) if j % 4 == 0 or i % 1 == 0 else 0
            r += (thick * min(1, 3 * np.cos(b)) + shape(s, a)) if out_ else -.004
            V.append(c + [r * np.sin(a), -r * np.cos(a), s * width / 2 + tilt * np.cos(a)])
    F = [(i * m + j, ((i + 1) % n) * m + j, ((i + 1) % n) * m + (j + 1) % m, i * m + (j + 1) % m) for i in range(n) for j in range(m)]
    return mesh(name, V, F, mat)


def lathe(name, prof, at, mat, n=128, carve=lambda a, i, r: 0.0, squash=1.0):
    """A turned shape: prof = [(radius, height)...]."""
    P = np.asarray(prof, float); V = [np.asarray(at) + [(r + carve(a, i / (len(P) - 1), r)) * math.sin(a), -(r + carve(a, i / (len(P) - 1), r)) * math.cos(a) * squash, z] for i, (r, z) in enumerate(P) for a in np.arange(n) / n * 2 * np.pi]
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(P) - 1) for j in range(n)]
    return mesh(name, V, F, mat)


def beads(name, P, r, mat, squash=1.0):
    """Beads along a line, as one mesh."""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=1); s = bpy.context.object; sv = np.array([v.co for v in s.data.vertices]); sf = [tuple(p.vertices) for p in s.data.polygons]; bpy.data.objects.remove(s)
    V, F = [], []
    for i, p in enumerate(P):
        k = len(V); q = r[i % len(r)] if np.ndim(r) else r; V += list(np.asarray(p) + sv * q * [1, 1, squash]); F += [tuple(x + k for x in f) for f in sf]
    return mesh(name, V, F, mat)


def even(pts, step):
    """Points at equal distances on a line."""
    L = smooth_line(pts, 600); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))]; t = np.arange(step / 2, d[-1], step); return np.stack([np.interp(t, d, L[:, i]) for i in range(3)], 1)
