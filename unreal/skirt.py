"""The elf's long skirt gives way to her legs. Runs from outside, after figure/elf.py: python unreal/skirt.py

Writes /Game/Elf/ABP_Skirt and hangs it on her mesh as the last step of every movement (Unreal's "post process").
In every picture it asks where her knees, ankles and toes are, seen from her hips, and lifts each of the eight strips of
the skirt until it lies ROOM behind them. It lifts quickly and falls slowly, so the cloth swings. Seen from the hips it is
the same whether she walks, falls or swims. On the unicorn it does nothing: there the skirt is fitted (figure/ride_fit.py)."""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "figure"))
from call import not_playing, script, use

SKIRT = "/Game/Elf/ABP_Skirt"
ROOM = {"calf": 11.0, "foot": 13.0, "ball": 9.0}                     # cm between the bone and the cloth behind it
WIDE = (20.0, 42.0)                                                 # a leg moves the strips closer than this to its side; in between it fades
MOST = 95.0                                                         # degrees
UP, DOWN = 22.0, 5.5                                                # how quickly the cloth rises and falls
HANGS = 0.55                                                        # part of the lift that the last piece gives back, so the hem hangs down
STREAM = 9.0                                                        # degrees at full speed on foot: the skirt streams a little

VARIABLES = '''
import unreal
edit, store, path = unreal.BlueprintEditorLibrary, unreal.EditorAssetLibrary, "%s"
mesh = unreal.load_asset("/Game/Elf/elf_bones")
if not store.does_asset_exist(path):
    maker = unreal.AnimBlueprintFactory()
    maker.set_editor_property("target_skeleton", mesh.get_editor_property("skeleton"))
    maker.set_editor_property("parent_class", unreal.AnimInstance)
    unreal.AssetToolsHelpers.get_asset_tools().create_asset(path.split("/")[-1], path.rsplit("/", 1)[0], unreal.AnimBlueprint, maker)
b = unreal.load_asset(path)
there = [str(n) for n in edit.list_member_variable_names(b)]
for n in ["Lift%%d" %% i for i in range(8)] + ["Pace"]:
    if n not in there:
        edit.add_member_variable(b, n, edit.get_basic_type_by_name("real"))
for i in range(8):
    if f"Turn{i}" not in there:
        edit.add_member_variable(b, f"Turn{i}", edit.get_struct_type(unreal.Rotator.static_struct()))
        edit.add_member_variable(b, f"Hem{i}", edit.get_struct_type(unreal.Rotator.static_struct()))
edit.compile_blueprint(b)
"variables ready"
''' % SKIRT
FINISH = '''
import unreal
edit, store = unreal.BlueprintEditorLibrary, unreal.EditorAssetLibrary
edit.compile_blueprint(unreal.load_asset("%s"))
mesh = unreal.load_asset("/Game/Elf/elf_bones")
mesh.set_editor_property("post_process_anim_blueprint", unreal.load_class(None, "%s.ABP_Skirt_C"))
[store.save_asset(p, only_if_is_dirty=False) for p in ("%s", "/Game/Elf/elf_bones")] + [str(mesh.get_editor_property("post_process_anim_blueprint").get_name())]
''' % (SKIRT, SKIRT, SKIRT)

vector = lambda v: "(`KismetMathLibrary.MakeVector` %.4f %.4f %.4f)" % tuple(v)


def biggest(parts):
    while len(parts) > 1:
        parts = [f"(`KismetMathLibrary.FMax` {parts[i]} {parts[i + 1]})" if i + 1 < len(parts) else parts[i] for i in range(0, len(parts), 2)]
    return parts[0]


