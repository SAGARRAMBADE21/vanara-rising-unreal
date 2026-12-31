"""The test spot, run inside the Unreal editor after grass.py and trees.py: small plants bend away from the figure and swing back behind it.
The plants get copies of their materials in /Game/Corner/Bend, so the valley's plants stay as they are. Where the figure is, stands in the collection "Figure";
the small actor made by corner/bend_actor.py writes it every frame: Now, and two points that follow it later, so that a plant rises slowly after the figure has passed."""
import json
import os
import re

import unreal

HOME = "/Game/Corner/Bend"
assets, tools, edit = unreal.EditorAssetLibrary, unreal.AssetToolsHelpers.get_asset_tools(), unreal.MaterialEditingLibrary
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
if not unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_path_name().startswith("/Game/Maps/Corner"):
    raise RuntimeError("wrong level")
CODE = """
// P: this point, O: the foot of the plant, A B C: the feet of the figure now, a little and a little more ago; A.w its speed. All in centimetres
float h = max(0, P.z - O.z), most = 0;
float2 way = 0;
float4 F[3] = {A, B, C};
float W[3] = {1, 0.85, 0.5};
for (int i = 0; i < 3; i++)
{
    float2 d = O.xy - F[i].xy;
    float far = max(length(d), 1), on = saturate(1 - far / 130);
    on = on * on * (3 - 2 * on) * W[i] * smoothstep(230, 120, abs(O.z - F[i].z));
    way += d / far * on;
    most = max(most, on);
}
way /= max(length(way), 0.001);
float swing = sin(T * 13 + O.x * 0.05) * 0.16 * saturate(A.w / 300);
float lean = most * (1.1 + swing) * saturate(h / 35), low = min(h, 90);              // tall plants bend in their lowest 90 cm, their stems do not fold
float3 o = float3(way * low * sin(lean), -low * (1 - cos(lean)));
float3 q = P + o - A.xyz;                                                              // and no leaf goes through the body
float gap = max(length(q.xy), 1);
o.xy += q.xy / gap * max(0, 44 - gap) * smoothstep(4, 25, h) * smoothstep(205, 175, q.z) * smoothstep(-60, 0, q.z);
return o;
"""
path = HOME + "/Figure"
figure = unreal.load_asset(path) if assets.does_asset_exist(path) else tools.create_asset("Figure", HOME, unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew())
if len(figure.get_editor_property("vector_parameters")) != 4:
    rows = []
    for n in ("Now", "Soon", "Late", "Nowhere"):
        v = unreal.CollectionVectorParameter()
        v.set_editor_properties(dict(parameter_name=n, default_value=unreal.LinearColor(0, 0, 0 if n == "Nowhere" else -1000000, 0)))
        rows.append(v)
    figure.set_editor_property("vector_parameters", rows)
    zero = unreal.CollectionScalarParameter()
    zero.set_editor_properties(dict(parameter_name="Nothing", default_value=0.0))
    figure.set_editor_property("scalar_parameters", [zero])
    assets.save_loaded_asset(figure)


def bent(m):
    """The master material of a plant with the bending added to its wind."""
    node = lambda kind, x, y, **v: (lambda e: (e.set_editor_properties(v), e)[1])(edit.create_material_expression(m, kind, x, y))
    slot = unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET
    old, pin = edit.get_material_property_input_node(m, slot), edit.get_material_property_input_node_output_name(m, slot)
    inputs = []
    for n in "POABCT":
        i = unreal.CustomInput()
        i.set_editor_property("input_name", n)
        inputs.append(i)
    c = node(unreal.MaterialExpressionCustom, 1500, 1500, code=CODE, inputs=inputs, output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT3, description="Bends away from the figure")
    foot = node(unreal.MaterialExpressionTransformPosition, 1200, 1600, transform_source_type=unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_INSTANCE, transform_type=unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_WORLD)
    edit.connect_material_expressions(node(unreal.MaterialExpressionConstant3Vector, 1000, 1600, constant=unreal.LinearColor(0, 0, 0, 0)), "", foot, "")
    sources = [node(unreal.MaterialExpressionWorldPosition, 1200, 1500, world_position_shader_offset=unreal.WorldPositionIncludedOffsets.WPT_EXCLUDE_ALL_SHADER_OFFSETS), foot]
    sources += [node(unreal.MaterialExpressionCollectionParameter, 1200, 1700 + 100 * i, collection=figure, parameter_name=n) for i, n in enumerate(("Now", "Soon", "Late"))] + [node(unreal.MaterialExpressionTime, 1200, 2050)]
    for s, n in zip(sources, "POABCT"):
        if not edit.connect_material_expressions(s, "", c, n):
            raise RuntimeError(f"{m.get_name()}: {n} not connected")
    if old:
        both = node(unreal.MaterialExpressionAdd, 1800, 1500)
        edit.connect_material_expressions(old, pin, both, "A")
        edit.connect_material_expressions(c, "", both, "B")
        c = both
    if not edit.connect_material_property(c, "", slot):
        raise RuntimeError(m.get_name() + ": not connected to the plant")
    edit.recompile_material(m)


