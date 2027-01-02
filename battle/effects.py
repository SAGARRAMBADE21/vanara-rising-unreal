"""The battle, step 2: its particle effects, as a table. Runs from outside, after battle/bring.py: python battle/effects.py [name ...]   (about ten minutes for all; "names" only makes them empty)

Writes /Game/Battle/Effects with Unreal's own effect tool (NiagaraToolset_System). Every effect is made of parts; a part begins as one
of Unreal's two templates: a burst in all directions, or particles that hang in the air. Lengths in cm, times in seconds. Materials: Glow
(a point of light), Puff (a little cloud), both from battle/bring.py."""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "unreal"))
from call import not_playing, script, use

HOME, TOOL = "/Game/Battle/Effects", "NiagaraToolsets.NiagaraToolset_System/"
GREEN, GOLD, WHITE = (.25, 1.0, .40, 1.0), (1.0, .78, .32, 1.0), (1.0, 1.0, .88, 1.0)
DUST, BONE, DARK, EARTH = (.34, .29, .21, .55), (.72, .68, .56, .7), (.035, .03, .022, 1.0), (.20, .155, .10, .8)
# look, how many, lifetime, size (two pairs: streaks, width and length), radius of the start, speed, fall, drag, colour, lift of the start
EFFECTS = {
    "Hit": [("Glow", 30, (.16, .42), ((1.2, 9), (2.4, 30)), 5, (260, 980), -500, 3.5, GREEN), ("Glow", 14, (.22, .55), ((1.2, 5), (2.2, 15)), 5, (160, 620), -900, 2.0, GOLD), ("Glow", 1, (.10, .12), (110, 130), 0, (0, 1), 0, 0, WHITE),
            ("Puff", 7, (.30, .60), (22, 46), 8, (30, 130), 0, 3.0, BONE)],
    "Bone": [("Puff", 12, (.45, .95), (26, 62), 12, (40, 190), -60, 3.0, BONE), ("Puff", 18, (.5, 1.0), (1.6, 4.2), 8, (140, 460), -980, .4, BONE)],
    "Slam": [("Puff", 54, (.8, 1.9), (80, 190), 120, (160, 620), 30, 2.6, DUST), ("Puff", 46, (.7, 1.5), (3, 10), 90, (320, 980), -980, .2, EARTH), ("Glow", 26, (.2, .5), ((2, 14), (4, 46)), 60, (300, 1000), -700, 2.5, (1.0, .48, .14, 1.0)), ("Glow", 1, (.12, .14), (420, 460), 0, (0, 1), 0, 0, (1.0, .62, .25, .6))],
    "Step": [("Puff", 9, (.45, 1.0), (36, 78), 22, (30, 130), 10, 3.0, DUST)],
    "Rise": [("Puff", 30, (.7, 1.5), (40, 110), 40, (60, 300), 20, 2.4, EARTH), ("Glow", 24, (.5, 1.2), (2, 5), 45, (60, 260), 160, 1.5, (.35, 1.0, .22, 1.0))],
    "Ash": [("Glow", 46, (.8, 1.9), (1.6, 4.4), 55, (15, 90), 70, .8, GREEN), ("Puff", 16, (.8, 1.6), (30, 80), 45, (10, 60), 40, 1.5, (.16, .17, .13, .5))],
    "Blast": [("Glow", 44, (.2, .55), ((1.6, 12), (3.0, 40)), 6, (300, 1300), -500, 3.0, GREEN), ("Glow", 1, (.14, .16), (260, 300), 0, (0, 1), 0, 0, (.6, 1.0, .7, 1.0)), ("Puff", 12, (.5, 1.0), (30, 80), 14, (60, 260), 0, 3.0, DUST)],
    "Spark": [("rate", "Glow", 150, (.20, .55), (1.5, 4.0), 7, GREEN)],
    "Ember": [("rate", "Glow", 26, (.5, 1.1), (1.0, 2.4), 16, GREEN)]}
enums = {}


def tool(name, **given):
    for _ in range(90):
        try:
            return json.loads(use(TOOL + name, **given)[0]).get("returnValue")
        except SystemExit as error:                                               # Unreal is busy for a moment
            if "slow task" not in str(error):
                raise
            time.sleep(2)
    raise SystemExit("Unreal stayed busy")


def begin(name):
    """An empty effect, so that the blueprints can already name it."""
    tool("CreateNiagaraSystem", assetName=name, assetPath=HOME, templateSystem={"refPath": "/Niagara/DefaultAssets/Templates/Systems/RadialBurst.RadialBurst"})


def entry(enum, shown):
    """The inner name of a choice that the editor shows in words."""
    path = f"/Niagara/Enums/{enum}.{enum}"
    if path not in enums:
        enums[path] = json.loads(use("NiagaraToolsets.NiagaraToolset_Info/UEnum_Info", enum={"refPath": path})[0])["returnValue"]
    text = enums[path]
    rows = json.loads(text) if text.strip()[:1] in "[{" else text
    found = []

    def walk(x):
        if isinstance(x, dict):
            if any(isinstance(v, str) and v == shown for v in x.values()):
                found.extend(v for v in x.values() if isinstance(v, str) and "NewEnumerator" in v)
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    walk(rows)
    if not found:
        raise SystemExit(f"{enum} has no '{shown}': {text[:600]}")
    return {"struct": {"refPath": "/Script/NiagaraEditor.NiagaraExt_StackInputData_Enum"}, "value": {"enum": {"refPath": path}, "enumName": found[0] if "::" in found[0] else f"{enum}::{found[0]}", "displayName": shown}}


