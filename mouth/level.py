"""The valley mouth, step 6, run inside the Unreal editor with the valley open: the new land beyond the river's exit, its surfaces and the unseen walls.
The valley's own land is not touched. Everything new is called "Mouth ..." and can be taken away again."""
import json
import os

import unreal

ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
HOME = "/Game/Mouth"
assets, edit = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
lands = unreal.get_editor_subsystem(unreal.LandscapeEditorSubsystem)
if levels.is_in_play_in_editor():
    raise RuntimeError("the game is running: nothing was changed")
if not unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_path_name().startswith("/Game/Maps/Valley"):
    raise RuntimeError("wrong level")
read = lambda *p: open(os.path.join(ROOT, *p), encoding="utf8").read()
g = json.loads(read("mouth", "ground.json"))
W, N, X0, Y0 = g["left"], g["top"], g["x0"], g["y0"]
wide, deep = g["points"]
by_label = {a.get_actor_label(): a for a in actors.get_all_level_actors()}


def bring(files, folder):
    tasks = []
    for f in files:
        t = unreal.AssetImportTask()
        for k, v in dict(filename=os.path.join(ROOT, "Saved", "mouth", f), destination_path=folder, automated=True, replace_existing=True, save=False).items():
            t.set_editor_property(k, v)
        tasks.append(t)
    tools.import_asset_tasks(tasks)
    return [p for t in tasks for p in t.get_editor_property("imported_object_paths")]


# --- surfaces: the material of the spot with the maps of this land
MAPS = ("cover_a", "cover_b", "cover_c", "trace")
bring([n + ".tga" for n in MAPS], HOME)
for n in MAPS:
    t = unreal.load_asset(f"{HOME}/{n}")
    t.set_editor_properties(dict(srgb=False, never_stream=True, compression_settings=unreal.TextureCompressionSettings.TC_BC7, address_x=unreal.TextureAddress.TA_CLAMP, address_y=unreal.TextureAddress.TA_CLAMP))
    assets.save_loaded_asset(t)
path = HOME + "/Land"
m = unreal.load_asset(path) if assets.does_asset_exist(path) else assets.duplicate_asset("/Game/Corner/Land", path)
places = 0
for n in unreal.ObjectIterator(unreal.MaterialExpression):
    if n.get_outermost() != m.get_outermost():
        continue
    if isinstance(n, unreal.MaterialExpressionCustom):
        c = n.get_editor_property("code")
        places += c.count("(P.xy + 504.5) / 1024") + c.count(f"(P.xy - float2({W}, {N}) + 0.5) / 1024")
        n.set_editor_property("code", c.replace("(P.xy + 504.5) / 1024", f"(P.xy - float2({W}, {N}) + 0.5) / 1024"))
    elif isinstance(n, unreal.MaterialExpressionTextureObject) and n.get_editor_property("texture").get_name() in MAPS:
        n.set_editor_property("texture", unreal.load_asset(f"{HOME}/{n.get_editor_property('texture').get_name()}"))
if not places:
    raise RuntimeError("the material of the spot has changed")
edit.recompile_material(m)
assets.save_loaded_asset(m)

# --- land
valley = by_label["Land"]
for old in lands.get_landscapes():
    if old.get_actor_label() == "Mouth land":
        lands.delete_landscape(old)
land = lands.create_landscape(unreal.Vector((W + (wide - 1) / 2) * 100, (N + (deep - 1) / 2) * 100, 0), unreal.Rotator(0, 0, 0), unreal.Vector(100, 100, g["scale_z"]), unreal.IntPoint((wide - 1) // 126, (deep - 1) // 126), 2, 63, None, 4)
land.set_actor_label("Mouth land")
lands.import_heightmap_from_file(land, "Layer", os.path.join(ROOT, "mouth", "ground.png"))
land.set_editor_property("landscape_material", m)
for a in actors.get_all_level_actors():
    if isinstance(a, unreal.LandscapeProxy) and a.get_editor_property("is_spatially_loaded"):
        a.set_editor_property("is_spatially_loaded", False)                    # else the game shows holes further away

# --- walls nobody sees: open where the river leaves, closed round the new land
parts, names = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem), unreal.SubobjectDataBlueprintFunctionLibrary
code = read("unreal", "walk.py")
exec(compile(code[code.index("def solid("):code.index("cylinder, cube =")], "walls", "exec"))
cube = unreal.load_asset("/Engine/BasicShapes/Cube")
for a in actors.get_all_level_actors():
    if a.get_actor_label() in ("Edge east", "Mouth edge"):
        actors.destroy_actor(a)
top, low, end = Y0 - 200, Y0 + 200, X0 + 200
wall = lambda xa, xb, ya, yb: unreal.Transform(unreal.Vector((xa + xb) * 50, (ya + yb) * 50, 60000), unreal.Rotator(0, 0, 0), unreal.Vector(max(xb - xa, 2), max(yb - ya, 2), 3000))
solid("Edge east", cube, [wall(2020, 2020, -2032, top), wall(2020, 2020, low, 2032)], False)
solid("Mouth edge", cube, [wall(2020, end, top, top), wall(2020, end, low, low), wall(end, end, top, low)], False)
levels.save_current_level()
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
o, e = land.get_actor_bounds(False)
str([str(land.get_actor_location()), str(lands.get_landscape_resolution(land)), [round((o.x - e.x) / 100), round((o.x + e.x) / 100), round((o.y - e.y) / 100), round((o.y + e.y) / 100), round((o.z - e.z) / 100), round((o.z + e.z) / 100)]])
