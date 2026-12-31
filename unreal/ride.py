"""Travelling on the unicorn: it waits near the elf; E mounts, E again dismounts, and from far away E calls it.
Runs from outside, after unreal/swim.py and figure/unicorn.py: python unreal/ride.py

Writes /Game/Unicorn/ABP_Unicorn (its movements by speed), ABP_Ride (the elf's seat), BP_Unicorn (the one that waits) and
the parts `Unicorn`, `Riding` and the events `Ride`, `GetOn`, `GetOff`, `Call`, `TrySpot` in the figure's blueprint.
While she rides, the player stays the elf's blueprint: the unicorn is a second mesh in it and she hangs on its bone
`saddle`. So the camera, the water, the bending plants and all checks go on as they are. No level is changed."""
import json

from call import not_playing, script, use

FIGURE = "/Game/ThirdPerson/Blueprints/BP_ThirdPersonCharacter"
HOME = "/Game/Unicorn"
WALKS = "/Game/Characters/Mannequins/Anims/Unarmed/ABP_Unarmed"
RIDING = dict(fast=1100.0, push=650.0, turn=140.0, radius=62.0, arm=640.0, up=125.0)            # speed 11 m/s = 40 km/h
AFOOT = dict(fast=550.0, push=1800.0, turn=500.0, radius=35.0, arm=420.0, up=55.0)
NEAR = 480.0                                                                                      # cm: close enough to mount

PARTS = '''
import unreal
edit, store = unreal.BlueprintEditorLibrary, unreal.EditorAssetLibrary
tools, home, figure = unreal.AssetToolsHelpers.get_asset_tools(), "%s", "%s"
def variables(path, **kinds):
    b = unreal.load_asset(path)
    there = [str(n) for n in edit.list_member_variable_names(b)]
    for n, k in kinds.items():
        if n not in there:
            edit.add_member_variable(b, n, edit.get_struct_type(unreal.Transform.static_struct()) if k == "transform" else edit.get_basic_type_by_name(k))
    edit.compile_blueprint(b)
    return b
for name, mesh in (("ABP_Unicorn", home + "/unicorn_bones"), ("ABP_Ride", "/Game/Elf/elf_bones")):
    if not store.does_asset_exist(f"{home}/{name}"):
        maker = unreal.AnimBlueprintFactory()
        maker.set_editor_property("target_skeleton", unreal.load_asset(mesh).get_editor_property("skeleton"))
        maker.set_editor_property("parent_class", unreal.AnimInstance)
        tools.create_asset(name, home, unreal.AnimBlueprint, maker)
    variables(f"{home}/{name}", Speed="real")
if not store.does_asset_exist(home + "/BP_Unicorn"):
    maker = unreal.BlueprintFactory()
    maker.set_editor_property("parent_class", unreal.Character)
    tools.create_asset("BP_Unicorn", home, unreal.Blueprint, maker)
variables(home + "/BP_Unicorn", Come="bool")
variables(figure, Riding="bool", Found="bool", Beast="transform")
b = unreal.load_asset(figure)
names, bench = unreal.SubobjectDataBlueprintFunctionLibrary, unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
all_ = bench.k2_gather_subobject_data_for_blueprint(b)
known = {str(names.get_variable_name(names.get_data(h))): h for h in all_}
if "Unicorn" not in known:
    given = unreal.AddNewSubobjectParams(parent_handle=known["CapsuleComponent"], new_class=unreal.SkeletalMeshComponent, blueprint_context=b)
    handle, why = bench.add_new_subobject(given)
    bench.rename_subobject(handle, unreal.Text("Unicorn"))
    known["Unicorn"] = handle
edit.compile_blueprint(b)
str([sorted(known), str(why) if "why" in dir() else ""])
''' % (HOME, FIGURE)

