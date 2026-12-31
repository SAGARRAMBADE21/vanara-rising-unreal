"""Night sky, step 3: the actor that holds the five skies and moves softly from one to the next (/Game/Sky/Sky), and the small file that keeps the player's choice (/Game/Sky/Kept).
Runs from outside: python sky/actor.py. The game mode puts the actor into every level at the start of the game, so no level is changed."""
import json
import sys

sys.path[:0] = ["unreal", "sky"]
from call import not_playing, script, use
from modes import CLIMB, LOOKS, MOON, NAMES, TABLE

SKY, KEPT, WRITE, COUNT = "/Game/Sky/Sky", "/Game/Sky/Kept", "BlueprintToolsets.BlueprintDslToolset/Write", len(NAMES)
MODE = "/Game/ThirdPerson/Blueprints/BP_ThirdPersonGameMode"
not_playing()
print(script(f'''
import unreal
edit, assets, tools = unreal.BlueprintEditorLibrary, unreal.EditorAssetLibrary, unreal.AssetToolsHelpers.get_asset_tools()
def blueprint(path, parent):
    if assets.does_asset_exist(path):
        return unreal.load_asset(path)
    maker = unreal.BlueprintFactory()
    maker.set_editor_property("parent_class", parent)
    folder, name = path.rsplit("/", 1)
    return tools.create_asset(name, folder, unreal.Blueprint, maker)
def variables(b, wanted):
    there = [str(n) for n in edit.list_member_variable_names(b)]
    for name, kind in wanted.items():
        if name not in there:
            if isinstance(kind, str):
                t = edit.get_basic_type_by_name(kind)
            elif isinstance(kind, list):
                t = edit.get_array_type(edit.get_basic_type_by_name(kind[0]))
            else:
                t = edit.get_object_reference_type(kind)
            if not edit.add_member_variable(b, name, t):
                raise RuntimeError("no variable " + name)
    edit.compile_blueprint(b)
kept = blueprint("{KEPT}", unreal.SaveGame)
variables(kept, dict(Mode="int", Cycle="bool", Surprise="bool", Used="bool"))
sky = blueprint("{SKY}", unreal.Actor)
variables(sky, dict(Table=["real"], Now=["real"], From=["real"], Goal=["real"], Mode="int", Part="real", Span="real", Cycle="bool", Surprise="bool", Wait="real", Pace="real", Steps="real", Judge="real", Heading="real", Renew="real", Low="real",
    Sun=unreal.DirectionalLightComponent, Mist=unreal.ExponentialHeightFogComponent, Clouds=unreal.VolumetricCloudComponent, Skylight=unreal.SkyLightComponent, Night=unreal.MaterialInstanceDynamic, Cover=unreal.MaterialInstanceDynamic))
parts, names = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem), unreal.SubobjectDataBlueprintFunctionLibrary
def component(name, kind):
    for h in parts.k2_gather_subobject_data_for_blueprint(sky):
        d = names.get_data(h)
        if str(names.get_variable_name(d)) == name:
            return names.get_object_for_blueprint(d, sky)
    h, why = parts.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=parts.k2_gather_subobject_data_for_blueprint(sky)[0], new_class=kind, blueprint_context=sky))
    parts.rename_subobject(h, unreal.Text(name))
    return names.get_object_for_blueprint(names.get_data(h), sky)
dome = component("Dome", unreal.StaticMeshComponent)
ball = unreal.load_asset("/Engine/BasicShapes/Sphere")
dome.set_editor_properties(dict(static_mesh=ball, relative_scale3d=unreal.Vector(6e5, 6e5, 6e5), cast_shadow=False, affect_dynamic_indirect_lighting=False, affect_distance_field_lighting=False, visible=False, visible_in_ray_tracing=False, receives_decals=False, use_as_occluder=False, bounds_scale=1.0))
dome.set_editor_property("override_materials", [unreal.load_asset("/Game/Sky/Dome")])
dome.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION) if hasattr(dome, "set_collision_enabled") else None
moon = component("Moon", unreal.DirectionalLightComponent)
moon.set_editor_properties(dict(mobility=unreal.ComponentMobility.MOVABLE, intensity=0.0, visible=False, atmosphere_sun_light=True, atmosphere_sun_light_index=1, light_source_angle=1.2, light_color=unreal.Color(r=140, g=182, b=255, a=255), forward_shading_priority=1, volumetric_scattering_intensity=0.6))
looks = {LOOKS!r}
for name, values in looks.items():
    c = component(name, unreal.PostProcessComponent)
    c.set_editor_properties(dict(unbound=True, priority=2.0 + list(looks).index(name), blend_weight=0.0))
    s = c.get_editor_property("settings")
    for k, v in values.items():
        s.set_editor_property("override_" + k, True)
        s.set_editor_property(k, unreal.Vector4(*v) if isinstance(v, list) else v)
    c.set_editor_property("settings", s)
edit.compile_blueprint(sky)
unreal.get_default_object(edit.generated_class(sky)).set_editor_properties(dict(Table={[-9999.0 if v != v else v for v in TABLE]!r}, Steps=26.0, Pace=0.02, Part=1.0, Span=4.0))
edit.compile_blueprint(sky)
[assets.save_asset(p) for p in ("{KEPT}", "{SKY}")]
'''))

