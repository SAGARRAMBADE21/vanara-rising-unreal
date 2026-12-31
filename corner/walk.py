"""The test spot, step 9, run inside the Unreal editor: a place to walk in, with the valley's own script (unreal/walk.py): solid trunks, a start on the river bank,
and walls nobody sees 200 m from the middle, so that the end of this small land is never reached."""
import os

import unreal

root = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
if not unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_path_name().startswith("/Game/Maps/Corner"):
    raise RuntimeError("wrong level")
code = open(os.path.join(root, "unreal", "walk.py"), encoding="utf8").read()
for old, new in (("START, LOOK_AT = (2769.8, 2619.3), (2330, 900)", "START, LOOK_AT = (2032 - 41, 2032 + 5.5), (2032 + 10, 2032 + 9)"),
                 ("open(os.path.join(ROOT, \"plants\", \"places.json\"))).items():\n", "open(os.path.join(ROOT, \"corner\", \"places.json\"))).items():\n    rows = [[r[0] + 2032, r[1] + 2032, *r[2:]] for r in rows if max(abs(r[0]), abs(r[1])) < 204]\n"),
                 ("far = 2020 * 100", "far = 200 * 100"), ("4064", "404"), ('land = json.load(open(os.path.join(ROOT, "land", "ground.json")))\n', "")):
    if old not in code:
        raise RuntimeError("unreal/walk.py has changed: " + old)
    code = code.replace(old, new)
space = dict(__name__="walk")
exec(compile(code.rsplit("\n[f\"always", 1)[0], "walk.py", "exec"), space)
f"solid trunks {sum(map(len, space['cells'].values()))}, ground at the start {space['ground']}, {space['mode']}"
