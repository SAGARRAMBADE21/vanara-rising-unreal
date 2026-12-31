"""Clay pictures for judging the form. blender -b --python look.py -- mesh.npz out.png [views] [size] [samples]
Several views come out as one strip (put together by strip.py)."""
import bpy, sys, os, numpy as np
from mathutils import Vector

args = sys.argv[sys.argv.index("--") + 1:]
src, out = args[0], args[1]
views = args[2].split(",") if len(args) > 2 else ["front", "q", "side", "back"]
size = [int(x) for x in args[3].split("x")] if len(args) > 3 else [450, 900]
samples = int(args[4]) if len(args) > 4 else 24
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
d = np.load(src)
parts = sorted({k.split(":")[0] for k in d.files if ":" in k}) or [""]


def mat(name, col, rough=0.55):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1)
    b.inputs["Roughness"].default_value = rough
    return m


for p in parts:
    v, f = d[p + ":v" if p else "v"], d[p + ":f" if p else "f"]
    me = bpy.data.meshes.new(p or "m")
    me.vertices.add(len(v)); me.vertices.foreach_set("co", v.astype(np.float32).ravel())
    k = f.shape[1]
    me.loops.add(f.size); me.loops.foreach_set("vertex_index", f.ravel().astype(np.int32))
    me.polygons.add(len(f)); me.polygons.foreach_set("loop_start", np.arange(0, f.size, k, dtype=np.int32))
    me.update(calc_edges=True); me.validate()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    o = bpy.data.objects.new(p or "m", me)
    sc.collection.objects.link(o)
    col = (0.20, 0.185, 0.17) if p in ("", "body") else {"eyes": (0.75, 0.74, 0.7), "cloth": (0.22, 0.24, 0.3)}.get(p, (0.4, 0.33, 0.2))
    me.materials.append(mat(p or "clay", col, 0.5 if p != "eyes" else 0.12))
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.35, 0.38, 0.42, 1)
w.node_tree.nodes["Background"].inputs[1].default_value = 0.35
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
lights = []
for n, e, s in (("key", 1.0, 1.6), ("rim", 0.9, 1.2), ("fill", 0.18, 3.0)):
    l = bpy.data.objects.new(n, bpy.data.lights.new(n, "AREA")); l.data.size = s; l["e"] = e
    sc.collection.objects.link(l); lights.append(l)
sc.render.engine = "CYCLES"
pr = bpy.context.preferences.addons["cycles"].preferences
if os.environ.get("CPU") != "1":
    pr.compute_device_type = "OPTIX"; pr.get_devices()
    for x in pr.devices: x.use = x.type == "OPTIX"
    sc.cycles.device = "GPU"
else:
    sc.render.threads_mode = "FIXED"; sc.render.threads = max((os.cpu_count() or 8) - 6, 2)
sc.cycles.samples = samples; sc.cycles.use_denoising = True
try: sc.cycles.denoiser = "OPENIMAGEDENOISE"
except Exception: pass
sc.cycles.max_bounces = 3
sc.render.resolution_x, sc.render.resolution_y = size
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
sc.view_settings.exposure = 0.25
H = Vector(d["head"]) if "head" in d.files else Vector((0, -0.05, 1.93))
W = Vector((0, 0, 1.03))
R = {"front": (W, 0, 0, 2.3), "q": (W, 38, 0, 2.3), "side": (W, 90, 0, 2.3), "back": (W, 180, 0, 2.3), "bq": (W, 215, 0, 2.3),
     "top": (Vector((0, 0, 1.55)), 0, 12, 1.0), "topb": (Vector((0, 0, 1.55)), 180, 8, 1.0), "topq": (Vector((0, 0, 1.55)), 40, 5, 1.0),
     "hf": (H, 0, 0, 0.36), "hq": (H, 38, 0, 0.36), "hs": (H, 90, 0, 0.36), "hl": (H, -30, -18, 0.36), "hu": (H, 25, 30, 0.36), "hb": (H, 140, 5, 0.40),
     "ff": (H + Vector((0, 0, -0.02)), 0, 0, 0.24), "fq": (H + Vector((0, 0, -0.02)), 35, 0, 0.24), "fs": (H + Vector((0, 0, -0.02)), 90, 0, 0.24),
     "ef": (H + Vector((0, 0, 0.012)), 0, 0, 0.13), "eq": (H + Vector((0, 0, 0.012)), 40, 0, 0.13),
     "gf": (Vector((0, 0, 1.5)), 0, 0, 1.0), "gb": (Vector((0, 0, 1.5)), 180, 0, 1.0), "gs": (Vector((0, 0, 1.5)), 90, 0, 1.0), "gl": (Vector((0, 0, 0.55)), 0, 0, 1.15), "glb": (Vector((0, 0, 0.55)), 180, 0, 1.15), "gls": (Vector((0, 0, 0.55)), 90, 0, 1.15),
     "hand": (Vector((0.52, -0.05, 0.86)), 60, 5, 0.36), "tail": (Vector((0, 0.1, 1.1)), 160, 12, 0.7), "foot": (Vector((0.15, -0.05, 0.1)), 40, 20, 0.45)}
flat = os.environ.get("ORTHO") == "1"
for name in views:
    at, az, el, span = R[name]
    a, e = np.radians(az), np.radians(el)
    dirv = Vector((np.sin(a) * np.cos(e), -np.cos(a) * np.cos(e), np.sin(e)))
    if flat:
        cam.data.type = "ORTHO"; cam.data.ortho_scale = span * max(1, size[0] / size[1]); dist = 6
    else:
        cam.data.type = "PERSP"; cam.data.sensor_fit = "VERTICAL"; cam.data.lens = 85; dist = span * 85 / 24
        cam.data.sensor_height = 24
    cam.location = at + dirv * dist
    cam.rotation_euler = (-dirv).to_track_quat("-Z", "Y").to_euler()
    right = Vector((np.cos(a), np.sin(a), 0)); up = Vector((0, 0, 1))
    k = span
    for l, off in zip(lights, (-right * 1.1 + up * 1.2 + dirv * 0.9, right * 1.3 + up * 0.9 - dirv * 0.9, right * 1.0 + up * 0.0 + dirv * 1.6)):
        l.location = at + off * k * 1.1
        l.rotation_euler = (l.location - at).to_track_quat("Z", "Y").to_euler()
        l.data.size = 0.7 * k; l.data.energy = l["e"] * 95 * k * k
    sc.render.filepath = f"{out[:-4]}_{name}.png"
    bpy.ops.render.render(write_still=True)
