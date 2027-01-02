"""The battle, step 4: ghouls and the undead as enemies. Runs from outside, after battle/stubs.py: python battle/foes.py

BP_Foe holds the whole logic; BP_Ghoul and BP_Boss are the same with other numbers, bodies and movements (ABP_Ghoul, ABP_Boss).
A foe sleeps until she comes near, screams, runs at her, strikes, waits a moment, strikes again. Blows throw it back; the boss only
staggers after many. At half its life the boss roars and three more ghouls rise from the ground. Dead ones crumble into ash.
All waiting is counted in the tick (Busy, Pause, StrikeIn), so nothing goes on after a death or a restart."""
from make import ANIM, HOME, V, effect, inside, not_playing, play, sound, write

FOE, HER, MODE = HOME + "/BP_Foe", HOME + "/BP_Princess", HOME + "/BP_BattleMode"
GHOUL, UNDEAD = "/Game/Monsters/Ghoul", "/Game/Monsters/Undead"
move = lambda home, name: f"{home}/{name}.{name}"
both = lambda a, b, kind=None: f'(select `bool` (`self.Boss`) :`true` {b} :`false` {a}' + (f' :!type "{kind}")' if kind else ')')


def act(name, ghoul, boss, rate=1.0, fade=.12, out=.22):
    """Plays a movement: the ghoul's or the boss's."""
    return f"(if (`self.Boss`) {play('(`self.Mesh`)', move(UNDEAD, boss), rate, 1, fade, out)} (else {play('(`self.Mesh`)', move(GHOUL, ghoul), rate, 1, fade, out)}))"


HERE = "(`self.K2_GetActorLocation`)"


def say(ghoul, boss, loud=1.0):
    """A sound of the ghoul's or the boss's throat."""
    return f'(if (`self.Boss`) {sound(boss, HERE, loud, (.95, 1.05), "Far")} (else {sound(ghoul, HERE, loud * .8, (.88, 1.14))}))'