# by speed: standing, walking (1.4 m/s), trotting (3.4), galloping (11); in between they play faster or slower, so the hooves do not slide
GAITS = '''
(event `self.BlueprintUpdateAnimation`
  (params (DeltaTimeX))
  (bind owner (`self.GetOwningActor`))
  (if (`KismetSystemLibrary.IsValid` owner)
    (set `self.Speed` (`KismetMathLibrary.FInterpTo` (`self.Speed`) (`KismetMathLibrary.VSizeXY` (`Actor.GetVelocity` :`self` owner)) DeltaTimeX 8.0))))
'''
rate = lambda at, low, high: f"(`KismetMathLibrary.FClamp` (/ (`self.Speed`) {at}) {low} {high})"
UNICORN = f'''
(animgraph `AnimGraph`
  (bind Machine_0 (`StateMachine` :`Machine` `Gaits`))
  (bind Root_0 (`Root` :`Result` Machine_0)))

(statemachine `Gaits`
  (entry `Stand`)
  (state `Stand`
    (bind A (`SequencePlayer` :`Sequence` {HOME}/Idle.Idle))
    (bind R (`StateResult` :`Result` A)))
  (state `Walk`
    (bind A (`SequencePlayer` :`Sequence` {HOME}/Walk.Walk :`PlayRate` {rate(140.0, 0.6, 1.6)}))
    (bind R (`StateResult` :`Result` A)))
  (state `Trot`
    (bind A (`SequencePlayer` :`Sequence` {HOME}/Trot.Trot :`PlayRate` {rate(340.0, 0.7, 1.7)}))
    (bind R (`StateResult` :`Result` A)))
  (state `Gallop`
    (bind A (`SequencePlayer` :`Sequence` {HOME}/Gallop.Gallop :`PlayRate` {rate(1100.0, 0.7, 1.25)}))
    (bind R (`StateResult` :`Result` A)))
  (transition `Stand` `Walk` :`CrossfadeDuration` 0.25 :`BlendMode` Cubic (rule (> (`self.Speed`) 20.0)))
  (transition `Walk` `Stand` :`CrossfadeDuration` 0.35 :`BlendMode` Cubic (rule (< (`self.Speed`) 12.0)))
  (transition `Walk` `Trot` :`CrossfadeDuration` 0.25 :`BlendMode` Cubic (rule (> (`self.Speed`) 220.0)))
  (transition `Trot` `Walk` :`CrossfadeDuration` 0.3 :`BlendMode` Cubic (rule (< (`self.Speed`) 180.0)))
  (transition `Trot` `Gallop` :`CrossfadeDuration` 0.25 :`BlendMode` Cubic (rule (> (`self.Speed`) 580.0)))
  (transition `Gallop` `Trot` :`CrossfadeDuration` 0.3 :`BlendMode` Cubic (rule (< (`self.Speed`) 500.0))))
'''
RIDER = f'''
(animgraph `AnimGraph`
  (bind Machine_0 (`StateMachine` :`Machine` `Seats`))
  (bind Root_0 (`Root` :`Result` Machine_0)))

(statemachine `Seats`
  (entry `Calm`)
  (state `Calm`
    (bind A (`SequencePlayer` :`Sequence` {HOME}/RideCalm.RideCalm))
    (bind R (`StateResult` :`Result` A)))
  (state `Fast`
    (bind A (`SequencePlayer` :`Sequence` {HOME}/RideFast.RideFast :`PlayRate` {rate(1100.0, 0.7, 1.25)}))
    (bind R (`StateResult` :`Result` A)))
  (transition `Calm` `Fast` :`CrossfadeDuration` 0.35 :`BlendMode` Cubic (rule (> (`self.Speed`) 560.0)))
  (transition `Fast` `Calm` :`CrossfadeDuration` 0.45 :`BlendMode` Cubic (rule (< (`self.Speed`) 480.0))))
'''
# the one that waits comes up to her when it is called, and stops two and a half metres away
WAITS = '''
(event `self.ReceiveTick`
  (params (DeltaSeconds))
  (if (`self.Come`)
    (bind who (`GameplayStatics.GetPlayerCharacter` 0))
    (if (`KismetSystemLibrary.IsValid` who)
      (bind way (- (`Actor.K2_GetActorLocation` :`self` who) (`self.K2_GetActorLocation`)))
      (if (> (`KismetMathLibrary.VSizeXY` way) 260.0)
        (`self.AddMovementInput` (`KismetMathLibrary.Normal2D` way) 1.0 false)
        (else
          (set `self.Come` false))))))
'''


def settings(on, d):
    return f'''
  (set `self.Riding` {on})
  (set `self.Fast` {d["fast"]})
  (set `self.Push` {d["push"]})
  (set `self.Turn` {d["turn"]})
  (set `CharacterMovementComponent.MaxAcceleration` (`self.CharacterMovement`) {d["push"]})
  (set `CharacterMovementComponent.RotationRate` (`self.CharacterMovement`) (`KismetMathLibrary.MakeRotator` 0.0 0.0 {d["turn"]}))
  (`CapsuleComponent.SetCapsuleRadius` :`self` (`self.CapsuleComponent`) :`Radius` {d["radius"]} :`bUpdateOverlaps` true)
  (set `SpringArmComponent.TargetArmLength` (`self.CameraBoom`) {d["arm"]})
  (set `SpringArmComponent.SocketOffset` (`self.CameraBoom`) (`KismetMathLibrary.MakeVector` 0.0 45.0 {d["up"]}))
  (`SceneComponent.SetVisibility` :`self` (`self.Unicorn`) :`bNewVisibility` {on} :`bPropagateToChildren` false)'''


