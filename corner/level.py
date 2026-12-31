"""The test spot, step 3, run inside the Unreal editor: a level of its own (/Game/Maps/Corner) with the land, its surfaces, the river and the light of the valley.
The valley is not opened for writing."""
import json
import os

import unreal

ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
LEVEL, HOME = "/Game/Maps/Corner", "/Game/Corner"
assets, edit = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
lands = unreal.get_editor_subsystem(unreal.LandscapeEditorSubsystem)
read = lambda *p: open(os.path.join(ROOT, *p), encoding="utf8").read()
if unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages():
    raise RuntimeError("the open level has unsaved changes: " + str([str(p.get_name()) for p in unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()]))
if not (levels.load_level(LEVEL) if assets.does_asset_exist(LEVEL) else levels.new_level(LEVEL, False)):
    raise RuntimeError("the level was not opened")
if not unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_path_name().startswith(LEVEL):
    raise RuntimeError("wrong level")

# --- land
info = json.loads(read("corner", "ground.json"))
for old in lands.get_landscapes():
    lands.delete_landscape(old)
land = lands.create_landscape(unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0), unreal.Vector(100, 100, info["scale_z"]), unreal.IntPoint(8, 8), 2, 63, None, 4)
land.set_actor_label("Corner land")
lands.import_heightmap_from_file(land, "Layer", os.path.join(ROOT, "corner", "ground.png"))

# --- its surfaces: the valley's material with the maps of this land
tasks = []
for name in ("cover_a", "cover_b", "cover_c", "trace"):
    t = unreal.AssetImportTask()
    for k, v in dict(filename=os.path.join(ROOT, "Saved", "corner", name + ".tga"), destination_path=HOME, destination_name=name, automated=True, replace_existing=True, save=False).items():
        t.set_editor_property(k, v)
    tasks.append(t)
tools.import_asset_tasks(tasks)
for name in ("cover_a", "cover_b", "cover_c", "trace"):
    x = unreal.load_asset(f"{HOME}/{name}")
    x.set_editor_properties(dict(srgb=False, never_stream=True, compression_settings=unreal.TextureCompressionSettings.TC_BC7, address_x=unreal.TextureAddress.TA_CLAMP, address_y=unreal.TextureAddress.TA_CLAMP))
    assets.save_loaded_asset(x)
path = HOME + "/Land"
m = unreal.load_asset(path) if assets.does_asset_exist(path) else assets.duplicate_asset("/Game/Ground/Land", path)
for n in edit.get_material_expressions(m) if hasattr(edit, "get_material_expressions") else unreal.ObjectIterator(unreal.MaterialExpression):
    if n.get_outermost() != m.get_outermost():
        continue
    if isinstance(n, unreal.MaterialExpressionCustom):
        c = n.get_editor_property("code")
        n.set_editor_property("code", c.replace("(P.xy + 2032.5) / 4096", "(P.xy + 504.5) / 1024").replace("px.xy / 4096", "px.xy / 1024").replace("py.xy / 4096", "py.xy / 1024").replace("float2(6, 1.6) / 4096", "float2(6, 1.6) / 1024"))
    elif isinstance(n, unreal.MaterialExpressionTextureObject):
        t = n.get_editor_property("texture").get_name()
        if t in ("cover_a", "cover_b", "cover_c", "trace"):
            n.set_editor_property("texture", unreal.load_asset(f"{HOME}/{t}"))
edit.recompile_material(m)
assets.save_loaded_asset(m)
land.set_editor_property("landscape_material", m)

# --- light and air: the same as in the valley, without its mist over the lake
sky = read("unreal", "sky.py")
a, b = sky.index("for a in actors.get_all_level_actors():\n    if a.get_actor_label().startswith(\"Water mist\")"), sky.index("look = one(")
exec(compile(sky[:a] + sky[b:].split("levels.save_current_level()")[0], "sky.py", "exec"), dict(__name__="sky"))

# --- river
for x in actors.get_all_level_actors():
    if isinstance(x, (unreal.WaterBody, unreal.WaterZone)):
        actors.destroy_actor(x)
zone = actors.spawn_actor_from_class(unreal.WaterZone, unreal.Vector(0, 0, 0))
zone.set_actor_label("Water zone")
zone.set_editor_properties(dict(zone_extent=unreal.Vector2D(100800, 100800), render_target_resolution=unreal.IntPoint(1024, 1024), half_precision_texture=False))
zone.get_component_by_class(unreal.BoxComponent).set_visibility(False)
line = json.loads(read("corner", "river.json"))
r = actors.spawn_actor_from_class(unreal.WaterBodyRiver, unreal.Vector(0, 0, 0))
r.set_actor_label("River")
c = r.get_component_by_class(unreal.WaterBodyComponent)
c.set_editor_property("affects_landscape", False)
c.set_water_zone_override(zone)
s = c.get_water_spline()
s.set_closed_loop(False, False)
s.set_spline_points([unreal.Vector(p["x"] * 100, p["y"] * 100, p["z"] * 100) for p in line], unreal.SplineCoordinateSpace.WORLD, True)
s.k2_synchronize_and_broadcast_data_change()
for i, p in enumerate(line):
    c.set_river_width_at_spline_input_key(i, p["width"] * 100)
    c.set_river_depth_at_spline_input_key(i, p["depth"] * 100)
    c.set_water_velocity_at_spline_input_key(i, 130)
c.set_water_material(unreal.load_asset("/Game/Water/River"))
s.k2_synchronize_and_broadcast_data_change()
c.set_editor_property("shape_dilation", 512.0)
for x in actors.get_all_level_actors():
    if "WaterBrushManager" in x.get_actor_label():
        actors.destroy_actor(x)
levels.save_current_level()
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
str([sorted(x.get_actor_label() for x in actors.get_all_level_actors() if not isinstance(x, unreal.LandscapeProxy)), str(land.get_actor_bounds(False))])
