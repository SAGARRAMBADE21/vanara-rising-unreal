"""The test spot, run once inside the Unreal editor after level.py: takes the two even carpets of tall plants (castor, cassia, taro) out of this land's own material.
They stand in clumps now, set by corner/plants.py. The valley keeps its own material and plants."""
import unreal

assets, edit = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
m = unreal.load_asset("/Game/Corner/Land")
path = "/Game/Corner/NoCarpet"
empty = unreal.load_asset(path) if assets.does_asset_exist(path) else unreal.AssetToolsHelpers.get_asset_tools().create_asset("NoCarpet", "/Game/Corner", unreal.LandscapeGrassType, unreal.LandscapeGrassTypeFactory())
assets.save_loaded_asset(empty)
done = []
OWN = ("Meadow", "Woodland", "Flowers", "Rough", "Beach")             # from corner/grass.py; everything else stands in the clumps of corner/plants.py
for n in unreal.ObjectIterator(unreal.MaterialExpressionLandscapeGrassOutput):
    if n.get_outermost() == m.get_outermost():
        rows = []
        for g in n.get_editor_property("grass_types"):                   # Unreal hands out copies
            name = str(g.get_editor_property("name"))
            g.set_editor_property("grass_type", empty if name not in OWN else unreal.load_asset("/Game/Corner/Grass/" + name))      # from corner/grass.py
            rows.append(g)
        n.set_editor_property("grass_types", rows)
        done.append([[str(g.get_editor_property("name")), g.get_editor_property("grass_type").get_path_name()] for g in n.get_editor_property("grass_types")])
if len(done) != 1:
    raise RuntimeError("not one grass output: " + str(done))
if {g[1] for g in done[0] if g[0] not in OWN} != {empty.get_path_name()}:
    raise RuntimeError("not changed: " + str(done))
edit.recompile_material(m)
assets.save_loaded_asset(m)
str(done)
