"""Brings the elf with her skeleton into Unreal, on her own stage (run inside the Unreal editor).

    python unreal/call.py figure/bridge.py     first: opens the stage /Game/Tripo/Stage
    python unreal/call.py figure/elf.py        again after every change of the file: it replaces her

Reads ../sources/elf/elf_bones.glb (not in git, made by figure/elf_bones.py) and the pictures of her face beside it. Writes /Game/Elf: mesh, skeleton,
physics shapes, material, pictures. Her bones have the names and the axes of Unreal's plain figure, so her
skeleton is only told that it may use that figure's movements; the plain figure itself is not changed.
Her face and neck get materials that let light into the skin; everything else keeps the imported one.
No level of the game and no blueprint is touched. The game uses the same mesh, see figure/elf_play.py."""
import os

import unreal

STAGE, FOLDER = "/Game/Tripo/Stage", "/Game/Elf"
MOVES = "/Game/Characters/Mannequins/Anims/Unarmed/"
SHOWN = [("Stands", "MM_Idle", 0.0), ("Walks", "Walk/MF_Unarmed_Walk_Fwd", 0.35), ("Runs", "Jog/MF_Unarmed_Jog_Fwd", 0.25),
         ("Jumps", "Jump/MM_Jump", 0.3), ("Falls", "Jump/MM_Fall_Loop", 0.2), ("Swims", "/Game/Swim/Crawl", 0.4), ("Treads water", "/Game/Swim/Tread", 0.5)]     # name, movement, second

PICTURES = {"ElfFaceColor": "face_color.jpg", "ElfFaceRough": "face_rough.jpg", "ElfFaceNormal": "face_normal.png", "ElfSkinColor": "skin_color.png"}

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


def bring_pictures():
    """The pictures of the face come as files: a second import of the same model only refreshes what Unreal already knows."""
    kinds, tasks = unreal.TextureCompressionSettings, []
    for name, file in PICTURES.items():
        task = unreal.AssetImportTask()
        task.filename = os.path.abspath(os.path.join(unreal.Paths.project_dir(), "../sources/elf", file))
        task.destination_path, task.destination_name = FOLDER, name
        task.automated = task.replace_existing = True
        tasks.append(task)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
    relief = store.load_asset(f"{FOLDER}/ElfNormal").get_editor_property("flip_green_channel")
    store.load_asset(f"{FOLDER}/ElfFaceRough").set_editor_properties(dict(compression_settings=kinds.TC_MASKS, srgb=False))
    store.load_asset(f"{FOLDER}/ElfFaceNormal").set_editor_properties(dict(compression_settings=kinds.TC_NORMALMAP, srgb=False, flip_green_channel=relief))
    return relief


def skin(name, color, rough, relief):
    """A material for skin. Light goes a little way into it, so shadows on the face are soft and warm."""
    edit, path = unreal.MaterialEditingLibrary, f"{FOLDER}/{name}"
    material = store.load_asset(path) if store.does_asset_exist(path) else unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, FOLDER, unreal.Material, unreal.MaterialFactoryNew())
    edit.delete_all_material_expressions(material)
    material.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_SUBSURFACE_PROFILE)
    edit.set_base_material_usage(material, unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH)
    edit.set_base_material_usage(material, unreal.MaterialUsage.MATUSAGE_NANITE)
    kinds, to = unreal.MaterialSamplerType, unreal.MaterialProperty
    for i, (picture, kind, goal, channel) in enumerate(((color, kinds.SAMPLERTYPE_COLOR, to.MP_BASE_COLOR, "RGB"), (rough, None, to.MP_ROUGHNESS, "G"), (relief, kinds.SAMPLERTYPE_NORMAL, to.MP_NORMAL, "RGB"))):
        texture = picture and store.load_asset(f"{FOLDER}/{picture}")
        if texture:
            node = edit.create_material_expression(material, unreal.MaterialExpressionTextureSample, -400, 260 * i)
            node.set_editor_property("texture", texture)
            if kind is None:
                kind = kinds.SAMPLERTYPE_MASKS if texture.get_editor_property("compression_settings") == unreal.TextureCompressionSettings.TC_MASKS else kinds.SAMPLERTYPE_LINEAR_COLOR
            node.set_editor_property("sampler_type", kind)
            edit.connect_material_property(node, channel, goal)
        elif goal == to.MP_ROUGHNESS:
            node = edit.create_material_expression(material, unreal.MaterialExpressionConstant, -400, 260 * i)
            node.set_editor_property("r", 0.62)
            edit.connect_material_property(node, "", goal)
    for value, goal, y in ((0.35, to.MP_SPECULAR, 800), (0.5, to.MP_OPACITY, 900)):         # opacity: how much light goes in
        node = edit.create_material_expression(material, unreal.MaterialExpressionConstant, -400, y)
        node.set_editor_property("r", value)
        edit.connect_material_property(node, "", goal)
    edit.recompile_material(material)
    return material


def dress(mesh):
    looks = {"ElfFace": skin("FaceSkin", "ElfFaceColor", "ElfFaceRough", "ElfFaceNormal"), "ElfSkin": skin("NeckSkin", "ElfSkinColor", None, None)}
    slots = list(mesh.get_editor_property("materials"))
    for slot in slots:
        name = str(slot.get_editor_property("material_slot_name"))
        if name in looks:
            slot.set_editor_property("material_interface", looks[name])
    mesh.set_editor_property("materials", slots)
    return [(str(s.get_editor_property("material_slot_name")), s.get_editor_property("material_interface").get_name()) for s in slots]


def show(mesh):
    for i, (name, move, second) in enumerate(SHOWN):
        elf = actors.spawn_actor_from_object(mesh, unreal.Vector(-220 * i, 0, 0))
        elf.set_actor_label(name)
        body = elf.skeletal_mesh_component
        body.set_update_animation_in_editor(True)
        body.override_animation_data(unreal.load_asset(move if move.startswith("/") else MOVES + move), True, False, second, 1.0)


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
    bring_pictures()
    worn = dress(mesh)
    store.save_directory(FOLDER, only_if_is_dirty=False, recursive=True)
    show(mesh)
    levels.save_current_level()
    box = mesh.get_bounds()
    return dict(materials=str(worn), assets=[str(a) for a in store.list_assets(FOLDER)], middle=str(box.origin), half=str(box.box_extent))


main()
