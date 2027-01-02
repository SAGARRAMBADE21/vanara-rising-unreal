"""The battle, step 5: the war-mode princess as the player. Runs from outside, after battle/stubs.py: python battle/princess.py

Left mouse button: sword, three strokes in a row (click again in time). Right: bow (hold to aim, let go to shoot). Q: the crescent blade flies out
and comes back. Shift: dash, nothing hurts her meanwhile. W A S D, mouse, Space as in the game.
Writes BP_Princess, ABP_War, BP_Arrow, BP_Crescent, BP_Ring. How the weapons lie in her hands comes from Saved/warrior/held.json, the times
of the light trails from Saved/warrior/trails.json. All waiting is counted in the tick."""
import json

import numpy as np

from foes import FOE, HER, MODE, V
from make import ANIM, HOME, SOUNDS, effect, inside, not_playing, play, script, sound, write
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
HELD, ARMS, TRAILS = (json.loads((HERE / f"Saved/warrior/{n}.json").read_text()) for n in ("held", "arms", "trails"))
WAR = HOME + "/War"
move = lambda name: f"{WAR}/{name}.{name}"
MESH = "(`self.Mesh`)"
# movement, seconds, when the blade lands, damage, reach, how wide (cosine), push, step forward, when the next stroke may begin
STROKES = [("SlashA", .90, .33, 16.0, 235.0, .05, 260.0, 330.0, .50), ("SlashB", .867, .31, 16.0, 235.0, -.05, 260.0, 330.0, .50), ("SlashC", 1.133, .50, 30.0, 260.0, .30, 560.0, 480.0, .80)]
QUICK = 1.12                                                                     # how much faster than computed she strikes

THINGS = '(`|MakeArray` "ObjectTypeQuery1" "ObjectTypeQuery2" "ObjectTypeQuery3" :!type "EObjectTypeQuery Enum")'          # land and rocks, loose things, figures
pick = lambda k: "(select `int` (`self.Combo`) " + " ".join(f":`{i}` {s[k] if k not in (1, 2, 8) else s[k] / QUICK:.3f}" for i, s in enumerate(STROKES)) + ")"
HERE = "(`self.K2_GetActorLocation`)"
SPIN = '(`GameplayStatics.SpawnSoundAttached` "/Game/Battle/Sounds/blade_spin.blade_spin" (`self.K2_GetRootComponent`) "None" (0 0 0) (struct) "KeepRelativeOffset" true 0.9 1.0 0.0 "/Game/Battle/Sounds/Near.Near" null true)' if SOUNDS else "_"
slash = "(switch `int` (`self.Combo`) " + " ".join(f"(:`{i}` {play(MESH, move(s[0]), QUICK, 1, .07, .2)} (`StaticMeshComponent.SetStaticMesh` (`self.Trail`) \"%trail_{s[0]}%\") (set `self.TrailFrom` {TRAILS[s[0]]['start'] / QUICK:.3f}) (set `self.TrailLong` {(TRAILS[s[0]]['end'] - TRAILS[s[0]]['start']) / QUICK:.3f}))" for i, s in enumerate(STROKES)) + ")"
key = lambda name, down, up=None: f"(event `Key|{name}` (:`Pressed` {down})" + (f" (:`Released` {up})" if up else "") + ")"
foes = f'(`GameplayStatics.GetAllActorsOfClass` "{FOE}.BP_Foe_C")'

