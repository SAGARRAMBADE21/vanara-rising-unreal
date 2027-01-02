"""The battle, step 1, run inside the Unreal editor: the war-mode princess, her weapons, the light trails and all materials.

    python unreal/call.py battle/bring.py      again after every change; only files that changed are read again

Reads ../sources/warrior/*.glb (figure/war_bones.py, figure/war_arms.py, battle/trails.py) and Saved/warrior/Princess.json
(figure/war_moves.py). Writes /Game/Battle only. The colours of princess, sword, bow and arrow lie in the two sets of picture
places (red, green; blue, roughness; a roughness above 1 means metal). Needs the monsters (figure/monster.py) and the elf (figure/elf.py)."""
import json
import os

import unreal

HOME = "/Game/Battle"
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
store, edit = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
P = unreal.MaterialProperty
faulty = []
STILL = ["sword", "crescent", "bow", "arrow", "trail_SlashA", "trail_SlashB", "trail_SlashC", "trail_UndeadSweep", "trail_GhoulClaw"]


def bring(name, folder, moving):
    """A model; the time of its file is written on it, so only a changed file is read again."""
    source = os.path.abspath(os.path.join(ROOT, f"../sources/warrior/{name}.glb"))
    kind = unreal.SkeletalMesh if moving else unreal.StaticMesh
    stamp, find = str(os.path.getmtime(source)), lambda: next((a for a in map(store.load_asset, store.list_assets(folder)) if isinstance(a, kind)), None) if store.does_directory_exist(folder) else None
    if find() and store.get_metadata_tag(find(), "source") == stamp:
        return find()
    if not moving and store.does_directory_exist(folder):                                  # over its own material of the same name Unreal silently keeps the old shape; princess.py, foes.py and rules.py must follow
        store.delete_directory(folder)
    assets = unreal.InterchangeGenericAssetsPipeline()
    assets.mesh_pipeline.set_editor_properties(dict(import_static_meshes=not moving, import_skeletal_meshes=moving, create_physics_asset=moving))
    assets.common_meshes_properties.set_editor_properties(dict(recompute_normals=False, recompute_tangents=True))
    stack = unreal.InterchangePipelineStackOverride()
    stack.add_pipeline(assets)
    stack.add_pipeline(unreal.load_asset("/Interchange/Pipelines/DefaultGLTFPipeline"))
    task = unreal.AssetImportTask()
    task.filename, task.destination_path, task.options = source, folder, stack
    task.automated = task.replace_existing = True
    tools.import_asset_tasks([task])
    store.set_metadata_tag(find(), "source", stamp)
    return find()


def join(source, pin, goal, name=None):
    """Connects two nodes, or a node with the material. Unreal only answers False when a connector has another name; here that is an error."""
    if not (edit.connect_material_property(source, pin, goal) if name is None else edit.connect_material_expressions(source, pin, goal, name)):
        raise RuntimeError(f"no connection from {source.get_name()} {pin!r} to {goal} {name or ''}")


