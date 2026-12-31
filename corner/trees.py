"""The test spot, step 7, run inside the Unreal editor: sets the plants of corner/places.json with the valley's own script (unreal/trees.py)."""
import os

import unreal

root = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
if not unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_path_name().startswith("/Game/Maps/Corner"):
    raise RuntimeError("wrong level")
code = open(os.path.join(root, "unreal", "trees.py"), encoding="utf8").read()
for old, new in (('"plants", "places.json"', '"corner", "places.json"'), ("(int(y // 1016), int(x // 1016))", "(int(y // 505), int(x // 505))"), ("(x - 2032) * 100, (y - 2032) * 100", "x * 100, y * 100")):
    if old not in code:
        raise RuntimeError("unreal/trees.py has changed: " + old)
    code = code.replace(old, new)
MORE = {"castor": [f"tropicalPlant_01_0{i}" for i in (1, 2, 3, 4)], "cassia": [f"tropicalPlant_02_0{i}" for i in (1, 2, 3, 4)], "taro": [f"tropicalPlant_03_0{i}" for i in (1, 2, 3, 4)],
        "gold": [f"tropicalPlant_04_0{i}" for i in (1, 2, 3, 4)], "rosette": [f"tropicalPlant_05_0{i}" for i in (1, 2, 3, 4)], "youngbanana": ["banana_01_01", "banana_01_02", "banana_02_01", "banana_02_02"],
        "leafy": [f"shrub_02_{x}" for x in "abcd"], "herb": [f"shrub_03_{x}" for x in "abcd"], "anthurium": ["anthurium_botany_01_a", "anthurium_botany_01_b", "anthurium_botany_01_c", "anthurium_botany_04_d"],
        "calathea": [f"calathea_orbifolia_01_{x}" for x in "abcd"], "nettle": ["nettle_plant_tall_a_LOD0", "nettle_plant_tall_b_LOD0", "nettle_plant_medium_a_LOD0"], "blossom": [f"periwinkle_plant_0{i}_LOD0" for i in (1, 2, 3, 4)],
        "smallfern": [f"fern_02_{x}" for x in "abcd"], "daisy": ["didelta_spinosa_large_LOD0", "didelta_spinosa_medium_LOD0", "didelta_spinosa_small_LOD0"]}      # the low plants that grow in clumps
FAR = dict(castor=130, cassia=130, youngbanana=140, leafy=130, daisy=130, taro=110, gold=90, rosette=80, herb=80)                                               # metres; all others 60
for old, new in (("SOLID = (", "STILL.update(MORE)\nSOLID = ("), ("COLD = 470", "SEEN.update({k: FAR.get(k, 60) for k in MORE})\nCOLD = 470")):
    if code.count(old) != 1:
        raise RuntimeError("unreal/trees.py has changed: " + old)
    code = code.replace(old, new)
space = dict(__name__="trees", MORE=MORE, FAR=FAR)
exec(compile(code, "trees.py", "exec"), space)
nanite = {}
for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
    if a.get_actor_label().startswith("Show "):
        a.destroy_actor()
    for c in a.get_components_by_class(unreal.HierarchicalInstancedStaticMeshComponent) if a.get_actor_label().startswith("Plants ") else ():
        kind = next((k for k, v in MORE.items() if c.get_editor_property("static_mesh").get_name() in v), None)
        if kind:                                                                      # wind moves only the plants close by, and only the tall ones throw a shadow: else the game runs at half speed
            c.set_editor_properties(dict(world_position_offset_disable_distance=1500, shadow_cache_invalidation_behavior=unreal.ShadowCacheInvalidationBehavior.STATIC))
            c.set_cast_shadow(kind in ("castor", "cassia", "taro", "gold", "youngbanana", "leafy", "daisy"))
            nanite.setdefault(kind, c.get_editor_property("static_mesh").get_editor_property("nanite_settings").get_editor_property("enabled"))
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
str(space["count"]) + " plants, Nanite: " + str(nanite)
