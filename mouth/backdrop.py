"""The valley mouth, step 8, run inside the Unreal editor with the valley open: the two backdrop pieces with a hole for the new land (mouth/far.py) take the place of the first ones.
The first ones stay in /Game/Far."""
import os

import unreal

ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
HOME = "/Game/Mouth"
assets = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
builder = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
    raise RuntimeError("the game is running: nothing was changed")
if not unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_path_name().startswith("/Game/Maps/Valley"):
    raise RuntimeError("wrong level")
by_label = {a.get_actor_label(): a for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()}


def bring(files, folder):
    tasks = []
    for f in files:
        t = unreal.AssetImportTask()
        for k, v in dict(filename=os.path.join(ROOT, "Saved", "mouth", f), destination_path=folder, automated=True, replace_existing=True, save=False).items():
            t.set_editor_property(k, v)
        tasks.append(t)
    tools.import_asset_tasks(tasks)
    return [p for t in tasks for p in t.get_editor_property("imported_object_paths")]


bring(["far_2_3.glb", "far_3_3.glb"], HOME + "/Far")
swapped = []
for p in assets.list_assets(HOME + "/Far", True):
    mesh = unreal.load_asset(p)
    if isinstance(mesh, unreal.StaticMesh):
        s = mesh.get_editor_property("nanite_settings")
        s.set_editor_property("enabled", True)
        mesh.set_editor_property("nanite_settings", s)
        b = builder.get_lod_build_settings(mesh, 0)
        b.set_editor_property("distance_field_resolution_scale", 0.0)
        builder.set_lod_build_settings(mesh, 0, b)
        mesh.set_material(0, unreal.load_asset("/Game/Far/Mountains"))
        builder.remove_collisions(mesh)                                        # else an unseen hull 500 m up, on which the figure stood
        assets.save_loaded_asset(mesh)
        a = by_label["Far tile" + mesh.get_name()[3:]]
        a.modify()
        a.static_mesh_component.set_static_mesh(mesh)
        a.static_mesh_component.set_collision_profile_name("NoCollision")
        swapped.append(a.get_actor_label())
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
str([swapped, [builder.get_simple_collision_count(by_label[n].static_mesh_component.static_mesh) for n in swapped]])
