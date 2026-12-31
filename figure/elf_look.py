"""Takes pictures of the elf on her stage (run inside the Unreal editor, after figure/elf.py).

    python unreal/call.py figure/elf_look.py   -> Saved/elf/stage_<name>.png

Uses a camera of its own that is removed again. Changes and saves nothing."""
import unreal

VIEWS = {"front": (0, 520, 100, -90), "side": (520, 0, 100, 180), "back": (300, -430, 100, 125),
         "face": (0, 135, 152, -90), "face_left": (85, 105, 152, -129), "face_right": (-85, 105, 152, -51)}       # x, y, z, direction: around each figure
SIZE = 900

actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
folder = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()) + "elf"
target = unreal.RenderingLibrary.create_render_target2d(world, SIZE, SIZE, unreal.TextureRenderTargetFormat.RTF_RGBA8_SRGB)


def drop_cameras():
    for actor in actors.get_all_level_actors():
        if actor.get_actor_label() == "Elf camera":
            actors.destroy_actor(actor)


def shoot(figure, others):
    camera = actors.spawn_actor_from_class(unreal.SceneCapture2D, unreal.Vector())      # a new one each time: hidden figures stay hidden for a camera
    camera.set_actor_label("Elf camera")
    lens = camera.capture_component2d
    lens.set_editor_properties(dict(texture_target=target, capture_source=unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR, fov_angle=21.0,
                                    capture_every_frame=False, always_persist_rendering_state=True))
    look = lens.get_editor_property("post_process_settings")
    look.set_editor_properties(dict(override_auto_exposure_bias=True, auto_exposure_bias=-0.8))
    lens.set_editor_property("post_process_settings", look)
    for other in others:
        lens.hide_actor_components(other)
    made = []
    for name, (x, y, z, turn) in VIEWS.items():
        camera.set_actor_location_and_rotation(figure.get_actor_location() + unreal.Vector(x, y, z), unreal.Rotator(0, -2, turn), False, False)
        for _ in range(8):                      # a few times, so that light and sharpness settle
            lens.capture_scene()
        made.append(f"stage_{figure.get_actor_label()}_{name}.png")
        unreal.RenderingLibrary.export_render_target(world, target, folder, made[-1])
    return made


drop_cameras()
figures = [a for a in actors.get_all_level_actors() if isinstance(a, unreal.SkeletalMeshActor)]
made = [shoot(f, [o for o in figures if o != f]) for f in figures]
drop_cameras()
made
