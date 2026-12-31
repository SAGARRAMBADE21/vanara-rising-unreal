"""Run inside the Unreal editor after a change of corner/cover.py: reads the surface maps again, nothing else."""
import os
import unreal
root = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
code = open(os.path.join(root, "corner", "level.py"), encoding="utf8").read()
exec(compile("import os\nimport unreal\nROOT, HOME = %r, '/Game/Corner'\nassets, tools = unreal.EditorAssetLibrary, unreal.AssetToolsHelpers.get_asset_tools()\n" % root + code[code.index("tasks = []"):code.index("path = HOME + ")], "level.py", "exec"), {})
"maps read"
