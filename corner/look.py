"""The test spot, step 8, run inside the Unreal editor: sun from the side of the river, and clear green river water instead of turquoise."""
import unreal

actors, assets, edit = unreal.get_editor_subsystem(unreal.EditorActorSubsystem), unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
if not unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_path_name().startswith("/Game/Maps/Corner"):
    raise RuntimeError("wrong level")
SUN = (-27, 38)                                      # pitch and yaw: the whole spot lies in the sun (measured), light falls across the river
path = "/Game/Corner/River"
m = unreal.load_asset(path) if assets.does_asset_exist(path) else assets.duplicate_asset("/Game/Water/River", path)
for k, v in {"Absorption": (40, 56, 37, 3.4), "Scattering": (1, 1, 1, 0.02), "Water Albedo": (0.26, 0.34, 0.22, 0.12)}.items():
    edit.set_material_instance_vector_parameter_value(m, k, unreal.LinearColor(*v))
edit.update_material_instance(m)
assets.save_loaded_asset(m)
for a in actors.get_all_level_actors():
    n = a.get_actor_label()
    if n == "Sun":
        a.set_actor_rotation(unreal.Rotator(roll=0, pitch=SUN[0], yaw=SUN[1]), False)
    elif n == "River":
        a.get_component_by_class(unreal.WaterBodyComponent).set_water_material(m)
    elif n == "Look":
        a.set_actor_location(unreal.Vector(0, 0, -30000), False, False)      # works everywhere; its orange frame is out of sight
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
str(edit.get_vector_parameter_names(m) if hasattr(edit, "get_vector_parameter_names") else "ok")