number = lambda v: {"struct": {"refPath": "/Script/Niagara.NiagaraFloat"}, "value": {"value": float(v)}}
whole = lambda v: {"struct": {"refPath": "/Script/Niagara.NiagaraInt32"}, "value": {"value": int(v)}}
pair = lambda v: {"struct": {"refPath": "/Script/CoreUObject.Vector2f"}, "value": {"x": float(v[0]), "y": float(v[1])}}
three = lambda *v: {"struct": {"refPath": "/Script/CoreUObject.Vector3f"}, "value": dict(zip("xyz", map(float, v)))}
colour = lambda v: {"struct": {"refPath": "/Script/CoreUObject.LinearColor"}, "value": dict(zip("rgba", map(float, v)))}


def make(name, parts):
    system = {"refPath": f"{HOME}/{name}.{name}"}
    for e in tool("GetSystemSummary", system=system)["emitters"]:
        tool("RemoveEmitter", emitterRef={"system": system, "emitterName": e["emitterName"]})
    for i, part in enumerate(parts):
        rate = part[0] == "rate"
        kind = "HangingParticulates" if rate else "OmnidirectionalBurst"
        label = f"Part{i}"
        tool("AddEmitter", system=system, templateEmitter={"refPath": f"/Niagara/DefaultAssets/Templates/Emitters/{kind}.{kind}"}, emitterName=label)

        def put(stage, module, names, value):
            tool("SetStackInputData", stackInputRef={"system": system, "emitterName": label, "scriptName": stage, "moduleName": module, "inputNameStack": [names] if isinstance(names, str) else names}, inputData=value)
        if rate:
            _, look, many, life, size, radius, tint = part
            put("EmitterUpdateScript", "SpawnRate", "SpawnRate", number(many))
            put("ParticleSpawnScript", "ShapeLocation", "Box Size", three(radius, radius, radius))
        else:
            look, many, life, size, radius, speed, fall, drag, tint = part
            put("EmitterUpdateScript", "SpawnBurst_Instantaneous", "Spawn Count", whole(many))
            put("ParticleSpawnScript", "ShapeLocation", "Sphere Radius", number(max(radius, .1)))
            put("ParticleSpawnScript", "AddVelocity", ["Velocity Speed", "Minimum"], number(speed[0]))
            put("ParticleSpawnScript", "AddVelocity", ["Velocity Speed", "Maximum"], number(speed[1]))
            put("ParticleSpawnScript", "AddVelocity", "Origin Offset", three(0, 0, 0))
            put("ParticleUpdateScript", "GravityForce", "Gravity", three(0, 0, fall))
            put("ParticleUpdateScript", "Drag", "Drag", number(drag))
        put("ParticleSpawnScript", "InitializeParticle", "Lifetime Min", number(life[0]))
        put("ParticleSpawnScript", "InitializeParticle", "Lifetime Max", number(life[1]))
        put("ParticleSpawnScript", "InitializeParticle", "Color", colour(tint))
        streaks = isinstance(size[0], tuple)
        if streaks:
            put("ParticleSpawnScript", "InitializeParticle", "Sprite Size Mode", entry("ENiagara_SizeScaleMode", "Random Non-Uniform"))
            put("ParticleSpawnScript", "InitializeParticle", "Sprite Size Min", pair(size[0]))
            put("ParticleSpawnScript", "InitializeParticle", "Sprite Size Max", pair(size[1]))
        else:
            put("ParticleSpawnScript", "InitializeParticle", "Uniform Sprite Size Min", number(size[0]))
            put("ParticleSpawnScript", "InitializeParticle", "Uniform Sprite Size Max", number(size[1]))
        values = {"Material": f"/Game/Battle/Looks/{look}.{look}"}
        if streaks:
            values["Alignment"] = "VelocityAligned"
        tool("SetRendererData", rendererRef={"system": system, "emitterName": label, "rendererIndex": 0}, rendererData={"propertyValues": json.dumps(values)})
    state = tool("GetSystemCompileState", system=system)
    print(name, len(parts), "parts:", {k: state.get(k) for k in ("aggregateStatus", "bHasErrors", "bHasWarnings")}, flush=True)


if __name__ == "__main__":
    not_playing()
    wanted = [n for n in EFFECTS if n in sys.argv[1:]] or list(EFFECTS)
    there = script("import unreal\nstr([str(a).split('.')[-1] for a in unreal.EditorAssetLibrary.list_assets('%s')])" % HOME)
    for n in EFFECTS:
        if f"'{n}'" not in there:
            begin(n)
    for n in [] if "names" in sys.argv else wanted:                                # Unreal compiles after every value: about 40 seconds for each part
        make(n, EFFECTS[n])
    print(script("import unreal\nunreal.EditorAssetLibrary.save_directory('%s', only_if_is_dirty=False, recursive=True)" % HOME))
