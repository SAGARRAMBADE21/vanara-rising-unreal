"""Takes pictures of the two monsters on the stage (run inside the Unreal editor, after figure/monster.py).

    python unreal/call.py figure/monster_look.py   -> Saved/monsters/stage_<name>_<movement>_<view>.png

Uses a camera of its own that is removed again. Changes and saves nothing."""
import unreal

VIEWS = {"front": (150, 430, 130, -109), "side": (430, 60, 130, 188), "back": (-240, -390, 150, 58), "face": (60, 190, 0, -107)}       # x, y, z, direction; z of the face is its height
HEAD = {"Ghoul": {"Idle": 143, "Scream": 118}, "Undead": {"Idle": 195, "Roar": 212}}
FAR = {"Ghoul": 1.0, "Undead": 1.4}
SIZE = 800
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
folder = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()) + "monsters"
target = unreal.RenderingLibrary.create_render_target2d(world, SIZE, SIZE, unreal.TextureRenderTargetFormat.RTF_RGBA8_SRGB)


def drop():
    for a in actors.get_all_level_actors():
        if a.get_actor_label() == "Monster camera":
            actors.destroy_actor(a)


drop()
figures = [a for a in actors.get_all_level_actors() if isinstance(a, unreal.SkeletalMeshActor)]
made = []
for figure in figures:
    words = figure.get_actor_label().split()
    if words[0] != "Monster":
        continue
    camera = actors.spawn_actor_from_class(unreal.SceneCapture2D, unreal.Vector())
    camera.set_actor_label("Monster camera")
    lens = camera.capture_component2d
    lens.set_editor_properties(dict(texture_target=target, capture_source=unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR, fov_angle=36.0, capture_every_frame=False, always_persist_rendering_state=True))
    look = lens.get_editor_property("post_process_settings")
    look.set_editor_properties(dict(override_auto_exposure_bias=True, auto_exposure_bias=-0.3))
    lens.set_editor_property("post_process_settings", look)
    for o in figures:
        if o != figure:
            lens.hide_actor_components(o)
    for view, (x, y, z, turn) in VIEWS.items():
        if view == "face" and words[2] not in HEAD[words[1]]:
            continue
        far = FAR[words[1]]
        camera.set_actor_location_and_rotation(figure.get_actor_location() + unreal.Vector(x * far, y * far, HEAD[words[1]][words[2]] if view == "face" else z * far), unreal.Rotator(0, -3, turn), False, False)
        for _ in range(8):
            lens.capture_scene()
        made.append(f"stage_{words[1]}_{words[2]}_{view}.png")
        unreal.RenderingLibrary.export_render_target(world, target, folder, made[-1])
drop()
made
