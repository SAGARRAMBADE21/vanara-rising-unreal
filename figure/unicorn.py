"""Brings the unicorn with skeleton and movements into Unreal, on the elf's stage (run inside the Unreal editor).

    python unreal/call.py figure/bridge.py      first: opens the stage /Game/Tripo/Stage
    python unreal/call.py figure/unicorn.py     again after every change; it replaces what it made before

Reads ../sources/unicorn/unicorn_bones.glb (figure/unicorn_bones.py), Saved/unicorn/moves.json (figure/unicorn_moves.py)
and Saved/unicorn/ride.json (figure/ride.py). Writes /Game/Unicorn: mesh, skeleton, material, pictures, four movements and
the elf's two riding seats. No level of the game and no blueprint is touched."""
import json
import os

import unreal

STAGE, FOLDER = "/Game/Tripo/Stage", "/Game/Unicorn"
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
store = unreal.EditorAssetLibrary
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
SHOWN = [("Idle", 0.5, 600), ("Walk", 0.30, 1000), ("Trot", 0.20, 1400), ("Gallop", 0.14, 1800)]          # movement, second, place on the stage


def bring():
    assets = unreal.InterchangeGenericAssetsPipeline()
    assets.mesh_pipeline.set_editor_properties(dict(import_static_meshes=False, import_skeletal_meshes=True, create_physics_asset=False))
    assets.common_meshes_properties.set_editor_properties(dict(recompute_normals=False, recompute_tangents=True))
    stack = unreal.InterchangePipelineStackOverride()
    stack.add_pipeline(assets)
    stack.add_pipeline(unreal.load_asset("/Interchange/Pipelines/DefaultGLTFPipeline"))
    task = unreal.AssetImportTask()
    task.filename = os.path.abspath(os.path.join(ROOT, "../sources/unicorn/unicorn_bones.glb"))
    task.destination_path, task.options = FOLDER, stack
    task.automated = task.replace_existing = True
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])


def movement(name, mesh, fps, rows):
    """rows: bone -> list of (x, y, z, turn as x y z w) for every picture."""
    path = f"{FOLDER}/{name}"
    if store.does_asset_exist(path):
        anim = unreal.load_asset(path)
    else:
        maker = unreal.AnimSequenceFactory()
        maker.set_editor_property("target_skeleton", mesh.get_editor_property("skeleton"))
        maker.set_editor_property("preview_skeletal_mesh", mesh)
        anim = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, FOLDER, unreal.AnimSequence, maker)
    c = anim.get_editor_property("controller")
    c.open_bracket("unicorn")
    c.set_frame_rate(unreal.FrameRate(fps, 1))
    c.set_number_of_frames(unreal.FrameNumber(len(next(iter(rows.values()))) - 1))
    for bone, keys in rows.items():
        c.add_bone_curve(bone)
        c.set_bone_track_keys(bone, [unreal.Vector(*k[:3]) for k in keys], [unreal.Quat(*k[3:]) for k in keys], [unreal.Vector(1, 1, 1)] * len(keys))
    c.close_bracket()
    store.save_loaded_asset(anim, only_if_is_dirty=False)
    return anim


def main():
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if levels.is_in_play_in_editor() or not world or not world.get_path_name().startswith(STAGE):
        return "nothing was changed: open the stage first (figure/bridge.py)"
    for actor in actors.get_all_level_actors():
        if actor.get_actor_label().startswith("Unicorn"):
            actors.destroy_actor(actor)
    source, asset = os.path.join(ROOT, "../sources/unicorn/unicorn_bones.glb"), os.path.join(ROOT, "Content/Unicorn/unicorn_bones.uasset")
    if not os.path.exists(asset) or os.path.getmtime(asset) < os.path.getmtime(source):         # the big file only when it has changed
        bring()
    mesh = next(a for a in map(store.load_asset, store.list_assets(FOLDER)) if isinstance(a, unreal.SkeletalMesh))
    nanite = mesh.get_editor_property("nanite_settings")
    nanite.enabled = True
    mesh.set_editor_property("nanite_settings", nanite)
    data = json.load(open(os.path.join(ROOT, "Saved/unicorn/moves.json")))
    made = {n: movement(n, mesh, data["fps"], {b: [row[i] for row in rows] for i, b in enumerate(data["bones"])}) for n, rows in data["moves"].items()}
    elf = unreal.load_asset("/Game/Elf/elf_bones")
    seats = {n: movement(n, elf, 30, m["tracks"]) for n, m in json.load(open(os.path.join(ROOT, "Saved/unicorn/ride.json"))).items()}
    store.save_directory(FOLDER, only_if_is_dirty=False, recursive=True)
    for name, second, place in SHOWN:
        horse = actors.spawn_actor_from_object(mesh, unreal.Vector(place, 0, 0))
        horse.set_actor_label(f"Unicorn {name}")
        body = horse.skeletal_mesh_component
        body.set_update_animation_in_editor(True)
        body.override_animation_data(made[name], True, False, second, 1.0)
        if name in ("Idle", "Gallop"):
            rider = actors.spawn_actor_from_object(elf, unreal.Vector(place, 0, 0))
            rider.set_actor_label(f"Unicorn rider {name}")
            rider.attach_to_component(body, "saddle", unreal.AttachmentRule.SNAP_TO_TARGET, unreal.AttachmentRule.SNAP_TO_TARGET, unreal.AttachmentRule.KEEP_WORLD, False)
            rider.skeletal_mesh_component.set_update_animation_in_editor(True)
            rider.skeletal_mesh_component.override_animation_data(seats["RideCalm" if name == "Idle" else "RideFast"], True, False, second, 1.0)
    levels.save_current_level()
    return dict(assets=[a.split("/")[-1].split(".")[0] for a in store.list_assets(FOLDER)], size=str(mesh.get_bounds().box_extent), lengths={n: round(a.get_play_length(), 2) for n, a in (made | seats).items()})


main()