LOGIC = f'''
(event `self.ReceiveBeginPlay`
  (set `self.Health` 100.0)
  (set `self.Pace` 1.0)                                          ; slow motion for check/battle.py
  (`SceneComponent.SetVisibility` (`self.Bow`) false true)
  (`SceneComponent.SetVisibility` (`self.Crescent`) false true)
  (`SceneComponent.SetVisibility` (`self.Trail`) false false)
  (bind eyes (`GameplayStatics.GetPlayerCameraManager` 0))
  (`PlayerCameraManager.SetManualCameraFade` eyes 1.0 (struct :`A` 1.0) false)
  (`KismetSystemLibrary.ExecuteConsoleCommand` "grass.MaxCreatePerFrame 64")
  (`KismetSystemLibrary.Delay` 3.0)
  (`KismetSystemLibrary.ExecuteConsoleCommand` "grass.MaxCreatePerFrame 4")
  (`PlayerCameraManager.StartCameraFade` eyes 1.0 0.0 1.5 (struct :`A` 1.0) false false))


(event `EnhancedInput|/Game/Input/Actions/IA_Move`
  (params (ActionValue :type "Vector2D Structure") (ElapsedSeconds :type "Float (double-precision)") (TriggeredSeconds :type "Float (double-precision)") (InputAction :type "InputAction Object Reference" :default "/Game/Input/Actions/IA_Move.IA_Move"))
  (:`Triggered`
    (bind (across along) (`{V}BreakVector2D` ActionValue))
    (bind face (`{V}MakeRotator` 0.0 0.0 (.yaw (`self.GetControlRotation`))))
    (bind want (+ (* (`{V}GetRightVector` face) across) (* (`{V}GetForwardVector` face) along)))
    (set `self.Way` want)
    (set `self.Wait` 0.12)
    (if (and (not (`self.Dead`)) (or (<= (`self.Busy`) 0.0) (`self.Bowing`)))
      (`self.AddMovementInput` want (select `bool` (`self.Bowing`) :`true` 0.35 :`false` 1.0) false))))

(event `EnhancedInput|/Game/Input/Actions/IA_Look`
  (params (ActionValue :type "Vector2D Structure") (ElapsedSeconds :type "Float (double-precision)") (TriggeredSeconds :type "Float (double-precision)") (InputAction :type "InputAction Object Reference" :default "/Game/Input/Actions/IA_Look.IA_Look"))
  (:`Triggered`
    (bind (across along) (`{V}BreakVector2D` ActionValue))
    (`self.AddControllerYawInput` across)
    (`self.AddControllerPitchInput` along)))

(event `EnhancedInput|/Game/Input/Actions/IA_MouseLook`
  (params (ActionValue :type "Vector2D Structure") (ElapsedSeconds :type "Float (double-precision)") (TriggeredSeconds :type "Float (double-precision)") (InputAction :type "InputAction Object Reference" :default "/Game/Input/Actions/IA_MouseLook.IA_MouseLook"))
  (:`Triggered`
    (bind (across along) (`{V}BreakVector2D` ActionValue))
    (`self.AddControllerYawInput` across)
    (`self.AddControllerPitchInput` along)))

(event `EnhancedInput|/Game/Input/Actions/IA_Jump`
  (params (ActionValue :type Boolean) (ElapsedSeconds :type "Float (double-precision)") (TriggeredSeconds :type "Float (double-precision)") (InputAction :type "InputAction Object Reference" :default "/Game/Input/Actions/IA_Jump.IA_Jump"))
  (:`Started`
    (if (and (not (`self.Dead`)) (<= (`self.Busy`) 0.0))
      (`self.Jump`)))
  (:`Completed`
    (`self.StopJumping`)))

{key("LeftMouseButton", "(if (<= (`self.Busy`) 0.0) (set `self.Combo` 0)) (`self.Slash`)")}
{key("RightMouseButton", "(`self.Shoot`)", "(set `self.Loose` true)")}
{key("Q", "(`self.Throw`)")}
{key("LeftShift", "(`self.Dash`)")}

(event `self.ReceiveTick`
  (params (DeltaSeconds))
  (set `self.Busy` (`{V}FMax` (- (`self.Busy`) DeltaSeconds) 0.0))
  (set `self.Safe` (`{V}FMax` (- (`self.Safe`) DeltaSeconds) 0.0))
  (set `self.Wait` (`{V}FMax` (- (`self.Wait`) DeltaSeconds) 0.0))
  (set `self.Blade` (`{V}FMax` (- (`self.Blade`) DeltaSeconds) 0.0))
  (if (> (`self.StrikeIn`) 0.0)
    (set `self.StrikeIn` (- (`self.StrikeIn`) DeltaSeconds))
    (if (<= (`self.StrikeIn`) 0.0)
      (set `self.StrikeIn` 0.0)
      (switch `int` (`self.Kind`)
        (:`0` (`self.Cut`))
        (:`1` _)
        (:`2`
          (set `self.BladeOut` true)
          (`SceneComponent.SetVisibility` (`self.Crescent`) false true)
          (bind hand (`SceneComponent.GetSocketLocation` {MESH} "hand_l"))
          (`|SpawnActorFromClass` "{HOME}/BP_Crescent.BP_Crescent_C" (`{V}MakeTransform` hand (`{V}Conv_VectorToRotator` (- (`self.Aimed`) hand)) (1 1 1)) "AlwaysSpawn")))))
  ; a click during a stroke is remembered and becomes the next one
  (if (and (`self.Next`) (not (`self.Dead`)) (== (`self.Kind`) 0) (< (`self.Busy`) (- {pick(1)} {pick(8)})))
    (set `self.Next` false)
    (if (> (`self.Busy`) 0.0)
      (set `self.Combo` (mod (+ (`self.Combo`) 1) 3))
      (else
        (set `self.Combo` 0)))
    (set `self.Busy` 0.0)
    (`self.Slash`))
  (if (> (`self.Dashing`) 0.0)
    (set `self.Dashing` (- (`self.Dashing`) DeltaSeconds))
    (set `MovementComponent.Velocity` (`self.CharacterMovement`) (+ (* (`self.Way`) 1150.0) (`{V}MakeVector` 0.0 0.0 (.z (`self.GetVelocity`))))))
  (`self.Arms` DeltaSeconds)
  (`self.Trails` DeltaSeconds)
  ; her steps in the grass: one for every metre and a half
  (if (not (or (`self.Dead`) (`NavMovementComponent.IsFalling` (`self.CharacterMovement`))))
    (set `self.Stride` (+ (`self.Stride`) (* (`{V}VSizeXY` (`self.GetVelocity`)) DeltaSeconds)))
    (if (> (`self.Stride`) 150.0)
      (set `self.Stride` 0.0)
      {sound("step", HERE, .32, (.86, 1.14))}))
  (if (> (`self.Flash`) 0.0)
    (set `self.Flash` (`{V}FMax` (- (`self.Flash`) (* DeltaSeconds 5.0)) 0.0))
    (`MeshComponent.SetVectorParameterValueOnMaterials` {MESH} "Flash" (* (1 0.10 0.05) (* (`self.Flash`) 0.4))))
  ; the picture shakes after a blow and comes to rest
  (set `self.Shaking` (`{V}FMax` (- (`self.Shaking`) (* DeltaSeconds (+ 14.0 (* (`self.Shaking`) 5.0)))) 0.0))
  (set `SpringArmComponent.SocketOffset` (`self.CameraBoom`) (+ (`{V}VInterpTo` (`SpringArmComponent.SocketOffset` (`self.CameraBoom`)) (select `bool` (`self.Bowing`) :`true` (0 78 62) :`false` (0 40 92)) DeltaSeconds 9.0) (* (`{V}RandomUnitVector`) (`self.Shaking`))))
  (set `SpringArmComponent.TargetArmLength` (`self.CameraBoom`) (`{V}FInterpTo` (`SpringArmComponent.TargetArmLength` (`self.CameraBoom`)) (select `bool` (`self.Bowing`) :`true` 235.0 :`false` 500.0) DeltaSeconds 7.0))
  ; time nearly stands still for a moment when a blow lands
  (if (and (> (`self.StopUntil`) 0.0) (> (`GameplayStatics.GetRealTimeSeconds`) (`self.StopUntil`)))
    (set `self.StopUntil` 0.0)
    (`GameplayStatics.SetGlobalTimeDilation` (`self.Pace`))))

(event `Turn To Foe`
  (params (Range :type "Float (double-precision)"))
  (set `self.Locked` null)
  (set `self.TrailAt` -1.0)
  (bind want (select `bool` (> (`self.Wait`) 0.0) :`true` (`{V}Vector_Normal2D` (`self.Way`)) :`false` (`self.GetActorForwardVector`)))
  (for one {foes}
    (bind foe (cast `{FOE}` one :!pure true))
    (bind way (- (`Actor.K2_GetActorLocation` one) (`self.K2_GetActorLocation`)))
    (bind far (`{V}VSizeXY` way))
    (if (and (< far Range) (not (`{FOE}.Dead` foe)) (> (`{V}Dot_VectorVector` (`{V}Vector_Normal2D` way) want) -0.2))
      (if (or (not (`KismetSystemLibrary.IsValid` (`self.Locked`))) (< far (`self.GetHorizontalDistanceTo` (`self.Locked`))))
        (set `self.Locked` one))))
  (if (`KismetSystemLibrary.IsValid` (`self.Locked`))
    (bind to (- (`Actor.K2_GetActorLocation` (`self.Locked`)) (`self.K2_GetActorLocation`)))
    (`self.K2_SetActorRotation` (`{V}MakeRotator` 0.0 0.0 (.yaw (`{V}Conv_VectorToRotator` to))) false)
    (elif (> (`self.Wait`) 0.0)
      (`self.K2_SetActorRotation` (`{V}MakeRotator` 0.0 0.0 (.yaw (`{V}Conv_VectorToRotator` (`self.Way`)))) false))))

(event `Slash`
  (if (not (or (`self.Dead`) (`self.Bowing`)))
    (if (> (`self.Busy`) 0.0)
      (if (== (`self.Kind`) 0)
        (set `self.Next` true))
      (elif (not (`NavMovementComponent.IsFalling` (`self.CharacterMovement`)))
        (`self.Turn To Foe` 420.0)
        (set `self.Kind` 0)
        (set `self.Busy` {pick(1)})
        (set `self.StrikeIn` {pick(2)})
        (set `self.TrailAt` 0.0)
        {slash}
        (if (== (`self.Combo`) 2)
          {sound("swing_heavy", HERE, .95, (.95, 1.03))}
          (else
            {sound("swing", HERE, .8, (.88, 1.02))}))
        (`self.LaunchCharacter` (* (`self.GetActorForwardVector`) {pick(7)}) true false)))))

; the blade lands: everybody in front of her within reach
(event `Cut`
  (bind here (`self.K2_GetActorLocation`))
  (for one {foes}
    (bind foe (cast `{FOE}` one :!pure true))
    (bind way (- (`Actor.K2_GetActorLocation` one) here))
    (bind wide (select `bool` (`{FOE}.Boss` foe) :`true` 75.0 :`false` 0.0))
    (if (and (not (`{FOE}.Dead` foe)) (< (`{V}VSizeXY` way) (+ {pick(4)} wide)) (> (`{V}Dot_VectorVector` (`{V}Vector_Normal2D` way) (`self.GetActorForwardVector`)) {pick(5)}))
      (`{FOE}.Hurt` foe {pick(3)} here {pick(6)})
      (`self.Landed` (+ (- (`Actor.K2_GetActorLocation` one) (* (`{V}Vector_Normal2D` way) (+ 34.0 wide))) (`{V}MakeVector` 0.0 0.0 (`{V}RandomFloatInRange` 5.0 45.0))) {pick(3)})))
  (if (== (`self.Combo`) 2)
    (`self.Shake` 5.0)
    {effect("Step", "(+ here (+ (* (`self.GetActorForwardVector`) 130.0) (0 0 -86)))")}))

(event `Landed`
  (params (Place :type "Vector Structure") (Much :type "Float (double-precision)"))
  {effect("Hit", "Place", "(`self.K2_GetActorRotation`)")}
  (if (> Much 20.0)
    {sound("hit_heavy", "Place", 1.0, (.93, 1.05))}
    (else
      {sound("hit", "Place", .9, (.90, 1.12))}))
  {effect("Bone", "Place")}
  (`self.Shake` (* Much 0.24))
  (`GameplayStatics.SetGlobalTimeDilation` (* (`self.Pace`) 0.06))
  (set `self.StopUntil` (+ (`GameplayStatics.GetRealTimeSeconds`) (select `bool` (> Much 20.0) :`true` 0.11 :`false` 0.055))))

(event `Shake`
  (params (Much :type "Float (double-precision)"))
  (set `self.Shaking` (`{V}FMax` (`self.Shaking`) Much)))

(event `Shoot`
  (if (not (or (`self.Dead`) (> (`self.Busy`) 0.0) (`NavMovementComponent.IsFalling` (`self.CharacterMovement`))))
    (set `self.Kind` 1)
    (set `self.Bowing` true)
    (set `self.Loose` false)
    (set `self.Drawn` 0.0)
    (set `self.Busy` 9.0)
    (`SceneComponent.SetVisibility` (`self.Bow`) true true)
    (`SceneComponent.SetVisibility` (`self.Sword`) false true)
    {sound("bow_draw", HERE, .75, (.95, 1.05))}
    {play(MESH, move("Shoot"), 1.0, 1, .12, .2)}))

(event `Let Fly`
  (bind eyes (`GameplayStatics.GetPlayerCameraManager` 0))
  (bind from (+ (`SceneComponent.GetSocketLocation` {MESH} "hand_l") (* (`self.GetActorForwardVector`) 12.0)))
  (`|SpawnActorFromClass` "{HOME}/BP_Arrow.BP_Arrow_C" (`{V}MakeTransform` from (`{V}Conv_VectorToRotator` (- (`self.Aimed`) from)) (1 1 1)) "AlwaysSpawn")
  {sound("bow_release", "from", .95, (.96, 1.05))}
  (`self.Shake` 1.5))

(event `Throw`
  (if (not (or (`self.Dead`) (> (`self.Busy`) 0.0) (`self.BladeOut`)))
    (`self.Turn To Foe` 1400.0)
    (set `self.Kind` 2)
    (set `self.Busy` 0.72)
    (set `self.StrikeIn` 0.32)
    (`SceneComponent.SetVisibility` (`self.Crescent`) true true)
    (if (`KismetSystemLibrary.IsValid` (`self.Locked`))
      (set `self.Aimed` (`Actor.K2_GetActorLocation` (`self.Locked`)))
      (else
        (set `self.Aimed` (+ (`self.K2_GetActorLocation`) (* (`self.GetActorForwardVector`) 1200.0)))))
    {sound("blade_throw", HERE, .9, (.97, 1.04))}
    {play(MESH, move("Throw"), 1.1, 1, .08, .2)}))

(event `Dash`
  (if (not (or (`self.Dead`) (> (`self.Dashing`) 0.0) (and (> (`self.Busy`) 0.0) (== (`self.Kind`) 3)) (`self.Bowing`)))
    (set `self.Way` (select `bool` (> (`self.Wait`) 0.0) :`true` (`{V}Vector_Normal2D` (`self.Way`)) :`false` (`self.GetActorForwardVector`)))
    (`self.K2_SetActorRotation` (`{V}MakeRotator` 0.0 0.0 (.yaw (`{V}Conv_VectorToRotator` (`self.Way`)))) false)
    (set `self.Kind` 3)
    (set `self.Next` false)
    (set `self.StrikeIn` 0.0)
    (set `self.Busy` 0.50)
    (set `self.Safe` 0.46)
    (set `self.Dashing` 0.26)
    {sound("dash", HERE, .8, (.94, 1.08))}
    {play(MESH, move("Dash"), 1.0, 1, .05, .18)}
    {effect("Step", "(+ (`self.K2_GetActorLocation`) (0 0 -86))")}))

(event `Hurt`
  (params (Amount :type "Float (double-precision)") (From :type "Vector Structure"))
  (if (not (or (`self.Dead`) (> (`self.Safe`) 0.0)))
    (bind away (`{V}Vector_Normal2D` (- (`self.K2_GetActorLocation`) From)))
    (set `self.Health` (`{V}FMax` (- (`self.Health`) Amount) 0.0))
    (set `self.Flash` 1.0)
    (set `self.Safe` 0.55)
    (`self.Shake` (* Amount 0.6))
    {effect("Bone", "(+ (`self.K2_GetActorLocation`) (0 0 30))")}
    {sound("her_hurt", HERE, 1.0, (.92, 1.08))}
    (`self.LaunchCharacter` (+ (* away (* Amount 24.0)) (0 0 60)) true true)
    (if (<= (`self.Health`) 0.0)
      (set `self.Dead` true)
      (set `self.Bowing` false)
      {sound("fell", None, .55, (1.0, 1.0))}
      (`AnimInstance.Montage_Stop` (`SkeletalMeshComponent.GetAnimInstance` {MESH}) 0.15 null)
      (else
        (if (and (> Amount 12.0) (not (`self.Bowing`)))
          (set `self.Kind` 3)
          (set `self.Next` false)
          (set `self.StrikeIn` 0.0)
          (set `self.Busy` 0.45)
          {play(MESH, move("Hurt"), 1.0, 1, .05, .18)})))))

; what she holds: bow or sword, the arrow on the string, and where the middle of the picture points
(event `Arms`
  (params (Step :type "Float (double-precision)"))
  (if (`self.Bowing`)
    (bind eyes (`GameplayStatics.GetPlayerCameraManager` 0))
    (bind from (`PlayerCameraManager.GetCameraLocation` eyes))
    (bind ahead (`{V}GetForwardVector` (`PlayerCameraManager.GetCameraRotation` eyes)))
    (bind begin (+ from (* ahead 260.0)))
    (bind (found hit) (`KismetSystemLibrary.LineTraceSingleForObjects` begin (+ from (* ahead 9000.0)) {THINGS} false (`|MakeArray` self :!type "Actor Object Reference") "None" true))
    (bind (_a _b _c _d _e spot) (`GameplayStatics.BreakHitResult` found))
    (set `self.Aimed` (select `bool` hit :`true` spot :`false` (+ from (* ahead 9000.0))))
    (`self.K2_SetActorRotation` (`{V}RLerp` (`self.K2_GetActorRotation`) (`{V}MakeRotator` 0.0 0.0 (.yaw (`{V}Conv_VectorToRotator` (- (`self.Aimed`) (`self.K2_GetActorLocation`))))) (`{V}FMin` (* Step 14.0) 1.0) true) false)
    (set `self.Drawn` (+ (`self.Drawn`) Step))
    ; she holds the string as long as the button is down
    (if (and (> (`self.Drawn`) 0.64) (< (`self.Drawn`) 50.0))
      (`AnimInstance.Montage_Pause` (`SkeletalMeshComponent.GetAnimInstance` {MESH}) null)
      (if (`self.Loose`)
        (`AnimInstance.Montage_Resume` (`SkeletalMeshComponent.GetAnimInstance` {MESH}) null)
        (`self.Let Fly`)
        (set `self.Drawn` 100.0)))
    (if (> (`self.Drawn`) 100.52)
      (set `self.Bowing` false)
      (set `self.Busy` 0.0)
      (`SceneComponent.SetVisibility` (`self.Bow`) false true)
      (`SceneComponent.SetVisibility` (`self.Sword`) true true)))
  (`SceneComponent.SetVisibility` (`self.Nocked`) (and (`self.Bowing`) (> (`self.Drawn`) 0.16) (< (`self.Drawn`) 50.0)) false)
  (`self.String`))

; the string runs from both ends of the bow to her fingers, and straight when she has let go
(event `String`
  (`SceneComponent.SetVisibility` (`self.StringA`) (`self.Bowing`) false)
  (`SceneComponent.SetVisibility` (`self.StringB`) (`self.Bowing`) false)
  (if (`self.Bowing`)
    (bind bow (`SceneComponent.K2_GetComponentToWorld` (`self.Bow`)))
    (bind top (`{V}TransformLocation` bow %top%))
    (bind low (`{V}TransformLocation` bow %low%))
    (bind held (and (> (`self.Drawn`) 0.16) (< (`self.Drawn`) 50.0)))
    (bind nock (select `bool` held :`true` (`SceneComponent.GetSocketLocation` {MESH} "index_02_r") :`false` (* (+ top low) 0.5)))
    (`SceneComponent.K2_SetWorldTransform` (`self.StringA`) (`{V}MakeTransform` (* (+ top nock) 0.5) (`{V}MakeRotFromZ` (- top nock)) (`{V}MakeVector` 0.006 0.006 (/ (`{V}VSize` (- top nock)) 100.0))) false true)
    (`SceneComponent.K2_SetWorldTransform` (`self.StringB`) (`{V}MakeTransform` (* (+ low nock) 0.5) (`{V}MakeRotFromZ` (- low nock)) (`{V}MakeVector` 0.006 0.006 (/ (`{V}VSize` (- low nock)) 100.0))) false true)
    (bind grip (`{V}TransformLocation` bow (0 0 3)))
    (`SceneComponent.K2_SetWorldTransform` (`self.Nocked`) (`{V}MakeTransform` (+ nock (* (`{V}Normal` (- grip nock)) 78.0)) (`{V}MakeRotFromZ` (- grip nock)) (1 1 1)) false true)))

(event `Trails`
  (params (Step :type "Float (double-precision)"))
  (if (>= (`self.TrailAt`) 0.0)
    (set `self.TrailAt` (+ (`self.TrailAt`) Step))
    (bind part (/ (- (`self.TrailAt`) (`self.TrailFrom`)) (`{V}FMax` (`self.TrailLong`) 0.01)))
    (`SceneComponent.SetVisibility` (`self.Trail`) (and (> part 0.0) (< part 1.6)) false)
    (`MeshComponent.SetScalarParameterValueOnMaterials` (`self.Trail`) "Now" part)
    (if (> part 1.6)
      (set `self.TrailAt` -1.0))
    (else
      (`SceneComponent.SetVisibility` (`self.Trail`) false false))))
'''