SPOTS = "\n  ".join(f"(`self.TrySpot` {a}.0)" for a in (125, -125, 90, -90, 160, -160, 55, -55, 20, -20))
FIGURE_EVENTS = f'''
(event `Key|E`
  (:`Pressed`
    (`self.Ride`)))

(event `Ride`
  (if (`self.Riding`)
    (if (not (`self.Swimming`))
      (`self.GetOff`))
    (else
      (bind horse (`GameplayStatics.GetActorOfClass` "{HOME}/BP_Unicorn.BP_Unicorn_C"))
      (if (and (`KismetSystemLibrary.IsValid` horse) (< (`self.GetDistanceTo` horse) {NEAR}))
        (if (not (`self.Swimming`))
          (`self.GetOn` horse))
        (else
          (`self.Call`))))))

(event `GetOn`
  (params (Horse :type "Actor Object Reference"))
  (bind place (`Actor.K2_GetActorLocation` :`self` Horse))
  (bind face (`Actor.K2_GetActorRotation` :`self` Horse))
{settings("true", RIDING)[1:]}
  (`self.K2_SetActorLocationAndRotation` (+ place (0 0 4)) face false true)
  (`SceneComponent.K2_AttachToComponent` :`self` (`self.Mesh`) :`Parent` (`self.Unicorn`) :`SocketName` "saddle" :`LocationRule` "SnapToTarget" :`RotationRule` "SnapToTarget" :`ScaleRule` "KeepWorld" :`bWeldSimulatedBodies` false)
  (`SkeletalMeshComponent.SetAnimInstanceClass` :`self` (`self.Mesh`) :`NewClass` "{HOME}/ABP_Ride.ABP_Ride_C")
  (`Actor.K2_DestroyActor` :`self` Horse))                     ; last: its place is asked for up to here

(event `GetOff`
  (set `self.Beast` (`self.GetTransform`))                      ; where the unicorn stays
  (bind left (* (`self.GetActorRightVector`) -1.0)){settings("false", AFOOT)}
  (`SceneComponent.K2_AttachToComponent` :`self` (`self.Mesh`) :`Parent` (`self.CapsuleComponent`) :`SocketName` "None" :`LocationRule` "KeepWorld" :`RotationRule` "KeepWorld" :`ScaleRule` "KeepWorld" :`bWeldSimulatedBodies` false)
  (`SceneComponent.K2_SetRelativeLocationAndRotation` :`self` (`self.Mesh`) :`NewLocation` (0 0 -89) :`NewRotation` (`KismetMathLibrary.MakeRotator` 0.0 0.0 270.0) :`bSweep` false :`bTeleport` true)
  (`SkeletalMeshComponent.SetAnimInstanceClass` :`self` (`self.Mesh`) :`NewClass` "{WALKS}.ABP_Unarmed_C")
  ; to its left, or to its right if a trunk is in the way
  (bind (thing blocked) (`KismetSystemLibrary.SphereTraceSingle` (`self.K2_GetActorLocation`) (+ (`self.K2_GetActorLocation`) (* left 135.0)) 34.0 "TraceTypeQuery1" false _ "None" true))
  (`self.K2_AddActorWorldOffset` (+ (* left (select `bool` blocked :`false` 135.0 :`true` -135.0)) (0 0 12)) false true)
  (`|SpawnActorFromClass` "{HOME}/BP_Unicorn.BP_Unicorn_C" (`self.Beast`) "AlwaysSpawn"))

(event `Call`
  (set `self.Found` false)
  {SPOTS})

; six metres away: firm ground no lower than her feet, and nothing between it and her
(event `TrySpot`
  (params (Angle :type "Float (double-precision)"))
  (if (not (`self.Found`))
    (bind here (`self.K2_GetActorLocation`))
    (bind spot (+ here (* (`KismetMathLibrary.RotateAngleAxis` (`self.GetActorForwardVector`) Angle (0 0 1)) 600.0)))
    (bind (floor firm) (`KismetSystemLibrary.SphereTraceSingle` (+ spot (0 0 300)) (- spot (0 0 400)) 50.0 "TraceTypeQuery1" false _ "None" true))
    (bind (wall blocked) (`KismetSystemLibrary.SphereTraceSingle` (+ here (0 0 40)) (+ spot (0 0 60)) 55.0 "TraceTypeQuery1" false _ "None" true))
    (bind ground (`GameplayStatics.BreakHitResult` floor))
    (if (and firm (not blocked) (> (.z (`.ImpactPoint` ground)) (- (.z here) 130.0)))
      (set `self.Found` true)
      (bind place (+ (`.ImpactPoint` ground) (0 0 100)))
      (bind face (`KismetMathLibrary.FindLookAtRotation` spot here))
      (bind horse (`GameplayStatics.GetActorOfClass` "{HOME}/BP_Unicorn.BP_Unicorn_C"))
      (if (`KismetSystemLibrary.IsValid` horse)
        (`Actor.K2_DestroyActor` :`self` horse))
      (`|SpawnActorFromClass` "{HOME}/BP_Unicorn.BP_Unicorn_C" (`KismetMathLibrary.MakeTransform` place (`KismetMathLibrary.MakeRotator` 0.0 0.0 (.yaw face)) (1 1 1)) "AlwaysSpawn"))))
'''