def wind(m):
    """A material can read only two collections. The packs' wind reads two already: its wind, and values for a bending of their own that nobody writes. Those zeros come from our collection now."""
    changed = False
    for call in [e for e in unreal.ObjectIterator(unreal.MaterialExpressionMaterialFunctionCall) if e.get_outermost() == m.get_outermost()]:
        f = call.get_editor_property("material_function")
        if f and f.get_name() == "PN_AnimationShader" and not f.get_path_name().startswith(HOME):
            target = HOME + "/Wind_" + f.get_path_name().split("/")[2]
            if not assets.does_asset_exist(target):
                g = assets.duplicate_asset(f.get_path_name().split(".")[0], target)
                for e in [e for e in unreal.ObjectIterator(unreal.MaterialExpressionCollectionParameter) if e.get_outermost() == g.get_outermost()]:
                    if e.get_editor_property("collection").get_name() == "PN_BendingParameters":
                        kind = "Nowhere" if "Pos" in str(e.get_editor_property("parameter_name")) else "Nothing"
                        e.set_editor_property("collection", figure)
                        e.set_editor_property("parameter_name", kind)
                edit.update_material_function(g)
                assets.save_loaded_asset(g)
            call.set_editor_property("material_function", unreal.load_asset(target))
            changed = True
    if changed:
        edit.recompile_material(m)
    return changed


made = {}
SOFT = {"Subsurface Strengh": 0.5, "Leaf Saturation": 0.8, "Leaf Brightness": 0.6}                # as bought, the large leaves let so much light through that they glowed under the night sky (the first name is spelled like this in the pack)


def copy(m):
    """Our own copy of a material and of everything it is based on."""
    source = m.get_path_name()
    if source.startswith(HOME):
        return m
    if source not in made:
        target = HOME + "/" + m.get_name()
        new = not assets.does_asset_exist(target)
        c = assets.duplicate_asset(source.split(".")[0], target) if new else unreal.load_asset(target)
        made[source] = c
        changed = new
        if isinstance(c, unreal.MaterialInstanceConstant):
            base = copy(m.get_editor_property("parent"))
            if c.get_editor_property("parent") != base:
                edit.set_material_instance_parent(c, base)
                edit.update_material_instance(c)
                changed = True
            if m.get_name().startswith("MI_tropicalPlant") and any(abs(edit.get_material_instance_scalar_parameter_value(c, k) - v) > .001 for k, v in SOFT.items()):
                for k, v in SOFT.items():
                    edit.set_material_instance_scalar_parameter_value(c, k, v)
                edit.update_material_instance(c)
                changed = True
        else:
            if new:
                bent(c)
            changed = wind(c) or new
        if changed:
            assets.save_loaded_asset(c)
    return made[source]


still = re.compile("rock|branch|bark|rottenLeaves|trunk|stump|root|pachira|banana_0._0[3-7]")
grass = 0
for name in ("Meadow", "Woodland", "Flowers", "Rough", "Beach"):
    g = unreal.load_asset("/Game/Corner/Grass/" + name)
    rows = []
    for v in g.get_editor_property("grass_varieties"):
        mesh = v.get_editor_property("grass_mesh")
        if not still.search(mesh.get_name()):
            v.set_editor_property("override_materials", [copy(s.material_interface) for s in mesh.static_materials])
            grass += 1
        rows.append(v)
    g.set_editor_property("grass_varieties", rows)
    assets.save_loaded_asset(g)
plants = 0
for a in actors.get_all_level_actors():
    if a.get_actor_label().startswith("Plants "):
        for c in a.get_components_by_class(unreal.HierarchicalInstancedStaticMeshComponent):
            mesh = c.get_editor_property("static_mesh")
            if not still.search(mesh.get_name()):
                for i, s in enumerate(mesh.static_materials):
                    c.set_material(i, copy(s.material_interface))
                c.set_editor_property("world_position_offset_disable_distance", 1500)
                plants += 1
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
f"{grass} grasses, {plants} groups of plants, {len(made)} materials: " + ", ".join(sorted(x.get_name() for x in made.values()))
