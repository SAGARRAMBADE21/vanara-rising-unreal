"""Run inside the Unreal editor: writes the simple shape of the scanned rocks to Saved/corner/rocks_mesh.json, for the fall in Blender."""
import json
import os

import unreal

ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
want, out, report = {}, {}, []
for p in unreal.EditorAssetLibrary.list_assets("/Game/Fab/Megascans", True):
    if "/StaticMeshes/" in p:
        want[p.split("/3D/")[1].split("/")[0].rsplit("_", 1)[0]] = p
for p in unreal.EditorAssetLibrary.list_assets("/Game/Scans", True):
    n = p.split(".")[-1]
    if n in ("boulder_01_game", "namaqualand_boulder_03_game", "namaqualand_boulder_05_game") or n.startswith(("rock_moss_set_01_rock", "rock_moss_set_02_rock")):
        want[n] = p
for name, path in want.items():
    mesh = unreal.load_asset(path)
    if not isinstance(mesh, unreal.StaticMesh):
        continue
    v, f = [], []
    for s in range(mesh.get_num_sections(0)):
        a, t, *_ = unreal.ProceduralMeshLibrary.get_section_from_static_mesh(mesh, 0, s)
        k = len(v)
        v += [[round(q.x / 100, 4), round(q.y / 100, 4), round(q.z / 100, 4)] for q in a]
        f += [t[i] + k for i in range(len(t))]
    b = mesh.get_bounding_box()
    out[name] = dict(path=path.split(".")[0], v=v, f=f)
    report.append([name, len(v), [round((getattr(b.max, k) - getattr(b.min, k)) / 100, 2) for k in "xyz"]])
json.dump(out, open(os.path.join(ROOT, "Saved", "corner", "rocks_mesh.json"), "w"))
str(report)