LOGIC = f'''
(event `self.ReceiveBeginPlay`
  (set `self.Health` (`self.Most`))
  (set `self.Side` (select `bool` (`{V}RandomBool`) :`true` 90.0 :`false` -90.0))
  (set `self.Angle` (`KismetMathLibrary.RandomFloatInRange` -180.0 180.0)))

(event `self.ReceiveTick`
  (params (DeltaSeconds))
  (set `self.Busy` (`{V}FMax` (- (`self.Busy`) DeltaSeconds) 0.0))
  (set `self.Pause` (`{V}FMax` (- (`self.Pause`) DeltaSeconds) 0.0))
  (if (> (`self.Flash`) 0.0)
    (set `self.Flash` (`{V}FMax` (- (`self.Flash`) (* DeltaSeconds 7.0)) 0.0))
    (`MeshComponent.SetVectorParameterValueOnMaterials` (`self.Mesh`) "Flash" (* (`{V}MakeVector` 1.0 0.42 0.18) (* (`self.Flash`) 0.15))))
  ; the ground answers to every step of the boss
  (if (and (`self.Boss`) (not (`self.Dead`)))
    (set `self.Stride` (+ (`self.Stride`) (* (`{V}VSizeXY` (`self.GetVelocity`)) DeltaSeconds)))
    (if (> (`self.Stride`) 105.0)
      (set `self.Stride` 0.0)
      {sound("boss_step", HERE, .7, (.92, 1.08), "Far")}))
  (if (`self.Dead`)
    (`self.Fade` DeltaSeconds)
    (else
      (bind her (cast `{HER}` (`GameplayStatics.GetPlayerCharacter` 0)))
      (`self.Think` her DeltaSeconds))))

(event `Think`
  (params (Her :type "{HER} Object Reference") (Step :type "Float (double-precision)"))
  (bind way (- (`Actor.K2_GetActorLocation` Her) (`self.K2_GetActorLocation`)))
  (bind far (`{V}VSizeXY` way))
  (if (not (`self.Awake`))
    (if (and (< far (`self.Sight`)) (not (`{HER}.Dead` Her)))
      (`self.WakeUp`))
    (else
      (if (> (`self.StrikeIn`) 0.0)
        (set `self.StrikeIn` (- (`self.StrikeIn`) Step))
        (if (<= (`self.StrikeIn`) 0.0)
          (set `self.StrikeIn` 0.0)
          (`self.Strike` Her)))
      (if (> (`self.Busy`) 0.0)
        (if (> (`self.StrikeIn`) 0.16)
          (`self.Face` way (* Step 5.0)))
        (elif (`{HER}.Dead` Her)
          _
          (elif (and (< far (`self.Reach`)) (<= (`self.Pause`) 0.0))
            ; the ghouls take turns: one begins, the next may begin nearly a second later
            (bind rules (cast `{MODE}` (`GameplayStatics.GetGameMode`) :!pure true))
            (if (or (`self.Boss`) (> (`GameplayStatics.GetTimeSeconds`) (`{MODE}.Next` rules)))
              (if (not (`self.Boss`))
                (set `{MODE}.Next` rules (+ (`GameplayStatics.GetTimeSeconds`) 0.85)))
              (`self.Attack` far)
              (else
                (set `self.Pause` (`{V}RandomFloatInRange` 0.6 1.1))))
            (elif (and (not (`self.Boss`)) (> (`self.Pause`) 0.55) (< far 430.0))
              ; after a strike a ghoul steps back and circles her, so that she is never buried under the pack
              (set `CharacterMovementComponent.bOrientRotationToMovement` (`self.CharacterMovement`) false)
              (set `CharacterMovementComponent.MaxWalkSpeed` (`self.CharacterMovement`) 210.0)
              (bind toward (`{V}Vector_Normal2D` way))
              (bind round (`{V}RotateAngleAxis` toward (`self.Side`) (0 0 1)))
              (`self.AddMovementInput` (`{V}Vector_Normal2D` (- round (* toward (`{V}MapRangeClamped` far 260.0 400.0 1.6 -0.25)))) 1.0 false)
              (`self.Face` way (* Step 8.0))
            (elif (> far (* (`self.Reach`) 0.72))
              (set `CharacterMovementComponent.bOrientRotationToMovement` (`self.CharacterMovement`) true)
              (set `CharacterMovementComponent.MaxWalkSpeed` (`self.CharacterMovement`) (select `bool` (or (> far 520.0) (<= (`self.Pause`) 0.0)) :`true` (`self.Fast`) :`false` (`self.Slow`)))
              (bind beside (* (`{V}RotateAngleAxis` (1 0 0) (`self.Angle`) (0 0 1)) (`{V}FMin` (* far 0.35) (`self.Spread`))))
              (`self.AddMovementInput` (`{V}Vector_Normal2D` (+ way beside)) 1.0 false)
              (else
                (`self.Face` way (* Step 6.0)))))))))))

(event `Face`
  (params (Way :type "Vector Structure") (Part :type "Float (double-precision)"))
  (bind goal (`{V}MakeRotator` 0.0 0.0 (.yaw (`{V}Conv_VectorToRotator` Way))))
  (`self.K2_SetActorRotation` (`{V}RLerp` (`self.K2_GetActorRotation`) goal (`{V}FMin` Part 1.0) true) false))

(event `WakeUp`
  (set `self.Awake` true)
  (set `self.Busy` {both("2.3", "3.1")})
  (set `self.Pause` (`{V}RandomFloatInRange` 2.0 3.6))
  {act("WakeUp", "Scream", "Roar", 1.1)}
  {say("ghoul_scream", "boss_roar")}
  ; one scream wakes the whole pack, one after the other
  (if (not (`self.Boss`))
    (`KismetSystemLibrary.Delay` (`{V}RandomFloatInRange` 0.5 1.6))
    (for one (`GameplayStatics.GetAllActorsOfClass` "{FOE}.BP_Foe_C")
      (bind other (cast `{FOE}` one :!pure true))
      (if (and (not (`{FOE}.Awake` other)) (not (`{FOE}.Boss` other)) (< (`self.GetDistanceTo` one) 1100.0))
        (`{FOE}.WakeUp` other)
        (break))))
  (if (`self.Boss`)
    (`{MODE}.BossSeen` (cast `{MODE}` (`GameplayStatics.GetGameMode`) :!pure true))))

(event `Attack`
  (params (Far :type "Float (double-precision)"))
  (`CharacterMovementComponent.StopMovementImmediately` (`self.CharacterMovement`))
  {say("ghoul_growl", "boss_growl", .9)}
  (if (`self.Boss`)
    (if (or (> Far 400.0) (`{V}RandomBoolWithWeight` 0.5))
      (set `self.Kind` 1)
      (set `self.Busy` 2.05)
      (set `self.StrikeIn` 1.30)
      (set `self.Pause` (`{V}RandomFloatInRange` 2.7 3.9))
      {play('(`self.Mesh`)', move(UNDEAD, "Smash"), 1.16)}
      (else
        (set `self.Kind` 2)
        (set `self.Busy` 1.75)
        (set `self.StrikeIn` 0.84)
        (set `self.Pause` (`{V}RandomFloatInRange` 2.2 3.2))
        {play('(`self.Mesh`)', move(UNDEAD, "Sweep"), 1.06)}
        {sound("boss_sweep", HERE, 1.0, (.62, .68), "Far")}
        (`self.Streak` 0.64 0.62)))
    (else
      (set `self.Kind` 0)
      (set `self.Busy` 1.45)
      (set `self.StrikeIn` 0.50)
      (set `self.Pause` (`{V}RandomFloatInRange` 2.3 4.6))
      {play('(`self.Mesh`)', move(GHOUL, "Claw"), 1.1)}
      {sound("swing", HERE, .5, (.56, .66))}
      (`self.Streak` 0.29 0.36))))

(event `Strike`
  (params (Her :type "{HER} Object Reference"))
  (bind here (`self.K2_GetActorLocation`))
  (bind ahead (`self.GetActorForwardVector`))
  (bind toher (- (`Actor.K2_GetActorLocation` Her) here))
  (bind near (`{V}VSizeXY` toher))
  (bind front (`{V}Dot_VectorVector` (`{V}Vector_Normal2D` toher) ahead))
  (switch `int` (`self.Kind`)
    (:`0`
      (if (and (< near 195.0) (> front 0.35))
        (`{HER}.Hurt` Her 5.0 here))
      (set `self.Kind` 3)
      (set `self.StrikeIn` 0.50))
    (:`1`
      (bind spot (- (+ here (* ahead 215.0)) (0 0 112)))
      {effect("Slam", "spot")}
      {sound("slam", "spot", 1.0, (.94, 1.05), "Far")}
      (`self.Ring` spot)
      (`{HER}.Shake` Her (`{V}MapRangeClamped` near 200.0 1500.0 26.0 5.0))
      (if (and (< (`{V}VSizeXY` (- (`Actor.K2_GetActorLocation` Her) spot)) 330.0) (< (.z toher) 90.0))
        (`{HER}.Hurt` Her 22.0 spot)))
    (:`2`
      (`{HER}.Shake` Her 7.0)
      (if (and (< near 400.0) (> front -0.05))
        (`{HER}.Hurt` Her 15.0 here)))
    (:`3`
      (if (and (< near 205.0) (> front 0.25))
        (`{HER}.Hurt` Her 6.0 here)))))

; the light trail of a claw: it begins after a moment and runs for a while
(event `Streak`
  (params (Wait :type "Float (double-precision)") (Long :type "Float (double-precision)"))
  (set `self.TrailWait` Wait)
  (set `self.TrailLong` Long)
  (set `self.TrailAt` 0.0))

(event `Ring`
  (params (Spot :type "Vector Structure"))
  (`|SpawnActorFromClass` "{HOME}/BP_Ring.BP_Ring_C" (`{V}MakeTransform` (+ Spot (0 0 14)) (`{V}MakeRotator` 0.0 0.0 (`{V}RandomFloatInRange` 0.0 360.0)) (9 9 1)) "AlwaysSpawn"))

(event `Hurt`
  (params (Amount :type "Float (double-precision)") (From :type "Vector Structure") (Push :type "Float (double-precision)"))
  (if (not (`self.Dead`))
    (bind away (`{V}Vector_Normal2D` (- (`self.K2_GetActorLocation`) From)))
    (set `self.Flash` 1.0)
    (set `self.Health` (- (`self.Health`) Amount))
    (set `self.Hits` (+ (`self.Hits`) Amount))
    (set `self.Awake` true)
    (if (<= (`self.Health`) 0.0)
      (`self.LaunchCharacter` (+ (* away (* Push 0.6)) (0 0 60)) true true)
      (`self.Die`)
      (else
        (if (not (`self.Boss`))
          (`self.LaunchCharacter` (+ (* away Push) (0 0 90)) true true))
        (if (> (`self.Hits`) (`self.Firm`))
          (set `self.Hits` 0.0)
          (set `self.StrikeIn` 0.0)
          (set `self.TrailLong` 0.0)
          (set `self.Busy` {both("0.5", "0.9")})
          (set `self.Pause` (`{V}FMax` (`self.Pause`) 0.7))
          {say("ghoul_hurt", "boss_hurt")}
          {act("Hurt", "Hurt", "Hurt", both("1.0", "0.6") if False else 1.0, .05)})
        (if (and (`self.Boss`) (not (`self.Half`)) (< (`self.Health`) (* (`self.Most`) 0.5)))
          (`self.Rage`))))))

(event `Rage`
  (set `self.Half` true)
  (set `self.StrikeIn` 0.0)
  (set `self.Busy` 3.0)
  (set `self.Pause` 0.6)
  (set `self.Fast` (* (`self.Fast`) 1.2))
  {play('(`self.Mesh`)', move(UNDEAD, "Roar"), 1.1)}
  {sound("boss_roar", HERE, 1.0, (.86, .92), "Far")}
  (`{MODE}.Call` (cast `{MODE}` (`GameplayStatics.GetGameMode`) :!pure true) 3 (`self.K2_GetActorLocation`)))

(event `Die`
  (set `self.Dead` true)
  (set `self.StrikeIn` 0.0)
  (set `self.TrailLong` 0.0)
  (set `self.Gone` 0.0)
  {say("ghoul_die", "boss_die")}
  (`AnimInstance.Montage_Stop` (`SkeletalMeshComponent.GetAnimInstance` (`self.Mesh`)) 0.15 null)
  (`PrimitiveComponent.SetCollisionResponseToChannel` (`self.CapsuleComponent`) "ECC_Pawn" "ECR_Ignore")
  (`PrimitiveComponent.SetCollisionResponseToChannel` (`self.CapsuleComponent`) "ECC_Camera" "ECR_Ignore")
  (`{MODE}.Fallen` (cast `{MODE}` (`GameplayStatics.GetGameMode`) :!pure true) (`self.Boss`)))

; it lies for a while, then it crumbles into ash
(event `Fade`
  (params (Step :type "Float (double-precision)"))
  (bind before (`self.Gone`))
  (bind now (+ before Step))
  (set `self.Gone` now)
  (bind start {both("2.9", "4.6")})
  (if (and (< before start) (>= now start))
    (`PrimitiveComponent.SetMaterial` (`self.Mesh`) 0 {both(f'"{HOME}/Looks/GhoulGone.GhoulGone"', f'"{HOME}/Looks/PaintedGone.PaintedGone"', "MaterialInterface Object Reference")})
    {sound("ash", HERE, .7)}
    {effect("Ash", "(+ (`self.K2_GetActorLocation`) (+ (* (`self.GetActorForwardVector`) 60.0) (0 0 -60)))", "(struct)", both("(1 1 1)", "(1.8 1.8 1.8)", "Vector Structure"))})
  (if (> now start)
    (`MeshComponent.SetScalarParameterValueOnMaterials` (`self.Mesh`) "Gone" (`{V}FMin` (/ (- now start) 1.9) 1.0)))
  (if (> now (+ start 2.1))
    (`self.K2_DestroyActor`)))
'''
# the trail is moved in an event of its own, so that the tick above stays readable
TRAIL = f'''
(event `MoveTrail`
  (params (Step :type "Float (double-precision)"))
  (if (> (`self.TrailLong`) 0.0)
    (set `self.TrailWait` (- (`self.TrailWait`) Step))
    (if (<= (`self.TrailWait`) 0.0)
      (set `self.TrailAt` (+ (`self.TrailAt`) Step))
      (`SceneComponent.SetVisibility` (`self.Trail`) true false)
      (`MeshComponent.SetScalarParameterValueOnMaterials` (`self.Trail`) "Now" (/ (`self.TrailAt`) (`self.TrailLong`)))
      (if (> (`self.TrailAt`) (* (`self.TrailLong`) 1.6))
        (set `self.TrailLong` 0.0)
        (`SceneComponent.SetVisibility` (`self.Trail`) false false)))
    (else
      (`SceneComponent.SetVisibility` (`self.Trail`) false false))))
'''
LOGIC = LOGIC.replace("  (if (`self.Dead`)\n    (`self.Fade` DeltaSeconds)", "  (`self.MoveTrail` DeltaSeconds)\n  (if (`self.Dead`)\n    (`self.Fade` DeltaSeconds)", 1)

