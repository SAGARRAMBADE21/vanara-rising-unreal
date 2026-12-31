"""Step 3, run inside the Unreal editor: the land's material (unreal/ground.hlsl) and its place on the land."""
import os

import unreal

HERE = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "unreal")
HOME = "/Game/Ground"
assets = unreal.EditorAssetLibrary
edit = unreal.MaterialEditingLibrary
Kind = unreal.CustomMaterialOutputType


def read(name):
    return open(os.path.join(HERE, name), encoding="utf8").read()


m = unreal.load_asset(HOME + "/Land")
if m:
    edit.delete_all_material_expressions(m)
else:
    m = unreal.AssetToolsHelpers.get_asset_tools().create_asset("Land", HOME, unreal.Material, unreal.MaterialFactoryNew())
m.set_editor_property("tangent_space_normal", False)


def node(kind, x, y, **values):
    n = edit.create_material_expression(m, kind, x, y)
    n.set_editor_properties(values)
    return n


def named(kind, key, name, **values):
    x = kind()
    x.set_editor_properties({key: name, **values})
    return x


PICTURES = {"Col": "Colours", "Nra": "Bumps", "CoverA": "cover_a", "CoverB": "cover_b", "CoverC": "cover_c", "Trace": "trace"}
sums = node(unreal.MaterialExpressionCustom, -400, 0, code=read("ground.hlsl"), preamble=read("snow.hlsl") + read("ground_parts.hlsl"), description="Surface of the land",
            output_type=Kind.CMOT_FLOAT3, inputs=[named(unreal.CustomInput, "input_name", n) for n in ("P", "N", *PICTURES)],
            additional_outputs=[named(unreal.CustomOutput, "output_name", "Bump", output_type=Kind.CMOT_FLOAT3), named(unreal.CustomOutput, "output_name", "Rest", output_type=Kind.CMOT_FLOAT2)])
near = node(unreal.MaterialExpressionTruncateLWC, -900, -300)
edit.connect_material_expressions(node(unreal.MaterialExpressionWorldPosition, -1100, -300), "", near, "")
metres = node(unreal.MaterialExpressionMultiply, -700, -300, const_b=0.01)
edit.connect_material_expressions(near, "", metres, "A")
edit.connect_material_expressions(metres, "", sums, "P")
edit.connect_material_expressions(node(unreal.MaterialExpressionVertexNormalWS, -900, -150), "", sums, "N")
types = unreal.MaterialSamplerType
objects = {}
for i, (name, asset) in enumerate(PICTURES.items()):
    n = node(unreal.MaterialExpressionTextureObject, -900, i * 150, texture=unreal.load_asset(f"{HOME}/{asset}"),
             sampler_type=types.SAMPLERTYPE_COLOR if name == "Col" else types.SAMPLERTYPE_LINEAR_COLOR)
    edit.connect_material_expressions(n, "", sums, name)
    objects[name] = n
edit.connect_material_property(sums, "return", unreal.MaterialProperty.MP_BASE_COLOR)
edit.connect_material_property(sums, "Bump", unreal.MaterialProperty.MP_NORMAL)
for x, (flags, slot) in enumerate((((True, False), unreal.MaterialProperty.MP_ROUGHNESS), ((False, True), unreal.MaterialProperty.MP_AMBIENT_OCCLUSION))):
    k = node(unreal.MaterialExpressionComponentMask, -100, 200 + 120 * x, r=flags[0], g=flags[1], b=False, a=False)
    edit.connect_material_expressions(sums, "Rest", k, "")
    edit.connect_material_property(k, "", slot)
edit.connect_material_property(node(unreal.MaterialExpressionConstant, -100, 450, r=0.35), "", unreal.MaterialProperty.MP_SPECULAR)
# where the grass and low plants of grass.py grow
WAVY = """float2 g = P.xy / 5.5 + 40.3, i = floor(g), f = frac(g); f = f * f * (3 - 2 * f);
#define VR_H(q) frac(sin(dot(q, float2(127.1, 311.7))) * 43758.5453)
float wave = lerp(lerp(VR_H(i), VR_H(i + float2(1, 0)), f.x), lerp(VR_H(i + float2(0, 1)), VR_H(i + float2(1, 1)), f.x), f.y);
return saturate(GROUND) * lerp(0.78, 1, smoothstep(0.25, 0.65, wave));"""                       # thicker and thinner places, 5 to 6 m wide
PLACES = {"Meadow": "b.g + 0.6 * b.b", "Woodland": WAVY.replace("GROUND", "b.r + b.a + 0.35 * c.g"),
          "Rough": "(a.w * 0.8 + a.z * 0.5 + c.g * 0.6 + b.b * 0.3) * smoothstep(800, 660, P.z)", "Flowers": "c.a", "Beach": "c.r"}
