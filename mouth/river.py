"""The valley mouth, step 7, run inside the Unreal editor with the valley open: the river of mouth/river.json, which takes over from the valley's at its last point."""
import json
import os

import unreal

ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
    raise RuntimeError("the game is running: nothing was changed")
if not unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_path_name().startswith("/Game/Maps/Valley"):
    raise RuntimeError("wrong level")
read = lambda *p: open(os.path.join(ROOT, *p), encoding="utf8").read()
g = json.loads(read("mouth", "ground.json"))
W, N = g["left"], g["top"]
wide, deep = g["points"]
# a water zone of its own, because the valley's ends at the valley's edge
for a in actors.get_all_level_actors():
    if a.get_actor_label() in ("Mouth river", "Mouth water zone"):
        actors.destroy_actor(a)
code = read("corner", "level.py")
code = code[code.index("zone = actors.spawn"):code.index("for x in actors.get_all_level_actors():\n    if \"WaterBrushManager\"")]
for was, now in (("unreal.WaterZone, unreal.Vector(0, 0, 0)", f"unreal.WaterZone, unreal.Vector({(W + (wide - 1) / 2) * 100}, {(N + (deep - 1) / 2) * 100}, 0)"), ('"Water zone"', '"Mouth water zone"'), ('"River"', '"Mouth river"'),
                 ('read("corner", "river.json")', 'read("mouth", "river.json")'), ("unreal.WaterBodyRiver, unreal.Vector(0, 0, 0)", "unreal.WaterBodyRiver, unreal.Vector(line[0]['x'] * 100, line[0]['y'] * 100, line[0]['z'] * 100)"), ('"/Game/Water/River"', '"/Game/Corner/River"')):
    if was not in code:
        raise RuntimeError("corner/level.py has changed: " + was)
    code = code.replace(was, now)
exec(compile(code, "river", "exec"))
for x in (zone, r):
    x.set_editor_property("is_spatially_loaded", False)
for x in actors.get_all_level_actors():
    if "WaterBrushManager" in x.get_actor_label():
        actors.destroy_actor(x)
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
str([len(line), line[:3]])
