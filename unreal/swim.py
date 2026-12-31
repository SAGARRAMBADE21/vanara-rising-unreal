"""Swimming: the figure's logic for deep water, and the blend to the two strokes.
Runs from outside, it writes into the figure's blueprints: python unreal/swim.py
Needs figure.py, swim_moves.py and ripple.py first. All lengths in cm.
Fast, Push and Turn are the figure's speed, acceleration and turning on land; unreal/ride.py changes them on the unicorn."""
import json

from call import not_playing, script, use

FIGURE = "/Game/ThirdPerson/Blueprints/BP_ThirdPersonCharacter"
MOVES = "/Game/Characters/Mannequins/Anims/Unarmed/ABP_Unarmed"
BLUEPRINT = "BlueprintToolsets.BlueprintDslToolset/"
ANIMATION = "AnimBlueprintToolset.AnimBlueprintDslToolset/"

VARIABLES = '''
import unreal
edit = unreal.BlueprintEditorLibrary
kinds = dict(Swimming="bool", WaterLevel="real", RippleWait="real", ClimbLeft="real", WaterFlow=unreal.Vector.static_struct(), Fast="real", Push="real", Turn="real")
for path, names in (("%s", ("Swimming", "WaterLevel", "RippleWait", "ClimbLeft", "WaterFlow", "Fast", "Push", "Turn")), ("%s", ("Swimming",))):
    blueprint = unreal.load_asset(path)
    there = [str(n) for n in edit.list_member_variable_names(blueprint)]
    for name in names:
        if name not in there:
            kind = kinds[name]
            edit.add_member_variable(blueprint, name, edit.get_basic_type_by_name(kind) if isinstance(kind, str) else edit.get_struct_type(kind))
    edit.compile_blueprint(blueprint)
    if "Fast" in names:
        figure = unreal.get_default_object(edit.generated_class(blueprint))
        [figure.set_editor_property(n, v) for n, v in (("Fast", 550.0), ("Push", 1800.0), ("Turn", 500.0))]
"variables ready"
''' % (FIGURE, MOVES)

SAVE = '''
import unreal
for path in ("%s", "%s", "/Game/Swim/Ripple"):
    unreal.BlueprintEditorLibrary.compile_blueprint(unreal.load_asset(path))
[unreal.EditorAssetLibrary.save_asset(path, only_if_is_dirty=False) for path in ("%s", "%s", "/Game/Swim/Ripple")]
''' % (FIGURE, MOVES, FIGURE, MOVES)

