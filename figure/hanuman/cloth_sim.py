"""Step 6b: gravity. blender -b --python cloth_sim.py -- cache/cloth_start.npz cache/cloth.npz [frames]"""
import bpy, sys, numpy as np
a = sys.argv[sys.argv.index("--") + 1:]
d = np.load(a[0]); frames = int(a[2]) if len(a) > 2 else 70
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


def make(name, v, f):
    me = bpy.data.meshes.new(name); me.from_pydata(v.tolist(), [], f.tolist()); me.update()
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o


b = make("body", d["cv"], d["cf"])
m = b.modifiers.new("c", "COLLISION")
b.collision.thickness_outer = 0.004; b.collision.cloth_friction = 12
c = make("cloth", d["v"], d["f"])
g = c.vertex_groups.new(name="pin")
for x in np.unique(d["pin"]):
    if x > 0: g.add(np.where(d["pin"] == x)[0].tolist(), float(x), "REPLACE")
m = c.modifiers.new("cloth", "CLOTH")
s = m.settings
s.quality = 7; s.mass = 0.22; s.air_damping = float(d["air"]) if "air" in d.files else 2.0
s.tension_stiffness = s.compression_stiffness = 18; s.shear_stiffness = 6; s.bending_stiffness = 0.35
s.tension_damping = s.compression_damping = 6; s.shear_damping = 5; s.bending_damping = 0.5
s.vertex_group_mass = "pin"; s.pin_stiffness = 1
k = m.collision_settings
k.collision_quality = 3; k.distance_min = 0.004; k.use_self_collision = bool(d["self"]); k.self_distance_min = 0.0028; k.self_friction = 4
m.point_cache.frame_start = 1; m.point_cache.frame_end = frames
sc.frame_start, sc.frame_end = 1, frames
for fr in range(1, frames + 1):
    sc.frame_set(fr)
    if fr % 5 == 0:
        dg = bpy.context.evaluated_depsgraph_get(); me = c.evaluated_get(dg).data
        v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3)
        print("frame", fr, v.min(0).round(3), v.max(0).round(3), flush=True)
        np.savez(a[1], v=v, f=d["f"], **{q: d[q] for q in d.files if q not in ("v", "f", "cv", "cf", "self")})
