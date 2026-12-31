"""The valley mouth, step 10, run inside the Unreal editor with the valley open: the plants of mouth/places.json, by the scripts of the spot (corner/trees.py) and of the valley (unreal/trees.py, unreal/walk.py).
Trunks near the ways are solid. Afterwards unreal/bend.py lets the small plants bend here too."""
import json
import os

import unreal

root = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
    raise RuntimeError("the game is running: nothing was changed")
read = lambda *p: open(os.path.join(root, *p), encoding="utf8").read()


def changed(code, name, *pairs):
    for was, now in pairs:
        if was not in code:
            raise RuntimeError(name + " has changed: " + was)
        code = code.replace(was, now)
    return code


code = changed(read("corner", "trees.py"), "corner/trees.py", ('startswith("/Game/Maps/Corner")', 'startswith("/Game/Maps/Valley")'), ('"corner", "places.json"', '"mouth", "places.json"'),
               (', ("(x - 2032) * 100, (y - 2032) * 100", "x * 100, y * 100")', ''', ('startswith("Plants ")', 'startswith("Mouth plants ")'), ('f"Plants {row} {column}"', 'f"Mouth plants {row} {column}"')'''),
               ('startswith("Show ")', 'startswith("Mouth show ")'), ('if a.get_actor_label().startswith("Plants ")', 'if a.get_actor_label().startswith("Mouth plants ")'))
space = dict(__name__="trees")
exec(compile(code, "trees.py", "exec"), space)

actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
for a in actors.get_all_level_actors():
    if a.get_actor_label().startswith("Mouth trunks "):
        actors.destroy_actor(a)
g = json.loads(read("mouth", "ground.json"))
walk = changed(read("unreal", "walk.py"), "unreal/walk.py", ('"plants", "places.json"', '"mouth", "places.json"'), ('f"Trunks {row} {column}"', 'f"Mouth trunks {row} {column}"'),
               ("in rows if kind in stems else ():", f"in [r for r in rows if r[0] < {g['x0'] + 2032 + 205} and abs(r[1] - {g['y0'] + 2032}) < 205] if kind in stems else ():"))
a, b, c = (walk.index(t) for t in ("CELL = 256", "unreal.AssetRegistryHelpers", "far = 2020"))
place = dict(__name__="walk", json=json, math=__import__("math"), os=os, unreal=unreal, ROOT=root, actors=actors, parts=unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem), names=unreal.SubobjectDataBlueprintFunctionLibrary)
exec(compile(walk[a:b] + walk[walk.index("def solid("):c], "walk.py", "exec"), place)
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
str([space["space"]["count"], "solid trunks", sum(map(len, place["cells"].values())), sorted(place["cells"])])
