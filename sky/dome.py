"""Night sky, step 2, run inside the Unreal editor: brings in the pictures and makes the material of the sky (/Game/Sky/Dome) from sky/dome.hlsl.
After a change of sky/pictures.py delete the pictures in /Game/Sky first, then they are read again."""
import os

import unreal

if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
    raise RuntimeError("the game is running: nothing was changed")
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
tools, assets, edit = unreal.AssetToolsHelpers.get_asset_tools(), unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
pictures = {}
for name in ("moon", "milkyway", "noise"):
    if not assets.does_asset_exist(f"/Game/Sky/{name}"):
        job = unreal.AssetImportTask()
        job.set_editor_properties(dict(filename=os.path.join(ROOT, "Saved", "sky", name + ".png"), destination_path="/Game/Sky", replace_existing=True, automated=True, save=False))
        tools.import_asset_tasks([job])
    t = pictures[name] = unreal.load_asset(f"/Game/Sky/{name}")
    t.set_editor_properties(dict(srgb=False, never_stream=True, lod_group=unreal.TextureGroup.TEXTUREGROUP_WORLD, mip_gen_settings=unreal.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE,
                                 compression_settings=unreal.TextureCompressionSettings.TC_VECTOR_DISPLACEMENTMAP if name == "noise" else unreal.TextureCompressionSettings.TC_BC7))
    for side in ("address_x", "address_y"):
        t.set_editor_property(side, unreal.TextureAddress.TA_WRAP if name == "noise" or (name, side) == ("milkyway", "address_x") else unreal.TextureAddress.TA_CLAMP)
    assets.save_loaded_asset(t)

path = "/Game/Sky/Dome"
m = unreal.load_asset(path) if assets.does_asset_exist(path) else tools.create_asset("Dome", "/Game/Sky", unreal.Material, unreal.MaterialFactoryNew())
edit.delete_all_material_expressions(m)
m.set_editor_properties(dict(shading_model=unreal.MaterialShadingModel.MSM_UNLIT, two_sided=True, is_sky=True))
new = lambda kind, y=0, x=-900: edit.create_material_expression(m, kind, x, y)


def scalar(name, value, y):
    e = new(unreal.MaterialExpressionScalarParameter, y)
    e.set_editor_properties(dict(parameter_name=name, default_value=value))
    return e, ""


def vector(name, value, y):
    e = new(unreal.MaterialExpressionVectorParameter, y)
    e.set_editor_properties(dict(parameter_name=name, default_value=unreal.LinearColor(*value)))
    return e, ""                                                       # the first pin is RGB


def picture(name, y):
    e = new(unreal.MaterialExpressionTextureObject, y)
    e.set_editor_properties(dict(texture=pictures[name], sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR))
    return e, ""


def custom(code, inputs, y, x=-400):
    e = new(unreal.MaterialExpressionCustom, y, x)
    pins = []
    for name in inputs:
        p = unreal.CustomInput()
        p.set_editor_property("input_name", name)
        pins.append(p)
    e.set_editor_properties(dict(code=code, output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT3, inputs=pins))
    for name, (source, pin) in inputs.items():
        if not edit.connect_material_expressions(source, pin, e, name):
            raise RuntimeError("not connected: " + name)
    return e


way = custom("return -Parameters.CameraVector;", {"Unused": scalar("Unused", 0, -200)}, -200, -700), ""
lens = custom("return 1 - max(View.RealTimeReflectionCapture, View.RenderingReflectionCaptureMask);", {"Unused": scalar("Unused", 0, -260)}, -300, -700)
lens.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT1)
time = new(unreal.MaterialExpressionTime, -100)
time.set_editor_property("ignore_pause", True)
light = scalar("Brightness", 200, 560)                  # nits of a middle grey at night, fits moon_lux in modes.py
night = custom(open(os.path.join(ROOT, "sky", "dome.hlsl"), encoding="utf8").read(), {
    "D": way, "T": (time, ""), "Lens": (lens, ""), "Moon": picture("moon", 0), "Milky": picture("milkyway", 60), "Cloudy": picture("noise", 120),
    "Stars": scalar("Stars", 1, 200), "MilkyOn": scalar("Milky Way", 1, 260), "MoonOn": scalar("Moon", 1, 320), "Lights": scalar("Northern lights", 0, 380), "Steps": scalar("Steps", 26, 440),
    "MoonSize": scalar("Moon size", 0.024, 500), "Lux": light, "MoonAt": vector("Moon at", (.9, .2, .35, 0), 620),
    "Pole": vector("Milky Way pole", (0, 0, 1, 0), 700), "Core": vector("Milky Way core", (1, 0, 0, 0), 780)}, 200)
air = new(unreal.MaterialExpressionSkyAtmosphereViewLuminance, -500)
disc = new(unreal.MaterialExpressionSkyAtmosphereLightDiskLuminance, -420)
base = custom("return Air * (Air_Scale) + Disc * Sun_Disc + lerp(Low, High, sqrt(saturate(D.z))) * Lux;", {
    "Air": (air, ""), "Disc": (disc, ""), "D": way, "Air_Scale": scalar("Air", 1, -600), "Sun_Disc": scalar("Sun disc", 1, -660),
    "Low": vector("Night low", (0, 0, 0, 0), -720), "High": vector("Night high", (0, 0, 0, 0), -800), "Lux": light}, -400)
both = new(unreal.MaterialExpressionAdd, 0, -150)
edit.connect_material_expressions(base, "", both, "A")
edit.connect_material_expressions(night, "", both, "B")
edit.connect_material_property(both, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
edit.recompile_material(m)
assets.save_loaded_asset(m)
s = edit.get_statistics(m)
str([s.get_editor_property(k) for k in ("num_pixel_shader_instructions", "num_pixel_texture_samples", "num_samplers")])