def material(name, code, inputs=(), blend=None, unlit=False, sides=False, opacity=False, pictures=(), skin=True):
    """A material whose look is a few lines of HLSL. code returns float4: colour and roughness, or colour and how much is there.
    inputs: numbers and colours that can be changed from outside. A lit material also gets Flash (light) and Gone (0-1, it crumbles)."""
    path = f"{HOME}/Looks/{name}"
    m = store.load_asset(path) if store.does_asset_exist(path) else tools.create_asset(name, HOME + "/Looks", unreal.Material, unreal.MaterialFactoryNew())
    edit.delete_all_material_expressions(m)
    m.set_editor_properties(dict(two_sided=sides, blend_mode=blend or unreal.BlendMode.BLEND_OPAQUE, shading_model=unreal.MaterialShadingModel.MSM_UNLIT if unlit else unreal.MaterialShadingModel.MSM_DEFAULT_LIT))
    for use in ([unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH, unreal.MaterialUsage.MATUSAGE_NANITE] if skin and not unlit else [unreal.MaterialUsage.MATUSAGE_NIAGARA_SPRITES] if unlit else []):
        edit.set_base_material_usage(m, use)
    own = edit.create_material_expression(m, unreal.MaterialExpressionCustom, -500, 0)
    rows, nodes = [], []

    def feed(label, node, pin=""):
        row = unreal.CustomInput()
        row.set_editor_property("input_name", label)
        rows.append(row)
        nodes.append((label, node, pin))
    for k in range(2):
        uv = edit.create_material_expression(m, unreal.MaterialExpressionTextureCoordinate, -900, 120 * k)
        uv.set_editor_property("coordinate_index", k)
        feed(f"UV{k}", uv)
    feed("Time", edit.create_material_expression(m, unreal.MaterialExpressionTime, -900, 260))
    feed("Place", edit.create_material_expression(m, unreal.MaterialExpressionLocalPosition, -900, 340) if hasattr(unreal, "MaterialExpressionLocalPosition") else edit.create_material_expression(m, unreal.MaterialExpressionWorldPosition, -900, 340))
    for i, (label, value) in enumerate(inputs):
        node = edit.create_material_expression(m, unreal.MaterialExpressionVectorParameter if isinstance(value, tuple) else unreal.MaterialExpressionScalarParameter, -900, 440 + 130 * i)
        node.set_editor_property("parameter_name", label)
        node.set_editor_property("default_value", unreal.LinearColor(*value) if isinstance(value, tuple) else value)
        feed(label, node)
    for i, (label, picture) in enumerate(pictures):
        node = edit.create_material_expression(m, unreal.MaterialExpressionTextureSample, -1300, 300 * i)
        node.set_editor_property("texture", unreal.load_asset(picture))
        feed(label, node, "RGB")
    if unlit:
        feed("Point", edit.create_material_expression(m, unreal.MaterialExpressionParticleColor, -1300, 700))
        if "Alpha" in code:
            feed("Alpha", nodes[-1][1], "A")
    own.set_editor_properties(dict(code=code, output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT4, inputs=rows, description=name))
    for label, node, pin in nodes:
        join(node, pin, own, label)

    def part(source, **channels):
        node = edit.create_material_expression(m, unreal.MaterialExpressionComponentMask, -200, 100 * len(channels))
        node.set_editor_properties({c: c in channels for c in "rgba"})
        join(source, "", node, "")
        return node

    def seen(source):
        """Light of its own must keep up with a sun as bright as in nature: 1 is white in the finished picture, whatever the exposure."""
        node = edit.create_material_expression(m, unreal.MaterialExpressionEyeAdaptationInverse, 300, 900)
        join(source, "", node, "LightValueInput")
        join(node, "", P.MP_EMISSIVE_COLOR)
    colour, rest = part(own, r=1, g=1, b=1), part(own, a=1)
    if unlit:
        seen(colour)
        join(rest, "", P.MP_OPACITY)
    else:
        join(colour, "", P.MP_BASE_COLOR)
        split = edit.create_material_expression(m, unreal.MaterialExpressionCustom, 0, 300)                                 # a roughness above 1 is metal
        row = unreal.CustomInput()
        row.set_editor_property("input_name", "R")
        split.set_editor_properties(dict(code="return float2(R > 1 ? R - 1 : R, R > 1 ? 1 : 0);", output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT2, inputs=[row]))
        join(rest, "", split, "R")
        for channel, goal in (("r", P.MP_ROUGHNESS), ("g", P.MP_METALLIC)):
            join(part(split, **{channel: 1}), "", goal)
        glow = edit.create_material_expression(m, unreal.MaterialExpressionCustom, 0, 600)
        named = []
        for label, value in (("Flash", (0., 0., 0., 0.)), ("Gone", 0.0), ("Edge", (.25, 1.6, .35, 1.))):
            node = edit.create_material_expression(m, unreal.MaterialExpressionVectorParameter if isinstance(value, tuple) else unreal.MaterialExpressionScalarParameter, -300, 620 + 150 * len(named))
            node.set_editor_property("parameter_name", label)
            node.set_editor_property("default_value", unreal.LinearColor(*value) if isinstance(value, tuple) else value)
            named.append((label, node, ""))
        named.append(("Place", nodes[3][1], ""))
        rows = []
        for label, _, _ in named:
            row = unreal.CustomInput()
            row.set_editor_property("input_name", label)
            rows.append(row)
        crumble = "float3 q = Place * .09; float n = 0, a = .5; for (int i = 0; i < 4; i++) { float3 c = floor(q), f = frac(q); f = f * f * (3 - 2 * f); float s = 0; for (int k = 0; k < 8; k++) { float3 o = float3(k & 1, (k >> 1) & 1, k >> 2); float3 h = frac((c + o) * float3(.1031, .1030, .0973)); h += dot(h, h.yxz + 33.33); float3 w = lerp(1 - f, f, o); s += frac((h.x + h.y) * h.z) * w.x * w.y * w.z; } n += a * s; a *= .5; q *= 2.1; }\n"
        glow.set_editor_properties(dict(code=crumble + "float d = n * 1.06 - Gone; return float4(Flash.rgb + (Gone > .001 ? Edge.rgb * 5 * saturate(1 - d * 26) * saturate(d * 400 + 1) : 0), d > 0 || Gone < .001 ? 1 : 0);",
                                        output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT4, inputs=rows))
        for label, node, pin in named:
            join(node, pin, glow, label)
        seen(part(glow, r=1, g=1, b=1))
        if opacity:
            join(part(glow, a=1), "", P.MP_OPACITY_MASK)
    edit.recompile_material(m)
    store.save_loaded_asset(m, only_if_is_dirty=False)
    if not edit.get_statistics(m).num_pixel_shader_instructions:                                                  # Unreal says nothing when the lines are wrong
        faulty.append(name)
    return m