at = NAMES.index
now = lambda name: f"(`|GetArrayItem` (`self.Now`) {at(name)})"
put = lambda name, value: f"(`KismetArrayLibrary.Array_Set` (`self.Now`) {at(name)} {value} false)"
night = lambda name, value: f'(`MaterialInstanceDynamic.SetScalarParameterValue` :`self` (`self.Night`) :`ParameterName` "{name}" :`Value` {value})'
colour = lambda name, r, g, b: f'(`MaterialInstanceDynamic.SetVectorParameterValue` :`self` (`self.Night`) :`ParameterName` "{name}" :`Value` (`KismetMathLibrary.MakeColor` {r} {g} {b} 0.0))'
# Unreal refreshes the light that bounces between things bit by bit. After a quick change to night the forest glowed in daylight for 25 seconds.
# So during a change, and shortly after it, everything is worked out anew in every frame. The second number is Unreal's own setting.
RENEW = {"r.LumenScene.Lighting.ForceLightingUpdate": (1, 0), "r.Lumen.RadianceCache.ForceFullUpdate": (1, 0), "r.Lumen.ScreenProbeGather.Temporal.MaxFramesAccumulated": (4, 10)}
say = lambda which: " ".join(f'(`KismetSystemLibrary.ExecuteConsoleCommand` "{name} {values[which]}")' for name, values in RENEW.items())
LOGIC = f"""
(event `Fresh`
  (params (On :type Boolean))
  (if On
    {say(0)}
    (else
      {say(1)})))

(event `Apply`
  ; Sun and moon
  (`SceneComponent.K2_SetWorldRotation` :`self` (`self.Sun`) :`NewRotation` (`KismetMathLibrary.MakeRotator` 0.0 (- 0.0 {now("sun_high")}) {now("sun_heading")}) :`bSweep` false :`bTeleport` false)
  (`LightComponent.SetIntensity` :`self` (`self.Sun`) :`NewIntensity` {now("sun_lux")})
  (`LightComponent.SetLightColor` :`self` (`self.Sun`) :`NewLightColor` (`KismetMathLibrary.MakeColor` {now("sun_r")} {now("sun_g")} {now("sun_b")} 1.0) :`bSRGB` true)
  (`LightComponent.SetVolumetricScatteringIntensity` :`self` (`self.Sun`) :`NewIntensity` {now("sun_mist")})
  (`SceneComponent.SetVisibility` :`self` (`self.Sun`) :`bNewVisibility` (> {now("sun_lux")} 1.0) :`bPropagateToChildren` false)
  (`LightComponent.SetIntensity` :`self` (`self.Moon`) :`NewIntensity` {now("moon_lux")})
  (`LightComponent.SetVolumetricScatteringIntensity` :`self` (`self.Moon`) :`NewIntensity` {now("moon_mist")})
  (`SceneComponent.SetVisibility` :`self` (`self.Moon`) :`bNewVisibility` (> {now("moon_lux")} 0.01) :`bPropagateToChildren` false)
  ; Mist, light of the sky, clouds
  (`ExponentialHeightFogComponent.SetFogDensity` :`self` (`self.Mist`) :`Value` {now("mist")})
  (`ExponentialHeightFogComponent.SetSecondFogDensity` :`self` (`self.Mist`) :`Value` {now("low_mist")})
  (`SkyLightComponent.SetIntensity` :`self` (`self.Skylight`) :`NewIntensity` {now("sky_light")})
  (`MaterialInstanceDynamic.SetScalarParameterValue` :`self` (`self.Cover`) :`ParameterName` "Cloud_GlobalCoverage" :`Value` {now("cover")})
  (`MaterialInstanceDynamic.SetScalarParameterValue` :`self` (`self.Cover`) :`ParameterName` "Cloud_GlobalDensity" :`Value` {now("thick")})
  ; The dome with stars, moon and northern lights; by day it is off
  (`SceneComponent.SetVisibility` :`self` (`self.Dome`) :`bNewVisibility` (> (+ {now("stars")} {now("moon")} {now("lights")}) 0.001) :`bPropagateToChildren` false)
  {night("Stars", now("stars"))}
  {night("Milky Way", now("milky"))}
  {night("Moon", now("moon"))}
  {night("Northern lights", now("lights"))}
  {night("Air", now("air"))}
  {colour("Night low", now("low_r"), now("low_g"), now("low_b"))}
  {colour("Night high", now("high_r"), now("high_g"), now("high_b"))}
  {chr(10).join(f"(set `PostProcessComponent.BlendWeight` (`self.{n}`) {now(n)})" for n in LOOKS)})

(event `Choose`
  (params (Which :type Integer) (Seconds :type Float))
  ; Starts from whatever the sky is right now, so a new choice in the middle of a change does not jump
  (set `self.Mode` Which)
  (set `self.From` (`self.Now`))
  (for i (range {COUNT})
    (`KismetArrayLibrary.Array_Set` (`self.Goal`) i (`|GetArrayItem` (`self.Table`) (+ (* Which {COUNT}) i)) true))
  ; The sun takes the shorter way round
  (`KismetArrayLibrary.Array_Set` (`self.Goal`) {at("sun_heading")} (+ {now("sun_heading")} (`KismetMathLibrary.NormalizeAxis` (- (`|GetArrayItem` (`self.Goal`) {at("sun_heading")}) {now("sun_heading")}))) true)
  (set `self.Span` (`KismetMathLibrary.FMax` Seconds 0.01))
  (set `self.Part` 0.0)
  (set `self.Wait` 100.0)
  (set `self.Renew` 2.5)
  (`self.Fresh` true))

(event `Move`
  (set `self.Part` (`KismetMathLibrary.FMin` 1.0 (+ (`self.Part`) (/ (`self.Pace`) (`self.Span`)))))
  (bind soft (* (`self.Part`) (`self.Part`) (- 3.0 (* 2.0 (`self.Part`)))))
  (for k (range {COUNT})
    (`KismetArrayLibrary.Array_Set` (`self.Now`) k (`KismetMathLibrary.Lerp` (`|GetArrayItem` (`self.From`) k) (`|GetArrayItem` (`self.Goal`) k) soft) true))
  (`self.Apply`))

(event `Keep`
  (bind file (`GameplayStatics.CreateSaveGameObject` "{KEPT}.Kept_C"))
  (bind kept (cast `{KEPT}` file))
  (set `{KEPT}.Mode` kept (`self.Mode`))
  (set `{KEPT}.Cycle` kept (`self.Cycle`))
  (set `{KEPT}.Surprise` kept (`self.Surprise`))
  (`GameplayStatics.SaveGameToSlot` kept "sky" 0))

(event `self.ReceiveBeginPlay`
  (`self.SetTickableWhenPaused` true)
  ; The lights the level already has; what they show now is Day
  (bind sun (cast `DirectionalLight` (`GameplayStatics.GetActorOfClass` "/Script/Engine.DirectionalLight")))
  (set `self.Sun` (cast `DirectionalLightComponent` (`Actor.GetComponentByClass` :`self` sun :`ComponentClass` "/Script/Engine.DirectionalLightComponent") :!pure true))
  (set `self.Mist` (cast `ExponentialHeightFogComponent` (`Actor.GetComponentByClass` :`self` (`GameplayStatics.GetActorOfClass` "/Script/Engine.ExponentialHeightFog") :`ComponentClass` "/Script/Engine.ExponentialHeightFogComponent") :!pure true))
  (set `self.Clouds` (cast `VolumetricCloudComponent` (`Actor.GetComponentByClass` :`self` (`GameplayStatics.GetActorOfClass` "/Script/Engine.VolumetricCloud") :`ComponentClass` "/Script/Engine.VolumetricCloudComponent") :!pure true))
  (set `self.Skylight` (cast `SkyLightComponent` (`Actor.GetComponentByClass` :`self` (`GameplayStatics.GetActorOfClass` "/Script/Engine.SkyLight") :`ComponentClass` "/Script/Engine.SkyLightComponent") :!pure true))
  (set `self.Cover` (`KismetMaterialLibrary.CreateDynamicMaterialInstance` (`VolumetricCloudComponent.Material` (`self.Clouds`))))
  (`VolumetricCloudComponent.SetMaterial` :`self` (`self.Clouds`) :`NewValue` (`self.Cover`))
  (set `self.Night` (`PrimitiveComponent.CreateDynamicMaterialInstance` :`self` (`self.Dome`) :`ElementIndex` 0))
  (bind start (`GameplayStatics.GetActorOfClass` "/Script/Engine.PlayerStart"))
  (set `self.Heading` (.yaw (`Actor.K2_GetActorRotation` :`self` start)))
  (for m (range 5)
    (`KismetArrayLibrary.Array_Set` (`self.Table`) (+ (* m {COUNT}) {at("sun_heading")}) (+ (`|GetArrayItem` (`self.Table`) (+ (* m {COUNT}) {at("sun_heading")})) (`self.Heading`) 180.0) true))
  (set `self.Low` (- 0.0 (.pitch (`SceneComponent.K2_GetComponentRotation` :`self` (`self.Sun`)))))
  (`KismetArrayLibrary.Array_Set` (`self.Table`) {at("sun_high")} (`self.Low`) true)
  (`KismetArrayLibrary.Array_Set` (`self.Table`) {at("sun_heading")} (.yaw (`SceneComponent.K2_GetComponentRotation` :`self` (`self.Sun`))) true)
  (`KismetArrayLibrary.Array_Set` (`self.Table`) {at("sun_lux")} (`LightComponentBase.Intensity` (`self.Sun`)) true)
  (`KismetArrayLibrary.Array_Set` (`self.Table`) {at("sun_mist")} (`LightComponentBase.VolumetricScatteringIntensity` (`self.Sun`)) true)
  (`KismetArrayLibrary.Array_Set` (`self.Table`) {at("mist")} (`ExponentialHeightFogComponent.FogDensity` (`self.Mist`)) true)
  (bind (low _falloff _offset) (break `ExponentialHeightFogData` (`ExponentialHeightFogComponent.SecondFogData` (`self.Mist`))))
  (`KismetArrayLibrary.Array_Set` (`self.Table`) {at("low_mist")} low true)
  (`KismetArrayLibrary.Array_Set` (`self.Table`) {at("sky_light")} (`LightComponentBase.Intensity` (`self.Skylight`)) true)
  ; The moon hangs in front of the player at the start
  (bind there (`KismetMathLibrary.MakeRotator` 0.0 {MOON["high"]} (+ (`self.Heading`) {MOON["heading"]})))
  (bind moonward (`KismetMathLibrary.GetForwardVector` there))
  (`SceneComponent.K2_SetWorldRotation` :`self` (`self.Moon`) :`NewRotation` (`KismetMathLibrary.MakeRotator` 0.0 {-MOON["high"]} (+ (`self.Heading`) {MOON["heading"] + 180})) :`bSweep` false :`bTeleport` false)
  {colour("Moon at", "(.x moonward)", "(.y moonward)", "(.z moonward)")}
  ; The Milky Way rises slantwise to the left of the moon
  (bind pole (`KismetMathLibrary.GetForwardVector` (`KismetMathLibrary.MakeRotator` 0.0 32.0 (+ (`self.Heading`) 58.0))))
  (bind core (`KismetMathLibrary.GetForwardVector` (`KismetMathLibrary.MakeRotator` 0.0 14.0 (+ (`self.Heading`) -23.0))))
  (bind flat (`KismetMathLibrary.Normal` (- core (* pole (`KismetMathLibrary.Dot_VectorVector` core pole)))))
  {colour("Milky Way pole", "(.x pole)", "(.y pole)", "(.z pole)")}
  {colour("Milky Way core", "(.x flat)", "(.y flat)", "(.z flat)")}
  ; What the player chose last time
  (for n (range {COUNT}) (`KismetArrayLibrary.Array_Set` (`self.Now`) n (`|GetArrayItem` (`self.Table`) n) true))
  (bind (old known) (cast `{KEPT}` (`GameplayStatics.LoadGameFromSlot` "sky" 0) :!pure true))
  (if known
    (set `self.Mode` (`{KEPT}.Mode` old))
    (set `self.Cycle` (`{KEPT}.Cycle` old))
    (set `self.Surprise` (`{KEPT}.Surprise` old))
    (if (`self.Surprise`)
      (set `self.Mode` (`KismetMathLibrary.RandomIntegerInRange` 0 4))))
  (`self.Choose` (`self.Mode`) 0.01)
  (`self.Move`))

(event `self.ReceiveEndPlay`
  (`self.Fresh` false))

(event `self.ReceiveTick`
  (params (DeltaSeconds))
  (set `self.Pace` DeltaSeconds)
  (if (`KismetSystemLibrary.IsValid` (`self.Sun`))
    ; The way from the lake to the river's exit is long, and the day goes on: the sun climbs, else the mountains would keep the valley mouth in shade
    (bind figure (`GameplayStatics.GetPlayerPawn` 0))
    (if (`KismetSystemLibrary.IsValid` figure)
      (bind high (`KismetMathLibrary.MapRangeClamped` (.x (`Actor.K2_GetActorLocation` :`self` figure)) {CLIMB[0]} {CLIMB[1]} (`self.Low`) (`KismetMathLibrary.FMax` (`self.Low`) {CLIMB[2]})))
      (`KismetArrayLibrary.Array_Set` (`self.Table`) {at("sun_high")} high true)
      (if (and (== (`self.Mode`) 0) (>= (`self.Part`) 1.0) (> (`KismetMathLibrary.Abs` (- high {now("sun_high")})) 0.05))
        (`KismetArrayLibrary.Array_Set` (`self.Now`) {at("sun_high")} high true)
        (`SceneComponent.K2_SetWorldRotation` :`self` (`self.Sun`) :`NewRotation` (`KismetMathLibrary.MakeRotator` 0.0 (- 0.0 high) {now("sun_heading")}) :`bSweep` false :`bTeleport` false)))
    (if (and (> (`self.Renew`) 0.0) (>= (`self.Part`) 1.0))
      (set `self.Renew` (- (`self.Renew`) DeltaSeconds))
      (if (<= (`self.Renew`) 0.0)
        (`self.Fresh` false)))
    (if (< (`self.Part`) 1.0)
      (`self.Move`)
      (elif (`self.Cycle`)
        ; The day goes round: sunrise, day, sunset, night, northern lights
        (set `self.Wait` (- (`self.Wait`) DeltaSeconds))
        (if (< (`self.Wait`) 0.0)
          (`self.Choose` (select `int` (`self.Mode`) :`0` 2 :`1` 0 :`2` 3 :`3` 4 :`4` 1) 40.0))))
    ; On a slow computer the northern lights are worked out in fewer steps
    (set `self.Judge` (`KismetMathLibrary.Lerp` (`self.Judge`) DeltaSeconds 0.02))
    (bind better (`KismetMathLibrary.FClamp` (+ (`self.Steps`) (select `bool` (> (`self.Judge`) 0.026) :`true` -0.05 :`false` 0.05)) 12.0 26.0))
    (if (!= (`KismetMathLibrary.FFloor` better) (`KismetMathLibrary.FFloor` (`self.Steps`)))
      {night("Steps", "(`KismetMathLibrary.Conv_IntToDouble` (`KismetMathLibrary.FFloor` better))")})
    (set `self.Steps` better)))
"""
answer = json.loads(use(WRITE, assetPath=SKY, dsl=LOGIC)[0])["returnValue"]
print(answer.get("revision"), answer.get("warnings"))
START = f"""
(event `self.ReceiveBeginPlay`
  ; The sky with its five faces; the levels themselves know nothing of it
  (`|SpawnActorFromClass` "{SKY}.Sky_C" (`KismetMathLibrary.MakeTransform` (0 0 0) (struct) (1 1 1)))
  ; It tells the small plants where the figure is, so that they bend (corner/bend_actor.py). The test spot has one of its own
  (if (not (`KismetSystemLibrary.IsValid` (`GameplayStatics.GetActorOfClass` "/Game/Corner/Bend/Wake.Wake_C")))
    (`|SpawnActorFromClass` "/Game/Corner/Bend/Wake.Wake_C" (`KismetMathLibrary.MakeTransform` (0 0 0) (struct) (1 1 1)))))
"""
answer = json.loads(use(WRITE, assetPath=MODE, dsl=START)[0])["returnValue"]
print(answer.get("revision"), answer.get("warnings"))
print(script(f'import unreal\n[(unreal.BlueprintEditorLibrary.compile_blueprint(unreal.load_asset(p)), unreal.EditorAssetLibrary.save_asset(p))[1] for p in ("{SKY}", "{MODE}")]'))