# The middle of the figure floats 41 below the surface, so the water stands at the chin.
# It stands up as soon as its feet touch ground it can walk on in water up to 146 deep, and swims from 153 on.
# A jump key does nothing in open water. With a bank or a rock right ahead the figure pulls itself up, just as high as the edge is. Floating logs do not count: they are too thin to stand on.
LOGIC = '''
(event `Swim`
  (params (On :type Boolean))
  (set `self.Swimming` On)
  (set `self.ClimbLeft` 0.0)
  (`MovementComponent.SetPlaneConstraintEnabled` :`self` (`self.CharacterMovement`) :`bEnabled` false)
  (`CharacterMovementComponent.SetMovementMode` :`self` (`self.CharacterMovement`) :`NewMovementMode` (select `bool` On :`false` "MOVE_Falling" :`true` "MOVE_Flying" :!type "EMovementMode Enum"))
  (set `CharacterMovementComponent.MaxAcceleration` (`self.CharacterMovement`) (select `bool` On :`false` (`self.Push`) :`true` 500.0))
  (set `CharacterMovementComponent.RotationRate` (`self.CharacterMovement`) (`KismetMathLibrary.MakeRotator` 0.0 0.0 (select `bool` On :`false` (`self.Turn`) :`true` 170.0))))

(event `ClimbOut`
  (bind place (`self.K2_GetActorLocation`))
  (bind ahead (+ place (* (`self.GetActorForwardVector`) 110.0)))
  ; A ball 50 wide comes down from 170 above the surface to 40 below it and touches the highest ground ahead, not just a point on the slope
  (bind (edge solid) (`KismetSystemLibrary.SphereTraceSingle` (`KismetMathLibrary.MakeVector` (.x ahead) (.y ahead) (+ (`self.WaterLevel`) 220.0)) (`KismetMathLibrary.MakeVector` (.x ahead) (.y ahead) (+ (`self.WaterLevel`) 10.0)) 50.0 "TraceTypeQuery1" false _ "None" true))
  (bind parts (`GameplayStatics.BreakHitResult` edge))
  (if (and solid (> (`.Distance` parts) 1.0))
    (if (not (`SceneComponent.IsSimulatingPhysics` :`self` (`.HitComponent` parts)))
      (bind height (+ (- (.z (`.ImpactPoint` parts)) (.z place)) 125.0))
      (`self.Swim` false)
      (`self.LaunchCharacter` (+ (* (`self.GetActorForwardVector`) 260.0) (`KismetMathLibrary.MakeVector` 0.0 0.0 (`KismetMathLibrary.Sqrt` (* (`KismetMathLibrary.FMax` height 0.0) 1960.0)))) true true)
      (set `self.ClimbLeft` 1.0))))

(event `EnhancedInput|/Game/Input/Actions/IA_Jump`
  (:`Started`
    (if (or (`self.Swimming`) (> (- (`self.WaterLevel`) (.z (`self.K2_GetActorLocation`))) -20.0))
      (`self.ClimbOut`)
      (else
        (`self.Jump` :!label _label))))
  (:`Completed`
    (`self.StopJumping` :!label _label_2)))

(event `self.ReceiveTick`
  (params (DeltaSeconds))
  (bind here (`self.K2_GetActorLocation`))
  (set `self.WaterLevel` -1000000.0)
  (for body (`self.GetOverlappingActors` "/Script/Water.WaterBody")
    (bind water (cast `WaterBody` body))
    (bind (surface normal flow depth found) (`WaterBodyComponent.GetWaterSurfaceInfoAtLocation` (`WaterBody.GetWaterBodyComponent` water) here false))
    (if (and found (> (.z surface) (`self.WaterLevel`)))
      (set `self.WaterLevel` (.z surface))
      (bind (river flows) (cast `WaterBodyRiver` water :!pure true))
      (set `self.WaterFlow` (* flow (select `bool` flows :`false` 0.0 :`true` 1.0)))))
  (bind speed (`MovementComponent.Velocity` (`self.CharacterMovement`)))
  (set `self.RippleWait` (- (`self.RippleWait`) DeltaSeconds))
  (if (and (< (`self.RippleWait`) 0.0) (> (- (`self.WaterLevel`) (.z here)) -80.0) (or (`self.Swimming`) (> (`KismetMathLibrary.VSizeXY` speed) 60.0)))
    (set `self.RippleWait` (select `bool` (> (`KismetMathLibrary.VSizeXY` speed) 100.0) :`false` 0.9 :`true` 0.36))
    (bind front (+ here (* (`self.GetActorForwardVector`) (select `bool` (and (`self.Swimming`) (> (`KismetMathLibrary.VSizeXY` speed) 100.0)) :`false` 0.0 :`true` 45.0))))
    (`|SpawnActorFromClass` "/Game/Swim/Ripple.Ripple_C" (`KismetMathLibrary.MakeTransform` (`KismetMathLibrary.MakeVector` (.x front) (.y front) (+ (`self.WaterLevel`) 3.0)) (`KismetMathLibrary.MakeRotator` 0.0 0.0 0.0) (0.7 0.7 1)) "AlwaysSpawn"))
  (if (`self.Swimming`)
    (bind (hit ground) (`KismetSystemLibrary.LineTraceSingle` here (- here (0 0 500)) "TraceTypeQuery1" false _ "None" true))
    (bind under (`GameplayStatics.BreakHitResult` hit))
    (bind rise (- (- (`self.WaterLevel`) 41.0) (.z here)))
    ; The round foot of the figure (42 wide, 96 below the middle) touches a slope a little earlier than flat ground
    (bind steep (.z (`.ImpactNormal` under)))
    (bind stands (and ground (> steep 0.7) (< (+ rise 41.0 (`.Distance` under)) 146.0) (< (`.Distance` under) (+ 60.0 (/ 42.0 (`KismetMathLibrary.FMax` steep 0.7))))))
    (if (or (> rise 100000.0) (< rise -60.0) stands)
      (`self.Swim` false)
      (else
        ; Pushing against a steep bank must not lift the figure out of the water
        (`MovementComponent.SetPlaneConstraintNormal` :`self` (`self.CharacterMovement`) :`PlaneNormal` (0 0 1))
        (`MovementComponent.SetPlaneConstraintEnabled` :`self` (`self.CharacterMovement`) :`bEnabled` (and (< rise 10.0) (> (.z speed) -20.0)))
        ; A dive slows down first, then the figure is lifted by a share of what is missing, so it floats at the same height at any picture rate
        (set `MovementComponent.Velocity` (`self.CharacterMovement`) (`KismetMathLibrary.MakeVector` (.x speed) (.y speed) (`KismetMathLibrary.FInterpTo` (.z speed) 0.0 DeltaSeconds 4.0)))
        (`self.K2_AddActorWorldOffset` (`KismetMathLibrary.MakeVector` 0.0 0.0 (`KismetMathLibrary.FClamp` (`KismetMathLibrary.FInterpTo` 0.0 rise DeltaSeconds 3.0) (* DeltaSeconds -120.0) (* DeltaSeconds 160.0))) true false)
        (`self.K2_AddActorWorldOffset` (* (`KismetMathLibrary.ClampVectorSize` (`self.WaterFlow`) 0.0 150.0) DeltaSeconds) true false)))
    (elif (and (> (- (`self.WaterLevel`) (.z here)) 57.0) (< (.z speed) 50.0))
      (`self.Swim` true)
      (else
        ; The slope of a bank takes the forward speed away, so the climb keeps pulling forward until the figure stands
        (set `self.ClimbLeft` (select `bool` (`NavMovementComponent.IsFalling` (`self.CharacterMovement`)) :`false` 0.0 :`true` (- (`self.ClimbLeft`) DeltaSeconds)))
        (if (> (`self.ClimbLeft`) 0.0)
          (set `MovementComponent.Velocity` (`self.CharacterMovement`) (+ (* (`self.GetActorForwardVector`) 260.0) (`KismetMathLibrary.MakeVector` 0.0 0.0 (.z speed)))))
        ; Water up to the chest slows the walk
        (set `CharacterMovementComponent.MaxWalkSpeed` (`self.CharacterMovement`) (`KismetMathLibrary.MapRangeClamped` (- (`self.WaterLevel`) (.z here)) -70.0 50.0 (`self.Fast`) (* (`self.Fast`) 0.36)))))))
'''


