"""Step 1. Run with Blender -b -P figure/queen/foundation.py.
Pose the installed CC0 MPFB figure and cache measurements, meshes and UVs in Saved/ForestQueen.
"""
import sys
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "characters"))
import people as mh

OUT = HERE.parents[1] / "Saved/ForestQueen"
OUT.mkdir(exist_ok=True, parents=True)
shape = dict(gender=0., age=.47, muscle=.52, weight=.43, height=.69, proportions=.94,
             race=dict(asian=.20, caucasian=.71, african=.09))
targets = [("head-diamond", .16), ("chin-width-decr", .36), ("nose-scale-horiz-decr", .24),
           ("nose-point-width-decr", .32), ("nose-scale-vert-decr", .1),
           ("mouth-upperlip-volume-incr", .28), ("mouth-lowerlip-volume-incr", .2),
           ("mouth-angles-up", .17), ("mouth-cupidsbow-incr", .2)]
for side in "lr":
    targets += [(side + "-" + name, amount) for name, amount in [
        ("ear-shape-pointed", 1.), ("ear-wing-incr", .65), ("cheek-bones-incr", .48),
        ("eye-scale-incr", .38), ("eye-corner2-up", .25)]]

body, rig, parts = mh.human(mh.start(), "ForestQueen", shape, targets, brows="eyebrow009", lashes="eyelashes03")
stance = ((.75, .04, -.73), (.82, -.23, -.58))
mh.relax(rig, curl=.24, left=stance, right=stance)
mh.strip_hidden(body, parts)
cache = {}
for name, obj in [("body", body), ("eyes", parts["high-poly"]), ("brow", parts["eyebrow009"]),
                  ("lash", parts["eyelashes03"])]:
    mh.bake(obj)
    me = obj.data
    points = np.array([obj.matrix_world @ v.co for v in me.vertices])
    if name == "body":
        base = np.array([0., 0., points[:, 2].min()])
        scale = 1.86 / (points[:, 2].max() - base[2])
    verts = (points - base) * scale
    print(name, len(verts), verts.min(0), verts.max(0), {f.loop_total for f in me.polygons})
    cache[name] = verts
    cache[name + "_loops"] = np.array([v.vertex_index for v in me.loops])
    cache[name + "_count"] = np.array([p.loop_total for p in me.polygons])
    cache[name + "_uv"] = np.array([p.uv for p in me.uv_layers.active.data])
for bone in ("head", "neck01", "upperarm01.L", "lowerarm01.L", "wrist.L", "finger3-1.L", "spine03"):
    cache[bone] = (np.array(rig.matrix_world @ rig.pose.bones[bone].head) - base) * scale
    print(bone, cache[bone])
np.savez(OUT / "foundation.npz", **cache)
