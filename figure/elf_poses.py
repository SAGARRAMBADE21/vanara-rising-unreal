"""Reads the plain figure's bones and a few of its poses, for figure/elf_bones.py (run inside the Unreal editor).

    python unreal/call.py figure/elf_poses.py   -> Saved/elf/mannequin.json

Changes nothing in the project."""
import unreal, json, os
root = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
ext = unreal.AnimPoseExtensions
def row(t):
    p, q, s = t.translation, t.rotation, t.scale3d
    return [p.x, p.y, p.z, q.x, q.y, q.z, q.w, s.x]
reg = unreal.AssetRegistryHelpers.get_asset_registry()
anims = [str(a.package_name) for f in ("/Game/Characters/Mannequins/Anims/Unarmed", "/Game/Swim") for a in reg.get_assets_by_path(f, True) if str(a.asset_class_path.asset_name) == "AnimSequence"]
skel = unreal.load_asset("/Game/Characters/Mannequins/Meshes/SK_Mannequin")
mesh = unreal.load_asset("/Game/Characters/Mannequins/Meshes/SKM_Quinn_Simple")
out = {"anims": anims, "ref": {}, "poses": {}}
opt = unreal.AnimPoseEvaluationOptions()
opt.set_editor_property("optional_skeletal_mesh", mesh)
opt.set_editor_property("should_retarget", True)
ref = ext.get_reference_pose(skel)
names = [str(n) for n in ext.get_bone_names(ref)]
out["names"] = names
out["ref"]["world"] = [row(ext.get_bone_pose(ref, n, unreal.AnimPoseSpaces.WORLD)) for n in names]
out["ref"]["local"] = [row(ext.get_bone_pose(ref, n, unreal.AnimPoseSpaces.LOCAL)) for n in names]
want = [a for a in anims if any(k in a for k in ("Walk_Fwd", "Jog_Fwd", "Run_Fwd", "Idle", "Crawl", "Tread"))][:7]
for a in want:
    anim = unreal.load_asset(a); length = anim.get_play_length()
    out["poses"][a] = {"length": length, "local": []}
    for i in range(6):
        pose = ext.get_anim_pose_at_time(anim, length * i / 6, opt)
        have = {str(n) for n in ext.get_bone_names(pose)}
        out["poses"][a]["local"].append([row(ext.get_bone_pose(pose, n, unreal.AnimPoseSpaces.LOCAL)) if n in have else None for n in names])
os.makedirs(root + "Saved/elf", exist_ok=True)
json.dump(out, open(root + "Saved/elf/mannequin.json", "w"))
f"{len(names)} bones, {len(anims)} moves, taken: {want}"
