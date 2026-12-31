"""Step 6, run inside the Unreal editor after walk.py: settings of the player's figure. It is the elf, if she is there (figure/elf.py), otherwise Unreal's plain figure."""
import unreal

edit = unreal.BlueprintEditorLibrary
path = "/Game/ThirdPerson/Blueprints/BP_ThirdPersonCharacter"
blueprint = unreal.load_asset(path)
figure = unreal.get_default_object(edit.generated_class(blueprint))
body = figure.get_editor_property("mesh")
body.set_editor_properties(dict(hidden_in_game=False, visible=True, owner_no_see=False))      # seen from behind, always
store = unreal.EditorAssetLibrary
elf = "/Game/Elf/elf_bones"
body.set_skeletal_mesh_asset(unreal.load_asset(elf if store.does_asset_exist(elf) else "/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple"))
figure.set_editor_properties(dict(use_controller_rotation_yaw=False))                        # the mouse goes around the figure, so that it can be seen from the front
move = figure.get_editor_property("character_movement")
move.set_editor_properties(dict(max_walk_speed=550.0, max_acceleration=1800.0, braking_deceleration_walking=1400.0, jump_z_velocity=620.0,
                                max_step_height=50.0, walkable_floor_angle=48.0, air_control=0.4, max_fly_speed=280.0, braking_deceleration_flying=160.0))  # it "flies" while it swims, see swim.py
move.set_editor_properties(dict(orient_rotation_to_movement=True, use_controller_desired_rotation=False))      # it turns to where it walks
move.set_editor_properties(dict(push_force_scaled_to_mass=True, initial_push_force_factor=60.0, push_force_factor=900.0))  # strong enough for blocks, and light things do not shoot away
boom, eye = None, None                                        # the camera and its arm live in the blueprint, not in its class
names = unreal.SubobjectDataBlueprintFunctionLibrary
for handle in unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem).k2_gather_subobject_data_for_blueprint(blueprint):
    part = names.get_object(names.get_data(handle))
    if isinstance(part, unreal.SpringArmComponent):
        boom = part
    if isinstance(part, unreal.CameraComponent):
        eye = part
if eye:
    look = eye.get_editor_property("post_process_settings")
    look.set_editor_properties(dict(override_motion_blur_amount=True, motion_blur_amount=0.08))      # with Unreal's 0.5 the figure melts into the forest when the view turns
    eye.set_editor_property("post_process_settings", look)
if boom:
    boom.set_editor_properties(dict(target_arm_length=420.0, socket_offset=unreal.Vector(0, 45, 55), enable_camera_lag=True, camera_lag_speed=9.0))
edit.compile_blueprint(blueprint)
store.save_asset(path, only_if_is_dirty=False)                # Unreal does not notice these changes by itself
[body.get_skeletal_mesh_asset().get_name(), move.max_walk_speed, boom.target_arm_length if boom else "no camera arm found", eye.get_editor_property("post_process_settings").motion_blur_amount if eye else "no camera found"]
