"""The valley mouth, step 9, run inside the Unreal editor with the valley open: the boulders of the spot, those of the way in, and the rock tower.
One group per model, turned half round with the land (mouth/land.py)."""
import json
import math
import os

import unreal

ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
    raise RuntimeError("the game is running: nothing was changed")
if not unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_path_name().startswith("/Game/Maps/Valley"):
    raise RuntimeError("wrong level")
read = lambda *p: json.load(open(os.path.join(ROOT, *p)))
g = read("mouth", "ground.json")
paths = {k: v["path"] for k, v in read("Saved", "corner", "rocks_mesh.json").items()}
rows = [r for f in ("rocks", "rocks_north", "rocks_south", "rocks_tower") for r in read("corner", f + ".json")] + read("mouth", "rocks.json")
tower = read("corner", "tower.json")
u, v, z, turn, size = tower["at"]
rows.append([tower["kind"], u, v, z, 0, 0, math.sin(math.radians(turn / 2)), math.cos(math.radians(turn / 2)), size])
groups = {}
for kind, u, v, z, qx, qy, qz, qw, s in rows:                                  # half a turn about the upright axis: (0, 0, 1, 0) times the rock's own turn
    groups.setdefault(kind, []).append(unreal.Transform(unreal.Vector((g["x0"] - u) * 100, (g["y0"] - v) * 100, (z + g["z0"]) * 100), unreal.Quat(-qy, qx, qw, -qz).rotator(), unreal.Vector(s, s, s)))
for a in actors.get_all_level_actors():
    if a.get_actor_label() == "Mouth rocks":
        actors.destroy_actor(a)
parts, names = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem), unreal.SubobjectDataBlueprintFunctionLibrary
home = actors.spawn_actor_from_class(unreal.Actor, unreal.Vector(0, 0, 0))
home.set_actor_label("Mouth rocks")
home.set_editor_property("is_spatially_loaded", False)
root = parts.k2_gather_subobject_data_for_instance(home)[0]
for kind, places in groups.items():
    handle, why = parts.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=root, new_class=unreal.HierarchicalInstancedStaticMeshComponent))
    c = names.get_object(names.get_data(handle))
    c.set_mobility(unreal.ComponentMobility.STATIC)
    c.set_static_mesh(unreal.load_asset(paths[kind]))
    c.set_collision_profile_name("BlockAll")
    if kind.startswith("rock_moss"):
        c.set_cull_distances(33000, 45000)
    c.add_instances(places, False, True)
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
str({k: len(v) for k, v in groups.items()})
