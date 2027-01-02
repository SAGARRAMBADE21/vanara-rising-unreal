"""The battle, step 7, run inside the Unreal editor: the arena, a level of its own (/Game/Battle/Arena).

    python unreal/call.py battle/arena.py     makes or renews what this script set; the land is copied only once (for a new copy
                                              delete /Game/Battle/Arena first)

It is a copy of the boulder land /Game/Maps/Corner, which the owner approved. Neither that level nor the valley is changed or saved: the
open level is saved under the new name before anything is moved. Chosen place: 66, 146 (metres from the middle of that land): 20 m around
are level to 1.7 m, without rocks, and 29 boulders stand around it."""
import json
import math
import os

import unreal

ARENA, SOURCE, HOME = "/Game/Battle/Arena", "/Game/Maps/Corner", "/Game/Battle"
X, Y, WIDE = 66.0, 146.0, 21.5                                          # metres
TREES, LOW, SEEN = 210.0, 110.0, 70.0                                     # metres: no tree farther from the middle, no low plant farther, and how far low plants are drawn
PLANTED = "Arena planted, trees %.0f m, low %.0f m" % (TREES, LOW)
START = (-17.5, -6.0)                                                    # where she stands, from the middle
GHOULS = [(3, -9), (6, -3), (4, 5), (9, 2), (8, -11)]
BOSS = (14, 3)
store = unreal.EditorAssetLibrary
levels, actors = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem), unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = lambda: unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()


def ground(x, y):
    hit = unreal.SystemLibrary.line_trace_single(world(), unreal.Vector(x * 100, y * 100, 6000), unreal.Vector(x * 100, y * 100, -3000), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], unreal.DrawDebugTrace.NONE, True)
    return hit.to_tuple()[5].z if hit else 0.0


def plant():
    """Plants the copy again from the same list (corner/trees.py): nothing in the ring (single trees cannot be taken away), and nothing
    so far off that it cannot be seen from there. Done once; an actor with the distances as its name says so."""
    marks = [a for a in actors.get_all_level_actors() if a.get_actor_label().startswith("Arena planted")]
    if [a for a in marks if a.get_actor_label() == PLANTED]:
        return "planted before"
    for a in marks:
        actors.destroy_actor(a)
    root = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
    code = open(os.path.join(root, "corner", "trees.py"), encoding="utf8").read()
    high = ("alder", "oak", "bamboo", "banana", "pachira", "trunk", "stump", "root", "bush", "shrub")
    middling = ("castor", "cassia", "taro", "gold", "youngbanana", "leafy", "rosette")
    keep = f"places = {{k: [r for r in v if ((r[0] - {X}) ** 2 + (r[1] - {Y}) ** 2) ** .5 > ({WIDE + 3.5} if k in {high} else {WIDE - 1.5} if k in {middling} else 0) and ((r[0] - {X}) ** 2 + (r[1] - {Y}) ** 2) ** .5 < ({TREES} if k in {high} else {LOW})] for k, v in places.items()}}\ngroups = {{}}"
    for old, new in (('"/Game/Maps/Corner"', f'"{ARENA}"'), ("space = dict(__name__", f"code = code.replace('groups = {{}}', {keep!r}, 1)\nspace = dict(__name__")):
        if code.count(old) != 1:
            raise RuntimeError("corner/trees.py has changed: " + old)
        code = code.replace(old, new)
    exec(compile(code, "trees.py", "exec"), dict(__name__="trees"))
    tall = ("tropicalPlant_01", "tropicalPlant_02", "tropicalPlant_03", "banana")
    for a in actors.get_all_level_actors():
        for c in a.get_components_by_class(unreal.HierarchicalInstancedStaticMeshComponent) if a.get_actor_label().startswith("Plants ") else ():
            mesh = c.get_editor_property("static_mesh")
            if mesh and mesh.get_bounds().box_extent.z < 130:                                         # low plants: not drawn from far away, and only the larger ones throw a shadow
                c.set_cull_distances(int(SEEN * 75), int(SEEN * 100))
                c.set_cast_shadow(mesh.get_name().startswith(tall))
    mark = actors.spawn_actor_from_class(unreal.Actor, unreal.Vector(0, 0, 0))
    mark.set_actor_label(PLANTED)
    return "planted now"