MOVES = f'''
(event `self.BlueprintUpdateAnimation`
  (params (DeltaTimeX))
  (bind foe (cast `{FOE}` (`self.GetOwningActor`)))
  (set `self.Dead` (`{FOE}.Dead` foe))
  (set `self.Speed` (`{V}FInterpTo` (`self.Speed`) (`{V}VSizeXY` (`Actor.GetVelocity` foe)) DeltaTimeX 9.0)))
'''


def graph(home, slow, fast, slow_at, fast_at):
    rate = lambda at, low, high: f"(`{V}FClamp` (/ (`self.Speed`) {at}) {low} {high})"
    return f'''
(animgraph `AnimGraph`
  (bind Gaits (`StateMachine` :`Machine` `Gaits`))
  (bind Acts (`Slot` :`Source` Gaits))
  (bind Falls (`SequencePlayer` :`Sequence` {move(home, "Death")} :`bLoopAnimation` false))
  (bind Whole (`BlendListByBool` :`BlendPose_0` Falls :`BlendPose_1` Acts :`bActiveValue` (`self.Dead`) :`BlendTime` [0.16 0.16]))
  (bind Root_0 (`Root` :`Result` Whole)))

(statemachine `Gaits`
  (entry `Stand`)
  (state `Stand`
    (bind A (`SequencePlayer` :`Sequence` {move(home, "Idle")}))
    (bind R (`StateResult` :`Result` A)))
  (state `Walk`
    (bind A (`SequencePlayer` :`Sequence` {move(home, slow)} :`PlayRate` {rate(slow_at, 0.6, 1.9)}))
    (bind R (`StateResult` :`Result` A)))
  (state `Run`
    (bind A (`SequencePlayer` :`Sequence` {move(home, fast)} :`PlayRate` {rate(fast_at, 0.6, 1.3)}))
    (bind R (`StateResult` :`Result` A)))
  (transition `Stand` `Walk` :`CrossfadeDuration` 0.2 :`BlendMode` Cubic (rule (> (`self.Speed`) 18.0)))
  (transition `Walk` `Stand` :`CrossfadeDuration` 0.25 :`BlendMode` Cubic (rule (< (`self.Speed`) 12.0)))
  (transition `Walk` `Run` :`CrossfadeDuration` 0.22 :`BlendMode` Cubic (rule (> (`self.Speed`) {slow_at * 1.9:.1f})))
  (transition `Run` `Walk` :`CrossfadeDuration` 0.25 :`BlendMode` Cubic (rule (< (`self.Speed`) {slow_at * 1.6:.1f}))))
'''