WALKS = f'''
(event `self.BlueprintUpdateAnimation`
  (params (DeltaTimeX))
  (bind her (cast `{HER}` (`self.GetOwningActor`)))
  (bind quick (`Actor.GetVelocity` her))
  (set `self.Dead` (`{HER}.Dead` her))
  (set `self.Rise` (.z quick))
  (set `self.Falling` (`NavMovementComponent.IsFalling` (`{HER}.CharacterMovement` her)))
  (set `self.Speed` (`{V}FInterpTo` (`self.Speed`) (`{V}VSizeXY` quick) DeltaTimeX 11.0)))
'''
GRAPH = f'''
(animgraph `AnimGraph`
  (bind Moves (`StateMachine` :`Machine` `Moves`))
  (bind Acts (`Slot` :`Source` Moves))
  (bind Falls (`SequencePlayer` :`Sequence` {move("Death")} :`bLoopAnimation` false))
  (bind Whole (`BlendListByBool` :`BlendPose_0` Falls :`BlendPose_1` Acts :`bActiveValue` (`self.Dead`) :`BlendTime` [0.2 0.2]))
  (bind Root_0 (`Root` :`Result` Whole)))

(statemachine `Moves`
  (entry `Stand`)
  (state `Stand`
    (bind A (`SequencePlayer` :`Sequence` {move("Stance")}))
    (bind R (`StateResult` :`Result` A)))
  (state `Walk`
    (bind A (`SequencePlayer` :`Sequence` {move("Walk")} :`PlayRate` (`{V}FClamp` (/ (`self.Speed`) 200.0) 0.5 1.5)))
    (bind R (`StateResult` :`Result` A)))
  (state `Run`
    (bind A (`SequencePlayer` :`Sequence` {move("Run")} :`PlayRate` (`{V}FClamp` (/ (`self.Speed`) 500.0) 0.6 1.25)))
    (bind R (`StateResult` :`Result` A)))
  (state `Jump` :`bAlwaysResetOnEntry` true
    (bind A (`SequencePlayer` :`Sequence` {move("Jump")} :`StartPosition` 0.08 :`bLoopAnimation` false))
    (bind R (`StateResult` :`Result` A)))
  (state `Fall`
    (bind A (`SequencePlayer` :`Sequence` {move("Fall")}))
    (bind R (`StateResult` :`Result` A)))
  (transition `Stand` `Walk` :`CrossfadeDuration` 0.15 :`BlendMode` Cubic (rule (> (`self.Speed`) 25.0)))
  (transition `Walk` `Stand` :`CrossfadeDuration` 0.22 :`BlendMode` Cubic (rule (< (`self.Speed`) 20.0)))
  (transition `Walk` `Run` :`CrossfadeDuration` 0.18 :`BlendMode` Cubic (rule (> (`self.Speed`) 290.0)))
  (transition `Run` `Walk` :`CrossfadeDuration` 0.2 :`BlendMode` Cubic (rule (< (`self.Speed`) 260.0)))
  (transition `Stand` `Jump` :`CrossfadeDuration` 0.1 :`BlendMode` Cubic (rule (and (`self.Falling`) (> (`self.Rise`) 250.0))))
  (transition `Walk` `Jump` :`CrossfadeDuration` 0.1 :`BlendMode` Cubic (rule (and (`self.Falling`) (> (`self.Rise`) 250.0))))
  (transition `Run` `Jump` :`CrossfadeDuration` 0.1 :`BlendMode` Cubic (rule (and (`self.Falling`) (> (`self.Rise`) 250.0))))
  (transition `Stand` `Fall` :`CrossfadeDuration` 0.3 :`BlendMode` Cubic (rule (and (`self.Falling`) (< (`self.Rise`) -260.0))))
  (transition `Run` `Fall` :`CrossfadeDuration` 0.3 :`BlendMode` Cubic (rule (and (`self.Falling`) (< (`self.Rise`) -260.0))))
  (transition `Jump` `Fall` :`CrossfadeDuration` 0.3 :`BlendMode` Cubic (rule (< (`self.Rise`) -60.0)))
  (transition `Jump` `Stand` :`CrossfadeDuration` 0.15 :`BlendMode` Cubic (rule (not (`self.Falling`))))
  (transition `Fall` `Stand` :`CrossfadeDuration` 0.18 :`BlendMode` Cubic (rule (not (`self.Falling`)))))
'''