LOOKS = '''
import unreal
edit, store, home, figure = unreal.BlueprintEditorLibrary, unreal.EditorAssetLibrary, "%s", "%s"
mesh = unreal.load_asset(home + "/unicorn_bones")
for name in ("ABP_Unicorn", "ABP_Ride"):
    edit.compile_blueprint(unreal.load_asset(f"{home}/{name}"))
moves = unreal.load_class(None, home + "/ABP_Unicorn.ABP_Unicorn_C")
b = unreal.load_asset(home + "/BP_Unicorn")
one = unreal.get_default_object(edit.generated_class(b))
one.get_editor_property("capsule_component").set_capsule_size(62.0, 90.0)
body = one.get_editor_property("mesh")
body.set_skeletal_mesh_asset(mesh)
body.set_anim_instance_class(moves)
body.set_editor_properties(dict(relative_location=unreal.Vector(0, 0, -89), relative_rotation=unreal.Rotator(roll=0, pitch=0, yaw=-90)))
one.set_editor_properties(dict(use_controller_rotation_yaw=False))
one.set_editor_property("Come", True)                          # wherever it appears, it walks up to her
one.get_editor_property("character_movement").set_editor_properties(dict(run_physics_with_no_controller=True, orient_rotation_to_movement=True, max_walk_speed=300.0, max_acceleration=350.0,
    braking_deceleration_walking=500.0, rotation_rate=unreal.Rotator(roll=0, pitch=0, yaw=140), max_step_height=50.0, walkable_floor_angle=48.0))
edit.compile_blueprint(b)
b = unreal.load_asset(figure)
names, bench = unreal.SubobjectDataBlueprintFunctionLibrary, unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
for h in bench.k2_gather_subobject_data_for_blueprint(b):
    d = names.get_data(h)
    if str(names.get_variable_name(d)) == "Unicorn":
        part = names.get_object_for_blueprint(d, b)
        part.set_skeletal_mesh_asset(mesh)
        part.set_anim_instance_class(moves)
        part.set_editor_properties(dict(relative_location=unreal.Vector(0, 0, -89), relative_rotation=unreal.Rotator(roll=0, pitch=0, yaw=-90), visible=False))
        part.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
edit.compile_blueprint(b)
[store.save_asset(p, only_if_is_dirty=False) for p in (home + "/ABP_Unicorn", home + "/ABP_Ride", home + "/BP_Unicorn", figure)]
''' % (HOME, FIGURE)


def write(kind, path, text):
    answer = json.loads(use(kind + "Write", assetPath=path, dsl=text)[0])["returnValue"]
    print(path.split("/")[-1], answer.get("warnings") or "written")


if __name__ == "__main__":
    BLUEPRINT, ANIMATION = "BlueprintToolsets.BlueprintDslToolset/", "AnimBlueprintToolset.AnimBlueprintDslToolset/"
    not_playing()
    print(script(PARTS))
    for name, graph in (("ABP_Unicorn", UNICORN), ("ABP_Ride", RIDER)):
        write(BLUEPRINT, f"{HOME}/{name}", GAITS)
        write(ANIMATION, f"{HOME}/{name}", graph)
    write(BLUEPRINT, f"{HOME}/BP_Unicorn", WAITS)
    write(BLUEPRINT, FIGURE, FIGURE_EVENTS)
    print(script(LOOKS))
