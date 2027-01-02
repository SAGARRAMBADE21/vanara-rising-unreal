"""Brings the two monsters with skeletons and movements into Unreal, on the figures' stage (run inside the Unreal editor).

    python unreal/call.py figure/bridge.py      first, to see them: opens the stage /Game/Tripo/Stage
    python unreal/call.py figure/monster.py     again after every change; a model is only read again when its file has changed

Reads ../sources/monsters/<name>_bones.glb (figure/monster_bones.py) and Saved/monsters/<name>.json (figure/monster_moves.py).
Writes /Game/Monsters/<Name>: mesh, skeleton, material, movements. The undead has no pictures: its
colours are stored in the model itself, and its material reads them there. No level of the game and no blueprint is touched."""
import json
import os

import unreal

STAGE, HOME = "/Game/Tripo/Stage", "/Game/Monsters"
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
store = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
SHOWN = {"Ghoul": [("Idle", 0), ("Creep", .25), ("Run", .1), ("Claw", .30), ("Scream", 1.3)], "Undead": [("Idle", 0), ("Trudge", .35), ("Charge", .2), ("Smash", 1.05), ("Roar", 1.6)]}


def bring(name, folder):
    """The model of a monster; the time of the file it came from is written on it, so only a changed file is read again."""
    source = os.path.abspath(os.path.join(ROOT, f"../sources/monsters/{name.lower()}_bones.glb"))
    stamp, find = str(os.path.getmtime(source)), lambda: next((a for a in map(store.load_asset, store.list_assets(folder)) if isinstance(a, unreal.SkeletalMesh)), None)
    if find() and store.get_metadata_tag(find(), "source") == stamp:
        return find()
    assets = unreal.InterchangeGenericAssetsPipeline()
    assets.mesh_pipeline.set_editor_properties(dict(import_static_meshes=False, import_skeletal_meshes=True, create_physics_asset=True))
    assets.common_meshes_properties.set_editor_properties(dict(recompute_normals=False, recompute_tangents=True))
    stack = unreal.InterchangePipelineStackOverride()
    stack.add_pipeline(assets)
    stack.add_pipeline(unreal.load_asset("/Interchange/Pipelines/DefaultGLTFPipeline"))
    task = unreal.AssetImportTask()
    task.filename, task.destination_path, task.options = source, folder, stack
    task.automated = task.replace_existing = True
    tools.import_asset_tasks([task])
    store.set_metadata_tag(find(), "source", stamp)
    return find()


def painted(folder):
    """A material for a model without pictures: colour and roughness are in its two sets of picture places (figure/monster_bones.py)."""
    edit, path = unreal.MaterialEditingLibrary, folder + "/Painted"
    material = store.load_asset(path) if store.does_asset_exist(path) else tools.create_asset("Painted", folder, unreal.Material, unreal.MaterialFactoryNew())
    edit.delete_all_material_expressions(material)
    edit.set_base_material_usage(material, unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH)
    edit.set_base_material_usage(material, unreal.MaterialUsage.MATUSAGE_NANITE)
    sets = [edit.create_material_expression(material, unreal.MaterialExpressionTextureCoordinate, -1000, 300 * k) for k in range(2)]
    parts = []
    for k, places in enumerate(sets):                                                                  # first set: red, green; second: blue, roughness
        places.set_editor_property("coordinate_index", k)
        for c in "rg":
            mask = edit.create_material_expression(material, unreal.MaterialExpressionComponentMask, -800, 150 * len(parts))
            mask.set_editor_properties({x: x == c for x in "rgba"})
            edit.connect_material_expressions(places, "", mask, "")
            parts.append(mask)
    pair, colour = (edit.create_material_expression(material, unreal.MaterialExpressionAppendVector, -600 + 150 * k, 0) for k in range(2))
    edit.connect_material_expressions(parts[0], "", pair, "A")
    edit.connect_material_expressions(parts[1], "", pair, "B")
    edit.connect_material_expressions(pair, "", colour, "A")
    edit.connect_material_expressions(parts[2], "", colour, "B")
    light = edit.create_material_expression(material, unreal.MaterialExpressionPower, -250, 0)          # the colours are coded as in a picture
    light.set_editor_property("const_exponent", 2.2)
    edit.connect_material_expressions(colour, "", light, "Base")
    edit.connect_material_property(light, "", unreal.MaterialProperty.MP_BASE_COLOR)
    edit.connect_material_property(parts[3], "", unreal.MaterialProperty.MP_ROUGHNESS)
    edit.recompile_material(material)
    return material


def movement(folder, name, mesh, data, rows):
    path = f"{folder}/{name}"
    if store.does_asset_exist(path):
        anim = unreal.load_asset(path)
    else:
        maker = unreal.AnimSequenceFactory()
        maker.set_editor_property("target_skeleton", mesh.get_editor_property("skeleton"))
        maker.set_editor_property("preview_skeletal_mesh", mesh)
        anim = tools.create_asset(name, folder, unreal.AnimSequence, maker)
    c = anim.get_editor_property("controller")
    c.open_bracket("monster")
    c.set_frame_rate(unreal.FrameRate(data["fps"], 1))
    c.set_number_of_frames(unreal.FrameNumber(len(rows) - 1))
    for i, bone in enumerate(data["bones"]):
        c.add_bone_curve(bone)
        c.set_bone_track_keys(bone, [unreal.Vector(*r[i][:3]) for r in rows], [unreal.Quat(*r[i][3:]) for r in rows], [unreal.Vector(1, 1, 1)] * len(rows))
    c.close_bracket()
    store.save_loaded_asset(anim, only_if_is_dirty=False)
    return anim


def main():
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if levels.is_in_play_in_editor() or not world:
        return "nothing was changed: the game is running"
    on_stage = world.get_path_name().startswith(STAGE)                                     # in another level only the models and movements are renewed
    for actor in actors.get_all_level_actors() if on_stage else []:
        if actor.get_actor_label().startswith("Monster"):
            actors.destroy_actor(actor)
    told = {}
    for row, (name, shown) in enumerate(SHOWN.items()):
        folder = f"{HOME}/{name}"
        mesh = bring(name, folder)
        nanite = mesh.get_editor_property("nanite_settings")
        nanite.enabled = True
        mesh.set_editor_property("nanite_settings", nanite)
        if name == "Undead":
            slots = list(mesh.get_editor_property("materials"))
            slots[0].set_editor_property("material_interface", painted(folder))
            mesh.set_editor_property("materials", slots)
        data = json.load(open(os.path.join(ROOT, f"Saved/monsters/{name}.json")))
        made = {n: movement(folder, n, mesh, data, rows) for n, rows in data["moves"].items()}
        store.save_directory(folder, only_if_is_dirty=False, recursive=True)
        for i, (move, second) in enumerate(shown if on_stage else []):
            figure = actors.spawn_actor_from_object(mesh, unreal.Vector(-700 + 350 * i, -350 - 400 * row, 0))
            figure.set_actor_label(f"Monster {name} {move}")
            body = figure.skeletal_mesh_component
            body.set_update_animation_in_editor(True)
            body.override_animation_data(made[move], True, False, second, 1.0)
        told[name] = [a.split("/")[-1].split(".")[0] for a in store.list_assets(folder)] + [str(mesh.get_bounds().box_extent).split(")")[-1]]
    if on_stage:
        levels.save_current_level()
    return told


main()