# A ring grows from 0.7 to 4 m in three seconds and fades meanwhile
RING = '''
(event `self.ReceiveBeginPlay`
  (`self.SetActorEnableCollision` false))

(event `self.ReceiveTick`
  (params (DeltaSeconds))
  (bind age (/ (`self.GetGameTimeSinceCreation`) 3.0))
  (bind wide (+ 0.7 (* 3.3 (`KismetMathLibrary.MultiplyMultiply_FloatFloat` age 0.75))))
  (`self.SetActorScale3D` (`KismetMathLibrary.MakeVector` wide wide 1.0))
  (`PrimitiveComponent.SetCustomPrimitiveDataFloat` :`self` (`self.StaticMeshComponent`) :`DataIndex` 0 :`Value` age)
  (`PrimitiveComponent.SetCustomPrimitiveDataFloat` :`self` (`self.StaticMeshComponent`) :`DataIndex` 1 :`Value` (* (+ (.x (`self.K2_GetActorLocation`)) (* (.y (`self.K2_GetActorLocation`)) 1.7)) 0.0137)))
'''

STATE = ("(set `self.IsFalling` (`NavMovementComponent.IsFalling` (`self.MovementComponent`)))",
         "(set `self.IsFalling` (`NavMovementComponent.IsFalling` (`self.MovementComponent`)))\n"
         "          (set `self.Swimming` (`NavMovementComponent.IsFlying` (`self.MovementComponent`)))")
STROKES = ("(bind Root_0 (`Root` :`Result` ControlRig_0))", """(bind Tread (`SequencePlayer` :`Sequence` /Game/Swim/Tread.Tread))
  (bind Crawl (`SequencePlayer` :`Sequence` /Game/Swim/Crawl.Crawl))
  (bind Stroke (`BlendListByBool` :`bActiveValue` (`self.ShouldMove`) :`BlendPose_0` Crawl :`BlendPose_1` Tread :`BlendTime` [0.45 0.6] :`BlendType` HermiteCubic))
  (bind Wet (`BlendListByBool` :`bActiveValue` (`self.Swimming`) :`BlendPose_0` Stroke :`BlendPose_1` ControlRig_0 :`BlendTime` [0.35 0.3] :`BlendType` HermiteCubic))
  (bind Root_0 (`Root` :`Result` Wet))""")


def tool(name, **given):
    return json.loads(use(name, **given)[0])["returnValue"]


def change(kind, path, old, new, sign):
    """Replaces one piece of a blueprint, unless it is already there."""
    now = tool(kind + "Read", assetPath=path)
    if sign in now["dsl"]:
        return "already there"
    done = tool(kind + "Edit", assetPath=path, edits=[{"oldString": old, "newString": new}], revision=now["revision"])
    return done.get("warnings") or "written"


not_playing()
print(script(VARIABLES))
print(tool(BLUEPRINT + "Write", assetPath="/Game/Swim/Ripple", dsl=RING)["revision"])
print(tool(BLUEPRINT + "Write", assetPath=FIGURE, dsl=LOGIC)["revision"])
print("state:", change(BLUEPRINT, MOVES, *STATE, "self.Swimming"))
print("strokes:", change(ANIMATION, MOVES, *STROKES, "Swim/Crawl"))
print(script(SAVE))
