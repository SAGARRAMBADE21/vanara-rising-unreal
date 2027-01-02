"""Reads the plain figure's walk, run, jump and fall, picture by picture (run inside the Unreal editor).

    python unreal/call.py figure/war_walks.py   -> Saved/warrior/walks.json, for figure/war_moves.py, which puts the sword into the hand

Changes nothing in the project."""
import json
import os

import unreal

ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
FROM, WALKS = "/Game/Characters/Mannequins/Anims/", dict(Walk="Unarmed/Walk/MF_Unarmed_Walk_Fwd", Run="Unarmed/Jog/MF_Unarmed_Jog_Fwd", Jump="Unarmed/Jump/MM_Jump", Fall="Unarmed/Jump/MM_Fall_Loop")
ext, local = unreal.AnimPoseExtensions, unreal.AnimPoseSpaces.LOCAL


def row(t):
    p, q = t.translation, t.rotation
    return [round(v, 5) for v in (p.x, p.y, p.z, q.x, q.y, q.z, q.w)]


options = unreal.AnimPoseEvaluationOptions()
options.set_editor_property("optional_skeletal_mesh", unreal.load_asset("/Game/Characters/Mannequins/Meshes/SKM_Quinn_Simple"))
options.set_editor_property("should_retarget", True)
ref = ext.get_reference_pose(unreal.load_asset("/Game/Characters/Mannequins/Meshes/SK_Mannequin"))
names = [str(n) for n in ext.get_bone_names(ref)]
out = dict(names=names, ref=[row(ext.get_bone_pose(ref, n, local)) for n in names], walks={})
for name, path in WALKS.items():
    anim = unreal.load_asset(FROM + path)
    long = anim.get_play_length()
    count = round(long * 30)
    poses = [ext.get_anim_pose_at_time(anim, min(long * i / count, long - 1e-4), options) for i in range(count + 1)]
    have = {str(n) for n in ext.get_bone_names(poses[0])}
    out["walks"][name] = dict(length=long, local=[[row(ext.get_bone_pose(p, n, local)) if n in have else None for n in names] for p in poses])
os.makedirs(ROOT + "Saved/warrior", exist_ok=True)
json.dump(out, open(ROOT + "Saved/warrior/walks.json", "w"))
str({n: (round(w["length"], 3), len(w["local"])) for n, w in out["walks"].items()})