PATCH = "(Trace.SampleLevel(TraceSampler, at, 0).w + 0.35 * (Trace.SampleLevel(TraceSampler, at * 7.3, 0).w - 0.5))"   # each tall plant has its own patches
# The larger plants stand in clumps: places about 6 m apart, each led by one kind, with a second kind in between; some stay empty. Numbers: share of the clumps, and the ground the kind likes
CLUMPS = {"Castor": (0.06, "b.r + 0.5 * b.b + 0.5 * c.g"), "Senna": (0.07, "b.r + 0.4 * b.g + 0.5 * c.g"), "Taro": (0.10, "b.r + b.a"), "Shrubs": (0.14, "b.r + b.a + 0.5 * b.b"),
          "Ferns": (0.15, "0.8 * b.r + b.a + c.g"), "Shade": (0.11, "0.5 * b.r + b.a"), "Rosettes": (0.10, "b.r + b.a + 0.4 * c.g"), "Nettles": (0.09, "b.r + 0.6 * b.b + 0.2 * b.g")}
CLUMP = """float most = 0; float2 g = P.xy / 6.4;
for (int j = 0; j < 9; j++) {
    float2 q = floor(g) + float2(j % 3 - 1, j / 3 - 1);
    float4 h = frac(sin(float4(dot(q, float2(127.1, 311.7)), dot(q, float2(269.5, 183.3)), dot(q, float2(419.2, 371.9)), dot(q, float2(57.3, 91.7)))) * 43758.5453);
    float second = frac(h.z * 7.31 + h.w * 3.17), r = lerp(0.36, 0.88, h.w);
    float on = h.z >= LOW && h.z < HIGH ? 1 : second >= LOW && second < HIGH && h.z < 0.82 ? 0.3 : 0;
    most = max(most, on * smoothstep(r, r * 0.62, length(g - q - 0.12 - 0.76 * h.xy)));
}
float full = smoothstep(0.30, 0.55, PATCH);
most *= smoothstep(5, 9, length(P.xy - float2(737.0, 583.0)));                     // no tall clump in front of the place where the game starts (unreal/walk.py)
return saturate((GROUND) * (1 - c.a) * most * lerp(0.75, 1, full));"""
low = 0.0
for k, (share, ground) in CLUMPS.items():
    PLACES[k] = CLUMP.replace("LOW", f"{low:.3f}").replace("HIGH", f"{low + share:.3f}").replace("GROUND", ground)
    low += share
kinds = {k: unreal.load_asset("/Game/Plants/" + k) for k in PLACES if assets.does_asset_exist("/Game/Plants/" + k)}
if kinds:
    out = node(unreal.MaterialExpressionLandscapeGrassOutput, 100, 700, grass_types=[named(unreal.GrassInput, "name", k, grass_type=g) for k, g in kinds.items()])
    for i, k in enumerate(kinds):
        amount = node(unreal.MaterialExpressionCustom, -400, 700 + i * 150, description=k, output_type=Kind.CMOT_FLOAT1, inputs=[named(unreal.CustomInput, "input_name", n) for n in ("P", "CoverA", "CoverB", "CoverC", "Trace")],
                      code="float2 at = (P.xy + 2032.5) / 4096;\nfloat4 a = CoverA.SampleLevel(CoverASampler, at, 0), b = CoverB.SampleLevel(CoverBSampler, at, 0), c = CoverC.SampleLevel(CoverCSampler, at, 0);\n" + (PLACES[k] if "return" in PLACES[k] else "return saturate(" + PLACES[k] + ");").replace("PATCH", PATCH))
        edit.connect_material_expressions(metres, "", amount, "P")
        for n in ("CoverA", "CoverB", "CoverC", "Trace"):
            edit.connect_material_expressions(objects[n], "", amount, n)
        if not edit.connect_material_expressions(amount, "", out, k):
            raise RuntimeError("grass output not connected: " + k)
edit.recompile_material(m)
assets.save_loaded_asset(m)
for land in unreal.get_editor_subsystem(unreal.LandscapeEditorSubsystem).get_landscapes():
    if land.get_actor_label() == "Land":               # the valley mouth has a material of its own
        land.set_editor_property("landscape_material", m)
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
"done"