def words():
    """The event that measures, and the graph that turns the bones. Her bones at rest give the numbers."""
    import ride
    rest, local = ride.rest, ride.local
    hips_at, hips = rest["pelvis"]
    inside = lambda v: hips.inv().apply(v)                            # a direction as the hip bone sees it
    side, back, down = inside([1, 0, 0]), inside([0, -1, 0]), inside([0, 0, -1])
    text = ["(event `self.BlueprintUpdateAnimation`", "  (params (DeltaTimeX))", "  (bind body (`self.GetOwningComponent`))",
            "  (bind owner (`self.GetOwningActor`))",
            "  (if (and (`KismetSystemLibrary.IsValid` body) (`KismetSystemLibrary.IsValid` owner))",
            "    (bind sits (`KismetMathLibrary.EqualEqual_NameName` (`SceneComponent.GetAttachSocketName` :`self` body) \"saddle\"))",
            "    (bind hips (`SceneComponent.GetSocketTransform` :`self` body :`InSocketName` \"pelvis\" :`TransformSpace` \"RTS_Component\"))",
            "    (bind pace (`KismetMathLibrary.FClamp` (/ (`KismetMathLibrary.VSizeXY` (`Actor.GetVelocity` :`self` owner)) 550.0) 0.0 1.2))"]
    points = [(b, s) for s in "lr" for b in ("calf", "foot", "ball")]
    for b, s in points:
        text.append(f"    (bind p_{b}_{s} (`KismetMathLibrary.InverseTransformLocation` hips (.location (`SceneComponent.GetSocketTransform` :`self` body :`InSocketName` \"{b}_{s}\" :`TransformSpace` \"RTS_Component\"))))")
        for n, axis in (("x", side), ("y", back), ("z", down)):
            text.append(f"    (bind {n}_{b}_{s} (`KismetMathLibrary.Dot_VectorVector` p_{b}_{s} {vector(axis)}))")
    graph, before = [], "Whole"
    for i, c in enumerate(ride.CHAINS):
        top = rest[f"train_{c}_01"][0]
        end = rest[f"train_{c}_04"][0]
        a = top - hips_at                                              # where the strip begins, from the hips: side, back, down
        x, y, z = a[0], -a[1], -a[2]
        lean = np.degrees(np.arctan2(-(end - top)[1], -(end - top)[2]))                      # how it leans to the back at rest
        middle = (top[0] + end[0]) / 2 - hips_at[0]
        behind = np.clip(y / (np.hypot(x, y) + 1e-6), 0, 1)
        if behind > .15:
            want = [f"(* (`KismetMathLibrary.MapRangeClamped` (`KismetMathLibrary.Abs` (- x_{b}_{s} {middle:.2f})) {WIDE[0]} {WIDE[1]} 1.0 0.0) "
                    f"(- (`KismetMathLibrary.DegAtan2` (+ (- y_{b}_{s} {y:.2f}) {ROOM[b]}) (`KismetMathLibrary.FMax` (- z_{b}_{s} {z:.2f}) 6.0)) {lean:.2f}))" for b, s in points]
            goal = f"(`KismetMathLibrary.FClamp` (+ {biggest(want)} 0.0) 0.0 {MOST})"
        else:
            goal = "0.0"
        text += [f"    (bind goal{i} (select `bool` sits :`true` 0.0 :`false` (`KismetMathLibrary.FMax` {goal} (* pace {STREAM * behind:.2f}))))",
                 f"    (set `self.Lift{i}` (`KismetMathLibrary.FInterpTo` (`self.Lift{i}`) goal{i} DeltaTimeX (select `bool` (> goal{i} (`self.Lift{i}`)) :`true` {UP} :`false` {DOWN})))",
                 f"    (set `self.Turn{i}` (`KismetMathLibrary.RotatorFromAxisAndAngle` {vector(side)} (* (`self.Lift{i}`) -1.0)))",
                 f"    (set `self.Hem{i}` (`KismetMathLibrary.RotatorFromAxisAndAngle` {vector(rest[f'train_{c}_03'][1].inv().apply([1, 0, 0]))} (* (`self.Lift{i}`) {HANGS})))"]
        for bone, value, name in ((f"train_{c}_01", f"Turn{i}", f"Strip{i}"), (f"train_{c}_04", f"Hem{i}", f"End{i}")):
            graph.append(f"  (bind {name} (`ModifyBone` :`ComponentPose` {before} :`BoneToModify` (struct :`BoneName` \"{bone}\") :`Rotation` (`self.{value}`) :`RotationMode` BMM_Additive :`RotationSpace` BCS_ParentBoneSpace :`TranslationMode` BMM_Ignore :`ScaleMode` BMM_Ignore))")
            before = name
    text[-1] += "))"
    whole = ["(animgraph `AnimGraph`", "  (bind Come (`LinkedInputPose`))", "  (bind Whole (`LocalToComponentSpace` :`LocalPose` Come))"] + graph
    whole += [f"  (bind Back (`ComponentToLocalSpace` :`ComponentPose` {before}))", "  (bind Root_0 (`Root` :`Result` Back)))"]
    return "\n".join(text), "\n".join(whole)


if __name__ == "__main__":
    not_playing()
    print(script(VARIABLES))
    event, graph = words()
    for tool, text in (("BlueprintToolsets.BlueprintDslToolset/Write", event), ("AnimBlueprintToolset.AnimBlueprintDslToolset/Write", graph)):
        answer = json.loads(use(tool, assetPath=SKIRT, dsl=text)[0])["returnValue"]
        print(tool.split(".")[0], answer.get("warnings") or "written")
    print(script(FINISH))
