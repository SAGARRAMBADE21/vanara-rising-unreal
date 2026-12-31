"""Step 6, run inside the Unreal editor: makes the valley a place to walk in. Land and water are always there, tree trunks are solid,
walls nobody sees stop the figure at the edge, and the game starts at the lake with Unreal's own figure (a stand-in for Hanuman)."""
import json
import math
import os

import unreal

ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
parts = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
names = unreal.SubobjectDataBlueprintFunctionLibrary
START, LOOK_AT = (2769.8, 2619.3), (2330, 900)      # metres on the height map: the open lake shore, facing the waterfall; nine metres further back trees hid the sky
CELL = 256                                           # metres; solid trunks are loaded only around the player

unreal.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous(["/Game/ThirdPerson", "/Game/Characters", "/Game/Input"], True)

always = 0
for a in actors.get_all_level_actors():
    label = a.get_actor_label()
    if label.startswith(("Trunks ", "Edge ", "Start")):
        actors.destroy_actor(a)
    elif isinstance(a, (unreal.LandscapeProxy, unreal.WaterBody)) or label == "Fall water":
        if a.get_editor_property("is_spatially_loaded"):
            a.set_editor_property("is_spatially_loaded", False)       # else the game shows holes further away
            always += 1


def solid(label, mesh, places, near):
    """Bodies that nobody sees but the figure bumps into. The camera passes through them."""
    home = actors.spawn_actor_from_class(unreal.Actor, unreal.Vector(0, 0, 0))   # not at the trees: after a restart Unreal had moved the bodies of such an actor to the middle of the map
    home.set_actor_label(label)
    home.set_editor_property("is_spatially_loaded", near)
    root = parts.k2_gather_subobject_data_for_instance(home)[0]
    handle, why = parts.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=root, new_class=unreal.InstancedStaticMeshComponent))
    c = names.get_object(names.get_data(handle))
    c.set_mobility(unreal.ComponentMobility.STATIC)
    c.set_static_mesh(mesh)
    c.set_visibility(False)
    c.set_cast_shadow(False)
    c.set_collision_profile_name("BlockAll")
    c.set_collision_response_to_channel(unreal.CollisionChannel.ECC_CAMERA, unreal.CollisionResponseType.ECR_IGNORE)
    c.set_collision_response_to_channel(unreal.CollisionChannel.ECC_VISIBILITY, unreal.CollisionResponseType.ECR_IGNORE)
    c.add_instances(places, False, True)
    return home


cylinder, cube = unreal.load_asset("/Engine/BasicShapes/Cylinder"), unreal.load_asset("/Engine/BasicShapes/Cube")
cells = {}
stems = json.load(open(os.path.join(ROOT, "plants", "trunks.json")))             # measured by plants/trunks.py; some trees have three
for kind, rows in json.load(open(os.path.join(ROOT, "plants", "places.json"))).items():
    for x, y, z, turn, size, pick, *tilt in rows if kind in stems else ():
        cell = cells.setdefault((int((y - 2032) // CELL), int((x - 2032) // CELL)), [])
        east, north = math.cos(math.radians(turn)) * size, math.sin(math.radians(turn)) * size
        for dx, dy, thick in stems[kind][int(pick * 0.9999 * len(stems[kind]))]:
            at = unreal.Vector((x - 2032) * 100 + dx * east - dy * north, (y - 2032) * 100 + dx * north + dy * east, z * 100 + 150)
            wide = thick * size / 50                                              # the cylinder is 1 m wide and high
            cell.append(unreal.Transform(at, unreal.Rotator(0, 0, 0), unreal.Vector(wide, wide, 5)))
for (row, column), places in sorted(cells.items()):
    solid(f"Trunks {row} {column}", cylinder, places, True)

far = 2020 * 100
for name, x, y, wide, deep in (("west", -far, 0, 2, 4064), ("east", far, 0, 2, 4064), ("north", 0, -far, 4064, 2), ("south", 0, far, 4064, 2)):
    solid("Edge " + name, cube, [unreal.Transform(unreal.Vector(x, y, 60000), unreal.Rotator(0, 0, 0), unreal.Vector(wide, deep, 3000))], False)

land = json.load(open(os.path.join(ROOT, "land", "ground.json")))
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
x, y = (START[0] - 2032) * 100, (START[1] - 2032) * 100
hit = unreal.SystemLibrary.line_trace_single(world, unreal.Vector(x, y, 100000), unreal.Vector(x, y, -20000), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], unreal.DrawDebugTrace.NONE, True)
ground = hit.to_tuple()[4].z if hit else None
turn = unreal.MathLibrary.find_look_at_rotation(unreal.Vector(x, y, 0), unreal.Vector((LOOK_AT[0] - 2032) * 100, (LOOK_AT[1] - 2032) * 100, 0))
start = actors.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(x, y, (ground if ground is not None else 200) + 110), turn)
start.set_actor_label("Start")
start.set_editor_property("is_spatially_loaded", False)
mode = unreal.load_class(None, "/Game/ThirdPerson/Blueprints/BP_ThirdPersonGameMode.BP_ThirdPersonGameMode_C")
world.get_world_settings().set_editor_property("default_game_mode", mode)
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
[f"always loaded now: {always}", f"solid trunks: {sum(map(len, cells.values()))} in {len(cells)} groups", f"ground at the start: {ground}", str(mode)]