ARROW = f'''
(event `self.ReceiveBeginPlay`
  (set `self.Speed` (* (`self.GetActorForwardVector`) 5200.0)))

(event `self.ReceiveTick`
  (params (DeltaSeconds))
  (set `self.Age` (+ (`self.Age`) DeltaSeconds))
  (if (> (`self.Age`) (select `bool` (`self.Stuck`) :`true` 6.0 :`false` 4.0))
    (`self.K2_DestroyActor`)
    (elif (not (`self.Stuck`))
      (set `self.Speed` (+ (`self.Speed`) (`{V}MakeVector` 0.0 0.0 (* DeltaSeconds -420.0))))
      (bind here (`self.K2_GetActorLocation`))
      (bind there (+ here (* (`self.Speed`) DeltaSeconds)))
      (bind (found hit) (`KismetSystemLibrary.SphereTraceSingleForObjects` here there 9.0 {THINGS} false (`|MakeArray` (`GameplayStatics.GetPlayerCharacter` 0) :!type "Actor Object Reference") "None" true))
      (if hit
        (bind (_a _b _c _d _e spot _g _h _i who) (`GameplayStatics.BreakHitResult` found))
        (bind foe (cast `{FOE}` who :!pure true))
        (`self.K2_SetActorLocationAndRotation` (- spot (* (`{V}Normal` (`self.Speed`)) 8.0)) (`{V}Conv_VectorToRotator` (`self.Speed`)) false true)
        {effect("Blast", "spot")}
        {sound("arrow_hit", "spot", .9, (.95, 1.08))}
        (if (`KismetSystemLibrary.IsValid` foe)
          (`{FOE}.Hurt` foe 24.0 here 420.0)
          (bind her (cast `{HER}` (`GameplayStatics.GetPlayerCharacter` 0) :!pure true))
          (`{HER}.Landed` her spot 14.0)
          (`self.K2_DestroyActor`)
          (else
            (set `self.Stuck` true)
            (set `self.Age` 0.0)
            (`ActorComponent.Deactivate` (`self.Sparks`))
            (`SceneComponent.SetVisibility` (`self.Shine`) false false)))
        (else
          (`self.K2_SetActorLocationAndRotation` there (`{V}Conv_VectorToRotator` (`self.Speed`)) false true))))))
'''

