"""Brings the elf with her skeleton into Unreal, on her own stage (run inside the Unreal editor).

    python unreal/call.py figure/bridge.py     first: opens the stage /Game/Tripo/Stage
    python unreal/call.py figure/elf.py        again after every change of the file: it replaces her

Reads ../sources/elf/elf_bones.glb (not in git, made by figure/elf/). Writes /Game/Elf: mesh, skeleton,
physics shapes, material, pictures. Her bones have the names and the axes of Unreal's plain figure, so her
skeleton is only told that it may use that figure's movements; the plain figure itself is not changed.
No level of the game and no blueprint is touched."""
import os

import unreal

STAGE, FOLDER = "/Game/Tripo/Stage", "/Game/Elf"
MOVES = "/Game/Characters/Mannequins/Anims/Unarmed/"
SHOWN = [("Stands", "MM_Idle", 0.0), ("Walks", "Walk/MF_Unarmed_Walk_Fwd", 0.35), ("Runs", "Jog/MF_Unarmed_Jog_Fwd", 0.25)]     # name, movement, second

store = unreal.EditorAssetLibrary
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)


def bring():
    assets = unreal.InterchangeGenericAssetsPipeline()
    assets.mesh_pipeline.set_editor_properties(dict(import_static_meshes=False, import_skeletal_meshes=True, create_physics_asset=True))
    assets.common_meshes_properties.set_editor_properties(dict(recompute_normals=False, recompute_tangents=True))
    stack = unreal.InterchangePipelineStackOverride()
    stack.add_pipeline(assets)
    stack.add_pipeline(unreal.load_asset("/Interchange/Pipelines/DefaultGLTFPipeline"))
    task = unreal.AssetImportTask()
    task.filename = os.path.abspath(os.path.join(unreal.Paths.project_dir(), "../sources/elf/elf_bones.glb"))
    task.destination_path = FOLDER
    task.options = stack
    task.automated = task.replace_existing = True
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])


def find(kind):
    return next((a for a in map(store.load_asset, store.list_assets(FOLDER)) if isinstance(a, kind)), None)


def show(mesh):
    for i, (name, move, second) in enumerate(SHOWN):
        elf = actors.spawn_actor_from_object(mesh, unreal.Vector(-220 * i, 0, 0))
        elf.set_actor_label(name)
        body = elf.skeletal_mesh_component
        body.set_update_animation_in_editor(True)
        body.override_animation_data(unreal.load_asset(MOVES + move), True, False, second, 1.0)


def main():
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if levels.is_in_play_in_editor() or not world or not world.get_path_name().startswith(STAGE):
        return "nothing was changed: open the stage first (figure/bridge.py)"
    for actor in actors.get_all_level_actors():
        if isinstance(actor, unreal.SkeletalMeshActor):         # gone before the new mesh comes: saves memory
            actors.destroy_actor(actor)
    bring()
    mesh, bones = find(unreal.SkeletalMesh), find(unreal.Skeleton)
    plain = unreal.load_asset("/Game/Characters/Mannequins/Meshes/SK_Mannequin")
    bones.set_editor_property("compatible_skeletons", [plain])
    bones.set_editor_property("use_retarget_modes_from_compatible_skeleton", True)
    nanite = mesh.get_editor_property("nanite_settings")
    nanite.enabled = True                                        # draws only the detail that can be seen
    mesh.set_editor_property("nanite_settings", nanite)
    store.save_directory(FOLDER, only_if_is_dirty=False, recursive=True)
    show(mesh)
    levels.save_current_level()
    box = mesh.get_bounds()
    return dict(assets=[str(a) for a in store.list_assets(FOLDER)], middle=str(box.origin), half=str(box.box_extent))


main()
