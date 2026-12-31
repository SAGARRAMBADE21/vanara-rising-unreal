"""Step 4, run inside the Unreal editor: which grass and low plants grow on which ground. Unreal spreads them around the camera;
the land's material says where (see ground.py). Numbers: plants on 10 square metres, seen up to so many metres, smallest and largest size."""
import re

import unreal

HOME = "/Game/Plants"
assets = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
registry = unreal.AssetRegistryHelpers.get_asset_registry()
meshes = {str(a.asset_name): a for a in registry.get_assets_by_path("/Game", True) if str(a.asset_class_path.asset_name) == "StaticMesh"}
KINDS = {
    "Meadow": [("lowGrass_0[346]_", 40, 70, 0.6, 1.1), ("grass_0[23]_0[1-5]_", 3.5, 60, 0.7, 1.2), ("grass_0[59]_0[1-4]_", 0.8, 60, 0.8, 1.2),
               ("ground_(05|06|10|12)_", 6, 45, 0.9, 1.6), ("weed_plant_02_[abc]_", 1.5, 35, 1.5, 2.6)],
    "Woodland": [("lowGrass_0[1258]_", 28, 55, 0.7, 1.4), ("ground_(05|06|12|13)_", 27, 45, 1.1, 2.2), ("dry_branches_medium_01_", 0.7, 50, 0.9, 1.8), ("bark_debris_01_", 0.5, 30, 0.8, 1.5), ("rottenLeaves_", 0.25, 45, 0.7, 1.1)],
    # the larger plants of the forest floor: each line grows in clumps of its own, see CLUMPS in ground.py. As even carpets of one kind they looked sown
    "Castor": [("tropicalPlant_01_", 5.0, 120, 0.35, 1.2)],
    "Senna": [("tropicalPlant_02_", 7.5, 120, 0.4, 1.2)],
    "Taro": [("tropicalPlant_03_", 11.0, 110, 0.6, 1.5)],
    "Shrubs": [("shrub_02_[abcd]$", 6.0, 120, 0.7, 1.6), ("banana_0[12]_01$", 1.8, 120, 0.5, 1.05)],
    "Ferns": [("fern_02_[abcd]$", 18.0, 80, 1.1, 3.0)],
    "Shade": [("calathea_orbifolia_01_[abc]$", 11.0, 65, 1.0, 2.3), ("anthurium_botany_01_[abc]$", 8.0, 65, 0.9, 2.0)],
    "Rosettes": [("tropicalPlant_04_", 6.5, 90, 0.7, 1.7), ("tropicalPlant_05_", 11.0, 80, 0.9, 2.2)],
    "Nettles": [("nettle_plant_(tall|medium)_", 11.0, 70, 2.6, 5.2), ("shrub_03_[abcd]$", 7.0, 70, 1.7, 3.5), ("ground_10_02$", 5.0, 55, 1.0, 2.3)],
    "Flowers": [("periwinkle_plant_0[1-4]_", 30, 60, 1.3, 2.4), ("lowGrass_0[1258]_", 25, 55, 0.6, 1.1), ("weed_plant_02_[abc]_", 2, 35, 1.5, 2.6)],
    "Rough": [("grass_0[1246]_0[1-6]_", 16, 60, 0.7, 1.3), ("lowGrass_0[68]_", 14, 60, 0.5, 1.0), ("weed_plant_02_[abc]_", 1.5, 35, 1.5, 2.6), ("shrub_03_[abcd]$", 7, 50, 1.4, 2.8),
              ("rock_moss_set_02_rock(08|10|12)", 0.35, 90, 0.12, 0.45)],
    "Beach": [("rock_moss_set_02_rock(07|08|09|10|12)", 2.2, 80, 0.08, 0.36), ("dry_branches_medium_01_", 0.5, 50, 0.8, 1.7), ("grass_0[59]_0[1-4]_", 3.0, 60, 0.5, 1.0), ("ground_(05|10)_", 2.5, 45, 1.0, 1.9),
              ("weed_plant_02_[abc]_", 0.8, 35, 1.5, 2.6)],
}
MOST = 5    # models for each line above: every model is loaded on its own, so many of them make the grass appear late


def span(low, high):
    x = unreal.FloatInterval()
    x.set_editor_properties(dict(min=low, max=high))
    return x


def whole(kind, value):
    x = kind()
    x.set_editor_property("default", value)
    return x


report = []
for name, rows in KINDS.items():
    path = f"{HOME}/{name}"
    grass = unreal.load_asset(path) if assets.does_asset_exist(path) else tools.create_asset(name, HOME, unreal.LandscapeGrassType, unreal.LandscapeGrassTypeFactory())
    varieties = []
    for want, count, far, small, large in rows:
        fits = [a for n, a in sorted(meshes.items()) if re.match(want, n)]
        found = [a.get_asset() for a in fits[::max(1, -(-len(fits) // MOST))]]
        tall = want.startswith(("tropical", "banana", "shrub_02"))
        each = count * 10 / max(1, len(found))  # Unreal counts per 10 x 10 m, whatever its label says
        for mesh in found:
            v = unreal.GrassVariety()
            v.set_editor_properties(dict(
                grass_mesh=mesh, grass_density=whole(unreal.PerPlatformFloat, each), grass_density_quality=whole(unreal.PerQualityLevelFloat, each),
                start_cull_distance=whole(unreal.PerPlatformInt, int(far * 70)), end_cull_distance=whole(unreal.PerPlatformInt, far * 100),
                start_cull_distance_quality=whole(unreal.PerQualityLevelInt, int(far * 70)), end_cull_distance_quality=whole(unreal.PerQualityLevelInt, far * 100),
                scaling=unreal.GrassScaling.UNIFORM, scale_x=span(small, large), random_rotation=True, align_to_surface=not tall, use_grid=False,
                cast_dynamic_shadow=tall or "grass_0" in want, cast_contact_shadow=not tall, affect_distance_field_lighting=False, receives_decals=False,
                weight_attenuates_max_scale=True, max_scale_weight_attenuation=0.5, instance_world_position_offset_disable_distance=2500 if tall else 1500))
            varieties.append(v)
        report.append(f"{name}: {len(found)} models for {want}")
    grass.set_editor_properties(dict(grass_varieties=varieties, enable_density_scaling=True))
    assets.save_loaded_asset(grass)
"; ".join(report)