CRESCENT = f'''
(event `self.ReceiveBeginPlay`
  (bind flat (`{V}Vector_Normal2D` (`self.GetActorForwardVector`)))
  (set `self.Speed` (* flat 1750.0))
  (`self.K2_SetActorRotation` (`{V}MakeRotator` 12.0 0.0 0.0) false)
  {SPIN})

(event `self.ReceiveTick`
  (params (DeltaSeconds))
  (bind her (cast `{HER}` (`GameplayStatics.GetPlayerCharacter` 0)))
  (bind here (`self.K2_GetActorLocation`))
  (set `self.Age` (+ (`self.Age`) DeltaSeconds))
  (set `self.Again` (- (`self.Again`) DeltaSeconds))
  (`self.K2_AddActorLocalRotation` (`{V}MakeRotator` 0.0 0.0 (* DeltaSeconds -1500.0)) false false)
  (bind home (- (+ (`Actor.K2_GetActorLocation` her) (0 0 30)) here))
  (if (> (`self.Age`) 0.62)
    (set `self.Back` true)
    (set `self.Speed` (`{V}VInterpTo` (`self.Speed`) (* (`{V}Normal` home) 2100.0) DeltaSeconds 7.0)))
  (`self.K2_SetActorLocation` (+ here (* (`self.Speed`) DeltaSeconds)) false false)
  (if (<= (`self.Again`) 0.0)
    (for one (`GameplayStatics.GetAllActorsOfClass` "{FOE}.BP_Foe_C")
      (bind foe (cast `{FOE}` one :!pure true))
      (bind way (- (`Actor.K2_GetActorLocation` one) here))
      (if (and (not (`{FOE}.Dead` foe)) (< (`{V}VSizeXY` way) (select `bool` (`{FOE}.Boss` foe) :`true` 165.0 :`false` 115.0)))
        (set `self.Again` 0.16)
        (`{FOE}.Hurt` foe 13.0 here 150.0)
        {sound("hit", "here", .8, (1.05, 1.25))}
        {effect("Hit", "(+ here (* way 0.4))")})))
  (if (and (`self.Back`) (or (< (`{V}VSize` home) 110.0) (> (`self.Age`) 3.5)))
    (set `{HER}.BladeOut` her false)
    {sound("blade_catch", "here", .7, (.97, 1.05))}
    (`self.K2_DestroyActor`)))
'''