BODIES = f'''
foe = unreal.load_asset("{FOE}")
spec = dict(
    BP_Ghoul=dict(mesh="/Game/Monsters/Ghoul/ghoul_bones", moves="ABP_Ghoul", look="Ghoul", trail="trail_GhoulClaw", tint=(1.0, .30, .12, 1), radius=62.0, half=80.0, turn=420.0,
                  Boss=False, Most=48.0, Reach=165.0, Fast=470.0, Slow=135.0, Sight=1350.0, Spread=150.0, Firm=1.0),
    BP_Boss=dict(mesh="/Game/Monsters/Undead/undead_bones", moves="ABP_Boss", look="Painted", trail="trail_UndeadSweep", tint=(1.0, .42, .12, 1), radius=82.0, half=116.0, turn=170.0,
                 Boss=True, Most=620.0, Reach=330.0, Fast=330.0, Slow=130.0, Sight=1750.0, Spread=0.0, Firm=130.0))
out = []
for name, s in spec.items():
    path = "{HOME}/" + name
    b = blueprint(path, unreal.load_class(None, "{FOE}.BP_Foe_C"))
    one = default(path)
    one.get_editor_property("capsule_component").set_capsule_size(s["radius"], s["half"])
    body = one.get_editor_property("mesh")
    body.set_skeletal_mesh_asset(unreal.load_asset(s["mesh"]))
    body.set_anim_instance_class(unreal.load_class(None, "{HOME}/%s.%s_C" % (s["moves"], s["moves"])))
    body.set_editor_properties(dict(relative_location=unreal.Vector(0, 0, -s["half"] - 1), relative_rotation=unreal.Rotator(roll=0, pitch=0, yaw=-90)))
    body.set_material(0, unreal.load_asset("{HOME}/Looks/" + s["look"]))
    body.set_editor_properties(dict(visibility_based_anim_tick_option=unreal.VisibilityBasedAnimTickOption.ONLY_TICK_POSE_WHEN_RENDERED))        # one that nobody sees does not have to move its bones
    for c in (one.get_editor_property("capsule_component"), body):                                          # they do not push the camera
        c.set_collision_response_to_channel(unreal.CollisionChannel.ECC_CAMERA, unreal.CollisionResponseType.ECR_IGNORE)
    one.set_editor_property("use_controller_rotation_yaw", False)
    one.get_editor_property("character_movement").set_editor_properties(dict(run_physics_with_no_controller=True, orient_rotation_to_movement=True, max_walk_speed=s["Fast"], max_acceleration=1500.0,
        braking_deceleration_walking=1300.0, ground_friction=6.0, rotation_rate=unreal.Rotator(roll=0, pitch=0, yaw=s["turn"]), max_step_height=48.0, walkable_floor_angle=50.0, mass=400.0 if s["Boss"] else 80.0))
    for k in ("Boss", "Most", "Reach", "Fast", "Slow", "Sight", "Spread", "Firm"):
        one.set_editor_property(k, s[k])
    t = part(b, "Trail")
    t.set_static_mesh(still(s["trail"]))
    t.set_editor_properties(dict(visible=False, cast_shadow=False))
    t.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    look = "{HOME}/Looks/Trail_" + name
    if not store.does_asset_exist(look):
        tools.create_asset("Trail_" + name, "{HOME}/Looks", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    i = unreal.load_asset(look)
    i.set_editor_property("parent", unreal.load_asset("{HOME}/Looks/Trail"))
    unreal.MaterialEditingLibrary.set_material_instance_vector_parameter_value(i, "Tint", unreal.LinearColor(*s["tint"]))
    unreal.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(i, "Power", 2.4)
    store.save_loaded_asset(i, only_if_is_dirty=False)
    t.set_material(0, i)
    out.append([name, body.get_skeletal_mesh_asset().get_name(), one.get_editor_property("Most")])
str([out, keep("{FOE}", "{HOME}/ABP_Ghoul", "{HOME}/ABP_Boss", "{HOME}/BP_Ghoul", "{HOME}/BP_Boss")])
'''

if __name__ == "__main__":
    not_playing()
    write(FOE, TRAIL)
    write(FOE, LOGIC)
    for name, home, numbers in (("ABP_Ghoul", GHOUL, ("Creep", "Run", 125.0, 520.0)), ("ABP_Boss", UNDEAD, ("Trudge", "Charge", 115.0, 390.0))):
        write(f"{HOME}/{name}", MOVES)
        write(f"{HOME}/{name}", graph(home, *numbers), ANIM)
    inside(BODIES)