PAINT = "return float4(pow(saturate(float3(UV0, UV1.x)), 2.2), UV1.y);"
# the light that runs along a blade's path. u: time within the stroke, v: from the handle to the tip
TRAIL = '''float u = UV0.x, v = UV0.y;
float age = (Now - u) / Tail;
float there = age > 0 && age < 1 ? 1 : 0;
float2 q = float2(u * 26 - Time * 3, v * 7);
float n = 0, a = .55;
for (int i = 0; i < 3; i++) { float2 c = floor(q), f = frac(q); f = f * f * (3 - 2 * f); float4 h = frac(sin(float4(dot(c, float2(127.1, 311.7)), dot(c + float2(1, 0), float2(127.1, 311.7)), dot(c + float2(0, 1), float2(127.1, 311.7)), dot(c + 1, float2(127.1, 311.7)))) * 43758.5453); n += a * lerp(lerp(h.x, h.y, f.x), lerp(h.z, h.w, f.x), f.y); a *= .5; q = q * float2(1.6, 2.1); }
float fade = pow(1 - saturate(age), 1.6);
float body = smoothstep(.0, .75, v) * smoothstep(0, .05, 1.0 - v);
float torn = smoothstep(age * .95 - .25, age * .95 + .15, n);
float edge = exp(-pow((v - .93) * 15, 2)) * pow(1 - saturate(age * 1.5), 1.2);
float front = exp(-age * 9) * body;
float s = there * (body * fade * torn * .55 + edge * 1.3 + front * .8);
return float4(lerp(Tint.rgb, float3(1, 1, .92), saturate(edge * .9 + front * .6)) * s * Power, saturate(s));'''
RING = '''float2 p = UV0 * 2 - 1; float r = length(p), t = saturate(Now), w = atan2(p.y, p.x);
float n = .5 + .5 * sin(w * 9 + sin(w * 23) * 1.7) ; float R = pow(t, .45) * .94;
float ring = exp(-pow((r - R) * (26 - 16 * t), 2)), back = smoothstep(R - .5, R, r) * step(r, R) * (.35 + .65 * n);
float s = (ring * 1.3 + back * .55) * pow(1 - t, 1.4) * step(r, 1);
return float4(Tint.rgb * s * Power, saturate(s));'''
GLOW = '''float2 p = UV0 * 2 - 1; float r = length(p); float s = pow(saturate(1 - r), 2.2) + .5 * exp(-r * r * 30);
return float4(Point.rgb * Tint.rgb * s * Power * Alpha, saturate(s * Alpha));'''
PUFF = '''float2 p = UV0 * 2 - 1; float r = length(p); float2 q = UV0 * 4 + Point.r * 9 + Alpha * 3; float n = 0, a = .5;
for (int i = 0; i < 4; i++) { float2 c = floor(q), f = frac(q); f = f * f * (3 - 2 * f); float4 h = frac(sin(float4(dot(c, float2(127.1, 311.7)), dot(c + float2(1, 0), float2(127.1, 311.7)), dot(c + float2(0, 1), float2(127.1, 311.7)), dot(c + 1, float2(127.1, 311.7)))) * 43758.5453); n += a * lerp(lerp(h.x, h.y, f.x), lerp(h.z, h.w, f.x), f.y); a *= .5; q = q * 2.05 + 3; }
float s = smoothstep(.15, .75, n + .35 - r * .9) * Alpha;
return float4(Point.rgb * Tint.rgb * (.55 + .6 * n) * Power, saturate(s));'''
LIGHT = "float3 c = Tint.rgb * Power; return float4(c, 1);"