RING = '''
(event `self.ReceiveTick`
  (params (DeltaSeconds))
  (set `self.Age` (+ (`self.Age`) DeltaSeconds))
  (`MeshComponent.SetScalarParameterValueOnMaterials` (`self.Body`) "Now" (/ (`self.Age`) 0.62))
  (if (> (`self.Age`) 0.64)
    (`self.K2_DestroyActor`)))
'''


def turned(up, right):
    """Directions of a weapon in the axes of her hand, as Unreal wants them: its own x to the right, its z along the blade."""
    up, right = np.array(up), np.array(right)
    return np.stack([right, np.cross(up, right), up]).tolist()


LOOKS = f'''
import json
held, arms = json.loads('{json.dumps(HELD)}'), json.loads('{json.dumps(ARMS)}')
b = unreal.load_asset("{HER}")
one = default("{HER}")
body = one.get_editor_property("mesh")
body.set_skeletal_mesh_asset(unreal.load_asset("{WAR}/warrior_bones"))
body.set_anim_instance_class(unreal.load_class(None, "{HOME}/ABP_War.ABP_War_C"))
body.set_editor_properties(dict(relative_location=unreal.Vector(0, 0, -91), relative_rotation=unreal.Rotator(roll=0, pitch=0, yaw=-90)))
one.get_editor_property("capsule_component").set_capsule_size(36.0, 90.0)
one.set_editor_properties(dict(use_controller_rotation_yaw=False))
one.get_editor_property("character_movement").set_editor_properties(dict(orient_rotation_to_movement=True, max_walk_speed=560.0, max_acceleration=2400.0, braking_deceleration_walking=1800.0, jump_z_velocity=620.0,
    air_control=0.4, rotation_rate=unreal.Rotator(roll=0, pitch=0, yaw=640), max_step_height=48.0, walkable_floor_angle=50.0))
boom = part(b, "CameraBoom")
boom.set_editor_properties(dict(relative_location=unreal.Vector(0, 0, 66), target_arm_length=470.0, socket_offset=unreal.Vector(0, 40, 70), use_pawn_control_rotation=True, enable_camera_lag=True, camera_lag_speed=10.0, probe_size=12.0))
part(b, "FollowCamera").set_editor_properties(dict(use_pawn_control_rotation=False, field_of_view=82.0))
no = unreal.CollisionEnabled.NO_COLLISION
for name, mesh in (("Sword", still("sword")), ("Bow", still("bow")), ("Crescent", still("crescent")), ("Trail", still("trail_SlashA")), ("Nocked", still("arrow")), ("StringA", unreal.load_asset("/Engine/BasicShapes/Cylinder")), ("StringB", unreal.load_asset("/Engine/BasicShapes/Cylinder"))):
    c = part(b, name)
    c.set_static_mesh(mesh)
    c.set_collision_enabled(no)
    c.set_editor_property("cast_shadow", name not in ("Trail", "StringA", "StringB"))
    if name.startswith("String"):
        c.set_material(0, unreal.load_asset("{HOME}/Looks/Light"))
light = part(b, "Shine")
light.set_editor_properties(dict(intensity=0.0, attenuation_radius=300.0, light_color=unreal.Color(90, 255, 130), cast_shadows=False))
part(b, "Embers").set_editor_properties(dict(asset=unreal.load_asset("{HOME}/Effects/Ember"), auto_activate=True))
for path, mesh, fx in (("{HOME}/BP_Arrow", "arrow", "Spark"), ("{HOME}/BP_Crescent", "crescent", "Spark")):
    a = unreal.load_asset(path)
    c = part(a, "Body")
    c.set_static_mesh(still(mesh))
    c.set_collision_enabled(no)
    c.set_editor_properties(dict(relative_rotation=unreal.Rotator(roll=0, pitch=-90, yaw=0)) if mesh == "arrow" else dict(relative_rotation=unreal.Rotator(roll=90, pitch=0, yaw=0), relative_location=unreal.Vector(-18, 0, 0), relative_scale3d=unreal.Vector(1.5, 1.5, 1.5)))
    part(a, "Sparks").set_editor_properties(dict(asset=unreal.load_asset("{HOME}/Effects/" + fx), auto_activate=True))
    part(a, "Shine").set_editor_properties(dict(intensity=2600.0, attenuation_radius=420.0, light_color=unreal.Color(90, 255, 130), cast_shadows=False))
look = "{HOME}/Looks/Ring_Blade"
if not store.does_asset_exist(look):
    tools.create_asset("Ring_Blade", "{HOME}/Looks", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
i = unreal.load_asset(look)
i.set_editor_property("parent", unreal.load_asset("{HOME}/Looks/Ring"))
E_ = unreal.MaterialEditingLibrary
E_.set_material_instance_vector_parameter_value(i, "Tint", unreal.LinearColor(.22, 1.0, .40, 1))
E_.set_material_instance_scalar_parameter_value(i, "Now", 0.52)
E_.set_material_instance_scalar_parameter_value(i, "Power", 1.6)
store.save_loaded_asset(i, only_if_is_dirty=False)
c = part(unreal.load_asset("{HOME}/BP_Crescent"), "Halo")
c.set_static_mesh(unreal.load_asset("/Engine/BasicShapes/Plane"))
c.set_material(0, i)
c.set_collision_enabled(no)
c.set_editor_properties(dict(relative_scale3d=unreal.Vector(1.5, 1.5, 1), cast_shadow=False))
c = part(unreal.load_asset("{HOME}/BP_Ring"), "Body")
c.set_static_mesh(unreal.load_asset("/Engine/BasicShapes/Plane"))
c.set_material(0, unreal.load_asset("{HOME}/Looks/Ring"))
c.set_collision_enabled(no)
c.set_editor_property("cast_shadow", False)
str(keep("{HER}", "{HOME}/ABP_War", "{HOME}/BP_Arrow", "{HOME}/BP_Crescent", "{HOME}/BP_Ring"))
'''