def main():
    if levels.is_in_play_in_editor():
        return "nothing was changed: the game is running"
    dirty = [str(p.get_name()) for p in unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()]
    if [d for d in dirty if not d.startswith((ARENA, "/Game/Tripo/Stage"))]:
        return "nothing was changed: another level has unsaved changes: " + str(dirty)
    if not store.does_asset_exist(ARENA):
        levels.load_level(SOURCE)
        if not unreal.EditorLoadingAndSavingUtils.save_map(world(), ARENA):
            return "the copy could not be saved"
    if not world().get_path_name().startswith(ARENA):
        levels.load_level(ARENA)
    if not world().get_path_name().startswith(ARENA):
        return "wrong level: " + world().get_path_name()
    trees, gone = plant(), 0
    for a in actors.get_all_level_actors():
        if a.get_actor_label().startswith("Battle") or isinstance(a, unreal.PlayerStart):
            actors.destroy_actor(a)
    # trees and bushes that stand inside the ring go; grass and low plants stay and bend
    for a in actors.get_all_level_actors():
        for c in a.get_components_by_class(unreal.InstancedStaticMeshComponent):
            mesh = c.get_editor_property("static_mesh")
            if not mesh or a.get_class().get_name().startswith("Landscape"):
                continue
            high = mesh.get_bounds().box_extent.z * 2
            near = c.get_instances_overlapping_sphere(unreal.Vector(X * 100, Y * 100, 530), (WIDE - 3) * 100, True)
            tall = []
            for i in near:
                t = c.get_instance_transform(i, True)
                if math.hypot(t.translation.x / 100 - X, t.translation.y / 100 - Y) < WIDE - 2 and high * t.scale3d.z > 75:
                    tall.append(i)
            if tall:
                gone += len(tall)
                c.remove_instances(tall)
    middle = ground(X, Y)
    # walls that nobody sees: only figures stop there, arrows fly on
    for k in range(24):
        a = k / 24 * 2 * math.pi
        wall = actors.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector((X + math.cos(a) * WIDE) * 100, (Y + math.sin(a) * WIDE) * 100, middle + 300), unreal.Rotator(roll=0, pitch=0, yaw=math.degrees(a)))
        wall.set_actor_label(f"Battle wall {k}")
        c = wall.static_mesh_component
        c.set_static_mesh(unreal.load_asset("/Engine/BasicShapes/Cube"))
        wall.set_actor_scale3d(unreal.Vector(.6, 2 * math.pi * WIDE / 24 * 1.06, 12))
        c.set_collision_profile_name("Custom")
        c.set_collision_enabled(unreal.CollisionEnabled.QUERY_AND_PHYSICS)
        c.set_collision_object_type(unreal.CollisionChannel.ECC_VEHICLE)
        c.set_collision_response_to_all_channels(unreal.CollisionResponseType.ECR_IGNORE)
        c.set_collision_response_to_channel(unreal.CollisionChannel.ECC_PAWN, unreal.CollisionResponseType.ECR_BLOCK)
        wall.set_actor_hidden_in_game(True)
        c.set_visibility(False)
    x, y = X + START[0], Y + START[1]
    start = actors.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(x * 100, y * 100, ground(x, y) + 100), unreal.Rotator(roll=0, pitch=0, yaw=math.degrees(math.atan2(BOSS[1] - START[1], BOSS[0] - START[0]))))
    start.set_actor_label("Battle start")
    told = []
    for name, places, high in (("BP_Ghoul", GHOULS, 84), ("BP_Boss", [BOSS], 122)):
        kind = unreal.load_class(None, f"{HOME}/{name}.{name}_C")
        for i, (dx, dy) in enumerate(places):
            z = ground(X + dx, Y + dy)
            foe = actors.spawn_actor_from_class(kind, unreal.Vector((X + dx) * 100, (Y + dy) * 100, z + high), unreal.Rotator(roll=0, pitch=0, yaw=math.degrees(math.atan2(START[1] - dy, START[0] - dx))))
            foe.set_actor_label(f"Battle {name[3:]} {i}")
            told.append(round(z))
    world().get_world_settings().set_editor_property("default_game_mode", unreal.load_class(None, f"{HOME}/BP_BattleMode.BP_BattleMode_C"))
    levels.save_current_level()
    return dict(level=world().get_path_name(), trees=trees, tall_plants_taken_away=gone, ground=round(middle), places=told)


main()
