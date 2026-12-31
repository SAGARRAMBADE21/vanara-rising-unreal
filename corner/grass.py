"""The test spot, run inside the Unreal editor before mix.py: its own short lists of grass. Unreal makes one patch of grass per frame, and every model needs patches of its own:
with the valley's lists (100 models) the lawn stayed bare for 12 seconds. The variety comes from the clumps of corner/plants.py. The valley's lists are not touched."""
import os
import re

import unreal

root = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
code = open(os.path.join(root, "unreal", "grass.py"), encoding="utf8").read()
LISTS = '''KINDS = {
    "Meadow": [("lowGrass_0[346]_01_", 40, 65, 0.6, 1.15), ("grass_0(2_02|3_03)_", 3.5, 55, 0.7, 1.2), ("grass_09_02_", 0.8, 55, 0.8, 1.2), ("ground_(05_02|12_01)", 6, 40, 0.9, 1.6)],
    "Woodland": [("lowGrass_0[125]_01_", 28, 50, 0.7, 1.4), ("ground_(05_01|06_03|10_01)", 30, 40, 1.1, 2.2), ("dry_branches_medium_01_a", 0.7, 45, 0.9, 1.8), ("rottenLeaves_01", 0.25, 40, 0.7, 1.1)],
    "Flowers": [("periwinkle_plant_0[13]_", 30, 55, 1.3, 2.4), ("lowGrass_02_01_", 25, 50, 0.6, 1.1)],
    "Rough": [("grass_0(1_02|4_03)_", 16, 55, 0.7, 1.3), ("lowGrass_06_01_", 14, 50, 0.5, 1.0), ("shrub_03_b$", 7, 45, 1.4, 2.8)],
    "Beach": [("rock_moss_set_02_rock(08|10)", 2.2, 60, 0.08, 0.36), ("dry_branches_medium_01_b", 0.5, 45, 0.8, 1.7), ("grass_05_03_", 3.0, 55, 0.5, 1.0), ("ground_10_02", 2.5, 40, 1.0, 1.9)],
}
'''
a, b = code.index("KINDS = {"), code.index("MOST = 5")
code = (code[:a] + LISTS + code[b:]).replace('HOME = "/Game/Plants"', 'HOME = "/Game/Corner/Grass"')
space = dict(__name__="grass")
exec(compile(code, "grass.py", "exec"), space)
if any(": 0 models" in r for r in space["report"]):
    raise RuntimeError("model not found: " + "; ".join(space["report"]))
"; ".join(space["report"])