def hang(name, h):
    """Hangs a weapon into her hand when the game begins: a bone, a place and a turn."""
    x, y, z = turned(h["up"], h["right"])
    vec = lambda v: "(" + " ".join(f"{a:.4f}" for a in v) + ")"
    return f'''
  (`SceneComponent.K2_AttachToComponent` (`self.{name}`) {MESH} "{h["bone"]}" "SnapToTarget" "SnapToTarget" "KeepRelative" false)
  (`SceneComponent.K2_SetRelativeLocationAndRotation` (`self.{name}`) {vec(h["place"])} (`{V}MakeRotationFromAxes` {vec(x)} {vec(y)} {vec(z)}) false true)'''


if __name__ == "__main__":
    not_playing()
    names = {f"trail_{s[0]}": s[0] for s in STROKES}
    from make import still_path
    text = LOGIC
    for n in names:
        text = text.replace(f"%{n}%", still_path(n))
    top, low = ((e[0], e[2], e[1]) for e in ARMS["string"])                          # right, up, front becomes x, z, y
    text = text.replace("%top%", "(%.2f %.2f %.2f)" % (top[0], top[1], top[2])).replace("%low%", "(%.2f %.2f %.2f)" % (low[0], low[1], low[2]))
    first = "  (set `self.Health` 100.0)"
    text = text.replace(first, first + hang("Sword", HELD["sword"]) + hang("Bow", HELD["bow"]) + hang("Crescent", HELD["crescent"]), 1)
    write(HER, text)
    write(HOME + "/ABP_War", WALKS)
    write(HOME + "/ABP_War", GRAPH, ANIM)
    write(HOME + "/BP_Arrow", ARROW)
    write(HOME + "/BP_Crescent", CRESCENT)
    write(HOME + "/BP_Ring", RING)
    inside(LOOKS)
