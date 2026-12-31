"""The test spot: the small actor that writes the place of the figure into /Game/Corner/Bend/Figure every frame, for the plants of corner/bend.py.
Runs from outside, like unreal/swim.py: python corner/bend_actor.py"""
import json
import sys

sys.path.insert(0, "unreal")
from call import not_playing, script, use

WAKE, FIGURE = "/Game/Corner/Bend/Wake", "/Game/Corner/Bend/Figure.Figure"
point = lambda name, value, w="0.0": f'(`KismetMaterialLibrary.SetVectorParameterValue` "{FIGURE}" "{name}" (`KismetMathLibrary.MakeColor` (.x {value}) (.y {value}) (.z {value}) {w}))'
last = lambda name: f'(`KismetMathLibrary.Conv_LinearColorToVector` (`KismetMaterialLibrary.GetVectorParameterValue` "{FIGURE}" "{name}"))'
LOGIC = f"""
(event `self.ReceiveTick`
  (params (DeltaSeconds))
  (bind who (`GameplayStatics.GetPlayerPawn` 0))
  (if (`KismetSystemLibrary.IsValid` who)
    (bind feet (- (`Actor.K2_GetActorLocation` :`self` who) (0 0 96)))
    (bind soon (`KismetMathLibrary.VInterpTo` {last("Soon")} feet DeltaSeconds 5.0))
    (bind late (`KismetMathLibrary.VInterpTo` {last("Late")} soon DeltaSeconds 2.5))
    {point("Now", "feet", "(`KismetMathLibrary.VSize` (`Actor.GetVelocity` :`self` who))")}
    {point("Soon", "soon")}
    {point("Late", "late")}))
"""
not_playing()
print(script(f'''import unreal
if not unreal.EditorAssetLibrary.does_asset_exist("{WAKE}"):
    maker = unreal.BlueprintFactory()
    maker.set_editor_property("parent_class", unreal.Actor)
    unreal.AssetToolsHelpers.get_asset_tools().create_asset("Wake", "/Game/Corner/Bend", unreal.Blueprint, maker)
"ok"'''))
answer = json.loads(use("BlueprintToolsets.BlueprintDslToolset/Write", assetPath=WAKE, dsl=LOGIC)[0])["returnValue"]
print(answer.get("revision"), answer.get("warnings"))
print(script(f'''import unreal
b = unreal.load_asset("{WAKE}")
unreal.BlueprintEditorLibrary.compile_blueprint(b)
unreal.EditorAssetLibrary.save_asset("{WAKE}")
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
if not world.get_path_name().startswith("/Game/Maps/Corner"):
    raise RuntimeError("wrong level")
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
for a in actors.get_all_level_actors():
    if a.get_actor_label() == "Bend plants":
        actors.destroy_actor(a)
a = actors.spawn_actor_from_class(unreal.BlueprintEditorLibrary.generated_class(b), unreal.Vector(0, 0, -30000))
a.set_actor_label("Bend plants")
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
str(a.get_class().get_name())'''))
