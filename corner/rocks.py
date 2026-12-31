"""The test spot, step 5, run inside the Unreal editor: sets the rocks where they came to rest (corner/rocks.json)."""
import json
import os

import unreal

ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
if not unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_path_name().startswith("/Game/Maps/Corner"):
    raise RuntimeError("wrong level")
paths = {k: v["path"] for k, v in json.load(open(os.path.join(ROOT, "Saved", "corner", "rocks_mesh.json"))).items()}
for a in actors.get_all_level_actors():
    if a.get_actor_label().startswith("Rock "):
        actors.destroy_actor(a)
rows = [r for f in ("rocks", "rocks_north", "rocks_south", "rocks_tower") for r in json.load(open(os.path.join(ROOT, "corner", f + ".json")))]
for i, (kind, x, y, z, qx, qy, qz, qw, s) in enumerate(rows):
    a = actors.spawn_actor_from_object(unreal.load_asset(paths[kind]), unreal.Vector(x * 100, y * 100, z * 100), unreal.Quat(qx, qy, qz, qw).rotator())
    a.set_actor_scale3d(unreal.Vector(s, s, s))
    a.set_actor_label(f"Rock {i:03d}")
    a.set_folder_path("Rocks")
tower = json.load(open(os.path.join(ROOT, "corner", "tower.json")))              # the big scanned cliff, its foot in the ground
x, y, z, turn, size = tower["at"]
a = actors.spawn_actor_from_object(unreal.load_asset(paths[tower["kind"]]), unreal.Vector(x * 100, y * 100, z * 100), unreal.Rotator(0, 0, turn))
a.set_actor_scale3d(unreal.Vector(size, size, size))
a.set_actor_label("Rock tower")
a.set_folder_path("Rocks")
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
str(len(rows))