def movement(folder, name, mesh, data, rows):
    path = f"{folder}/{name}"
    if store.does_asset_exist(path):
        anim = unreal.load_asset(path)
    else:
        maker = unreal.AnimSequenceFactory()
        maker.set_editor_property("target_skeleton", mesh.get_editor_property("skeleton"))
        maker.set_editor_property("preview_skeletal_mesh", mesh)
        anim = tools.create_asset(name, folder, unreal.AnimSequence, maker)
    c = anim.get_editor_property("controller")
    c.open_bracket("battle")
    c.set_frame_rate(unreal.FrameRate(data["fps"], 1))
    c.set_number_of_frames(unreal.FrameNumber(len(rows) - 1))
    for i, bone in enumerate(data["bones"]):
        c.add_bone_curve(bone)
        c.set_bone_track_keys(bone, [unreal.Vector(*r[i][:3]) for r in rows], [unreal.Quat(*r[i][3:]) for r in rows], [unreal.Vector(1, 1, 1)] * len(rows))
    c.close_bracket()
    store.save_loaded_asset(anim, only_if_is_dirty=False)


def main():
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        return "nothing was changed: the game is running"
    masked, light, air = unreal.BlendMode.BLEND_MASKED, unreal.BlendMode.BLEND_ADDITIVE, unreal.BlendMode.BLEND_TRANSLUCENT
    looks = dict(
        Painted=material("Painted", PAINT), PaintedGone=material("PaintedGone", PAINT, blend=masked, opacity=True),
        Ghoul=material("Ghoul", "return float4(Look, lerp(.62, .9, saturate(Look.g * 1.3)));", pictures=[("Look", "/Game/Monsters/Ghoul/GhoulColor")]),
        GhoulGone=material("GhoulGone", "return float4(Look, lerp(.62, .9, saturate(Look.g * 1.3)));", pictures=[("Look", "/Game/Monsters/Ghoul/GhoulColor")], blend=masked, opacity=True),
        Trail=material("Trail", TRAIL, [("Now", 0.5), ("Tail", 0.5), ("Power", 4.0), ("Tint", (.20, 1.0, .38, 1.0))], light, True, True),
        Ring=material("Ring", RING, [("Now", 0.3), ("Power", 2.6), ("Tint", (.9, .55, .25, 1.0))], light, True, True),
        Glow=material("Glow", GLOW, [("Power", 5.0), ("Tint", (1.0, 1.0, 1.0, 1.0))], light, True, True),
        Puff=material("Puff", PUFF, [("Power", 0.85), ("Tint", (1.0, 1.0, 1.0, 1.0))], air, True, True),
        Light=material("Light", LIGHT, [("Power", 1.6), ("Tint", (.25, 1.0, .45, 1.0))], None, True, True))
    she = bring("warrior_bones", HOME + "/War", True)
    bones = she.get_editor_property("skeleton")
    bones.set_editor_property("compatible_skeletons", [unreal.load_asset("/Game/Characters/Mannequins/Meshes/SK_Mannequin")])
    bones.set_editor_property("use_retarget_modes_from_compatible_skeleton", True)
    nanite = she.get_editor_property("nanite_settings")
    nanite.enabled = True
    she.set_editor_property("nanite_settings", nanite)
    steel = f"{HOME}/Looks/PaintedMetal"                                                                         # her metal parts have a slot of their own
    metal = material("PaintedMetal", "return float4(pow(saturate(float3(UV0, UV1.x)), 2.2), 1 + UV1.y);")
    wear = {"War": looks["Painted"], "WarMetal": metal, "ElfFace": unreal.load_asset("/Game/Elf/FaceSkin"), "ElfSkin": unreal.load_asset("/Game/Elf/NeckSkin")}
    slots = list(she.get_editor_property("materials"))
    for s in slots:
        s.set_editor_property("material_interface", wear[str(s.get_editor_property("material_slot_name"))])
    she.set_editor_property("materials", slots)
    data = json.load(open(os.path.join(ROOT, "Saved/warrior/Princess.json")))
    for n, rows in data["moves"].items():
        movement(HOME + "/War", n, she, data, rows)
    told = {}
    for name in STILL:
        m = bring(name, f"{HOME}/Arms/{name}", False)
        if name != "crescent":
            m.set_material(0, looks["Trail"] if name.startswith("trail") else looks["Painted"])
        n = m.get_editor_property("nanite_settings")
        n.enabled = name != "arrow" and not name.startswith("trail")                                             # Nanite does not draw light that one looks through
        m.set_editor_property("nanite_settings", n)
        box = m.get_bounds().box_extent
        told[name] = [m.get_path_name(), round(box.x), round(box.y), round(box.z)]
    store.save_directory(HOME, only_if_is_dirty=False, recursive=True)
    return dict(faulty_materials=faulty, she=[a.split(".")[-1] for a in store.list_assets(HOME + "/War")], arms=told, looks=[a.split(".")[-1] for a in store.list_assets(HOME + "/Looks")])


main()
