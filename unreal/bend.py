"""Run inside the Unreal editor after grass.py and trees.py: the small plants, flowers and grasses of the valley and its mouth bend away from the figure, as in the test spot.
Only their materials change, with the copies made by corner/bend.py: no plant moves, and the land stays as it is. Snowy plants on the heights, trees, bracken ferns and bulrushes keep standing.
Where the figure is, writes the actor /Game/Corner/Bend/Wake; the game mode puts it into every level (sky/actor.py)."""
import os

import unreal

root = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
    raise RuntimeError("the game is running: nothing was changed")
if not unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_path_name().startswith("/Game/Maps/Valley"):
    raise RuntimeError("wrong level")
code = open(os.path.join(root, "corner", "bend.py"), encoding="utf8").read()
for old, new in (('startswith("/Game/Maps/Corner")', 'startswith("/Game/Maps/Valley")'), ('"/Game/Corner/Grass/" + name', '"/Game/Plants/" + name'),
                 ('("Meadow", "Woodland", "Flowers", "Rough", "Beach")', '("Meadow", "Woodland", "Castor", "Senna", "Taro", "Shrubs", "Ferns", "Shade", "Rosettes", "Nettles", "Flowers", "Rough", "Beach")'),
                 ('startswith("Plants ")', 'startswith(("Plants ", "Mouth plants "))'),
                 ("if not still.search(mesh.get_name()):\n                for i, s", 'if not still.search(mesh.get_name()) and not any(c.get_material(i).get_path_name().startswith("/Game/Snow") for i in range(c.get_num_materials())):\n                for i, s'),
                 ("unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()", "unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)")):
    if old not in code:
        raise RuntimeError("corner/bend.py has changed: " + old)
    code = code.replace(old, new)
space = dict(__name__="bend")
exec(compile(code.rsplit('\nf"{grass}', 1)[0], "bend.py", "exec"), space)
f"{space['grass']} grasses, {space['plants']} groups of plants, {len(space['made'])} materials: " + ", ".join(sorted(x.get_name() for x in space["made"].values()))
