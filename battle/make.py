"""Small helpers for the battle's blueprints (not run by itself): assets, variables, parts, and the text of the logic."""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "unreal"))
from call import not_playing, script, use

HOME = "/Game/Battle"
BLUE, ANIM = "BlueprintToolsets.BlueprintDslToolset/", "AnimBlueprintToolset.AnimBlueprintDslToolset/"
COMMON = '''
import unreal
edit, store = unreal.BlueprintEditorLibrary, unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
names, bench = unreal.SubobjectDataBlueprintFunctionLibrary, unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
def blueprint(path, parent, skeleton=None):
    if not store.does_asset_exist(path):
        maker = unreal.AnimBlueprintFactory() if skeleton else unreal.BlueprintFactory()
        if skeleton:
            maker.set_editor_property("target_skeleton", unreal.load_asset(skeleton).get_editor_property("skeleton"))
        maker.set_editor_property("parent_class", parent)
        tools.create_asset(path.split("/")[-1], path.rsplit("/", 1)[0], unreal.AnimBlueprint if skeleton else unreal.Blueprint, maker)
    return unreal.load_asset(path)
def variables(b, **kinds):
    there = [str(n) for n in edit.list_member_variable_names(b)]
    for n, k in kinds.items():
        if n in there:
            continue
        if k in ("vector", "transform", "rotator"):
            k = edit.get_struct_type({"vector": unreal.Vector, "transform": unreal.Transform, "rotator": unreal.Rotator}[k].static_struct())
        elif isinstance(k, str):
            k = edit.get_basic_type_by_name(k)
        else:
            k = edit.get_object_reference_type(k)
        edit.add_member_variable(b, n, k)
    for n in kinds:
        edit.set_blueprint_variable_instance_editable(b, n, True)                                  # so that check/battle.py can set them
    edit.compile_blueprint(b)
def parts(b, *wanted):
    """Components: (name, class, the one it hangs on)."""
    known = {str(names.get_variable_name(names.get_data(h))): h for h in bench.k2_gather_subobject_data_for_blueprint(b)}
    for name, kind, home in wanted:
        if name not in known:
            handle, why = bench.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=known[home], new_class=kind, blueprint_context=b))
            bench.rename_subobject(handle, unreal.Text(name))
            known[name] = handle
    edit.compile_blueprint(b)
def part(b, name):
    for h in bench.k2_gather_subobject_data_for_blueprint(b):
        d = names.get_data(h)
        if str(names.get_variable_name(d)) == name:
            return names.get_object_for_blueprint(d, b)
def still(name):
    return next(a for a in map(store.load_asset, store.list_assets("/Game/Battle/Arms/" + name)) if isinstance(a, unreal.StaticMesh))
default = lambda path: unreal.get_default_object(edit.generated_class(unreal.load_asset(path)))
def keep(*paths):
    for p in paths:
        edit.compile_blueprint(unreal.load_asset(p))
        store.save_asset(p, only_if_is_dirty=False)
    return [p.split("/")[-1] for p in paths]
'''


def patient(work):
    """Does it again while Unreal is busy, for example with new models."""
    for _ in range(40):
        try:
            return work()
        except SystemExit as why:
            if "slow task" not in str(why):
                raise
            time.sleep(3)
    raise SystemExit("Unreal stays busy")


def inside(text):
    answer = patient(lambda: script(COMMON + text))
    print(answer[:600])
    return answer


def write(path, text, kind=BLUE):
    answer = json.loads(patient(lambda: use(kind + "Write", assetPath=path, dsl=text))[0])["returnValue"]
    told = [w for w in (answer.get("warnings") or []) if "omitted" not in str(w).lower() and "kept" not in str(w).lower()]
    print("  ", path.split("/")[-1], told or "written")


def still_path(name):
    """The name that the import gave a model."""
    text = script(COMMON + f'still("{name}").get_path_name()')
    return json.loads(text)["returnValue"].strip("'\"")


# words that are used often in the logic
SOUNDS = False                                                # the owner set the sounds aside on 2 January; True and a new run of foes.py, princess.py, rules.py bring them back
NAMES = json.loads((Path(__file__).resolve().parent / "sounds.json").read_text())


def sound(name, place=None, loud=1.0, pitch=(.94, 1.06), far="Near", owner=None):
    """Plays a sound at a place (None: everywhere). Of several variants (name1, name2 ...) one is picked by chance, each time a little higher or lower."""
    if not SOUNDS:
        return "_"                                                                  # a statement that does nothing
    kinds = [n for n in NAMES if n == name or (n.startswith(name) and n[len(name):].isdigit())]
    path = lambda n: f'"{HOME}/Sounds/{n}.{n}"'
    if len(kinds) > 1:
        one = f"(select `int` (`KismetMathLibrary.RandomInteger` {len(kinds)}) " + " ".join(f":`{i}` {path(n)}" for i, n in enumerate(kinds)) + ' :!type "SoundBase Object Reference")'
    else:
        one = path(kinds[0])
    tune = f"(`KismetMathLibrary.RandomFloatInRange` {pitch[0]} {pitch[1]})"
    if place is None:
        return f"(`GameplayStatics.PlaySound2D` {one} {loud} {tune})"
    return f'(`GameplayStatics.PlaySoundAtLocation` {one} {place} (struct) {loud} {tune} 0.0 "{HOME}/Sounds/{far}.{far}")'


V = "KismetMathLibrary."
play = lambda who, anim, rate=1.0, loops=1, fade=.12, out=.22: f'(`AnimInstance.PlaySlotAnimationAsDynamicMontage` (`SkeletalMeshComponent.GetAnimInstance` {who}) "{anim}" "DefaultSlot" {fade} {out} {rate} {loops} -1.0 0.0)'
effect = lambda name, place, turn="(struct)", size="(1 1 1)": f'(`NiagaraFunctionLibrary.SpawnSystemAtLocation` "/Game/Battle/Effects/{name}.{name}" {place} {turn} {size} true true "None" true)'
