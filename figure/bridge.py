"""Gets the editor ready to receive a model from Tripo Studio (run inside the Unreal editor).

    python unreal/call.py figure/bridge.py

The Tripo bridge puts every model it receives into the level that is open. So this opens the stage
/Game/Tripo/Stage first (made when missing: a floor and lights, nothing else), then the panel of the
bridge, which starts its server on this computer (127.0.0.1:60620). The model's files go to
/Game/TripoModels. On 31 December 2026 the plugin was loaded, but its panel did not open this way; the
stage did, and figure/elf.py needs only the stage. Does nothing while the game runs or while something is unsaved."""
import unreal

STAGE = "/Game/Tripo/Stage"
PANEL = "TripoWebSocketTab"

levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
files = unreal.EditorLoadingAndSavingUtils


def put(kind, label, place, turn=(0, 0, 0)):
    actor = actors.spawn_actor_from_class(kind, unreal.Vector(*place), unreal.Rotator(*turn))
    actor.set_actor_label(label)
    return actor


def make_stage():
    levels.new_level(STAGE)
    floor = put(unreal.StaticMeshActor, "Floor", (0, 0, 0))
    floor.static_mesh_component.set_static_mesh(unreal.load_asset("/Engine/BasicShapes/Plane"))
    floor.set_actor_scale3d(unreal.Vector(20, 20, 1))
    sun = put(unreal.DirectionalLight, "Sun", (0, 0, 500), (0, -38, -60))        # from the front: figures look along +y
    sun.light_component.set_editor_property("intensity", 6.0)
    put(unreal.SkyAtmosphere, "Air", (0, 0, 0))
    sky = put(unreal.SkyLight, "Sky", (0, 0, 500))
    sky.light_component.set_editor_property("real_time_capture", True)
    levels.save_current_level()


def ready():
    if levels.is_in_play_in_editor():
        return "the game is running: nothing was changed"
    unsaved = [p.get_name() for p in files.get_dirty_map_packages() + files.get_dirty_content_packages()]
    if unsaved:
        return "unsaved, nothing was changed: " + ", ".join(unsaved[:5])
    if unreal.EditorAssetLibrary.does_asset_exist(STAGE):
        levels.load_level(STAGE)
    else:
        make_stage()
    tab = unreal.get_editor_subsystem(unreal.EditorUtilitySubsystem).spawn_registered_tab_by_id(PANEL)
    level = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_path_name()
    return f"level {level}, panel of the bridge {'open' if tab else 'NOT open'}"


ready()
