"""Takes pictures of the unicorn and its rider on the stage (run inside the Unreal editor, after figure/unicorn.py).

    python unreal/call.py figure/unicorn_look.py   -> Saved/unicorn/stage_<movement>_<view>.png

Uses a camera of its own that is removed again. Changes and saves nothing."""
import unreal

VIEWS = {"side": (640, 60, 150, 180), "front": (330, 560, 160, -120), "back": (-330, -560, 200, 60), "seat": (330, -20, 215, 180)}      # x, y, z, direction
SIZE = 900
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
folder = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()) + "unicorn"
target = unreal.RenderingLibrary.create_render_target2d(world, SIZE, SIZE, unreal.TextureRenderTargetFormat.RTF_RGBA8_SRGB)


def drop():
    for a in actors.get_all_level_actors():
        if a.get_actor_label() == "Unicorn camera":
            actors.destroy_actor(a)


def shoot(name, place, others):
    camera = actors.spawn_actor_from_class(unreal.SceneCapture2D, unreal.Vector())
    camera.set_actor_label("Unicorn camera")
    lens = camera.capture_component2d
    lens.set_editor_properties(dict(texture_target=target, capture_source=unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR, fov_angle=34.0, capture_every_frame=False, always_persist_rendering_state=True))
    look = lens.get_editor_property("post_process_settings")
    look.set_editor_properties(dict(override_auto_exposure_bias=True, auto_exposure_bias=-0.4))
    lens.set_editor_property("post_process_settings", look)
    for o in others:
        lens.hide_actor_components(o)
    made = []
    for view, (x, y, z, turn) in VIEWS.items():
        camera.set_actor_location_and_rotation(place + unreal.Vector(x, y, z), unreal.Rotator(0, -4, turn), False, False)
        for _ in range(8):
            lens.capture_scene()
        made.append(f"stage_{name}_{view}.png")
        unreal.RenderingLibrary.export_render_target(world, target, folder, made[-1])
    return made


drop()
all_figures = [a for a in actors.get_all_level_actors() if isinstance(a, unreal.SkeletalMeshActor)]
horses = {a.get_actor_label().split()[-1]: a for a in all_figures if a.get_actor_label().startswith("Unicorn ") and "rider" not in a.get_actor_label()}
made = []
for name, horse in horses.items():
    mine = [horse] + [a for a in all_figures if a.get_actor_label() == f"Unicorn rider {name}"]
    made += shoot(name, horse.get_actor_location(), [a for a in all_figures if a not in mine])
drop()
made
