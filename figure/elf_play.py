"""Puts the elf into the game in place of Unreal's plain figure, or brings the plain figure back (run from outside).

    python figure/elf_play.py          the player is the elf (after figure/elf.py)
    python figure/elf_play.py plain    the player is Unreal's plain figure again

Changes only the mesh in the player's blueprint BP_ThirdPersonCharacter. Movements, swimming, camera and the size
of the capsule stay the same: her skeleton takes the plain figure's movements (see figure/elf.py). No level is
opened, changed or saved. The first run keeps a copy of the blueprint in Saved/elf."""
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "unreal"))
from call import not_playing, script

MESHES = {"elf": "/Game/Elf/elf_bones", "plain": "/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple"}
CHANGE = """
import unreal
path = "/Game/ThirdPerson/Blueprints/BP_ThirdPersonCharacter"
edit, blueprint = unreal.BlueprintEditorLibrary, unreal.load_asset(path)
mesh = unreal.load_asset("%s")
body = unreal.get_default_object(edit.generated_class(blueprint)).get_editor_property("mesh")
before = body.get_skeletal_mesh_asset().get_name()
if mesh:
    blueprint.modify()
    body.modify()
    body.set_skeletal_mesh_asset(mesh)
    edit.compile_blueprint(blueprint)
    unreal.EditorAssetLibrary.save_asset(path, only_if_is_dirty=False)      # Unreal does not notice this change by itself and would not write it
body = unreal.get_default_object(edit.generated_class(blueprint)).get_editor_property("mesh")
str([before, "->", body.get_skeletal_mesh_asset().get_name(), body.get_editor_property("anim_class").get_name(), str(body.get_editor_property("relative_location"))])
"""

if __name__ == "__main__":
    not_playing()
    kept = HERE / "Saved/elf/BP_ThirdPersonCharacter_plain.uasset"
    if not kept.exists():
        kept.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(HERE / "Content/ThirdPerson/Blueprints/BP_ThirdPersonCharacter.uasset", kept)
    asset = HERE / "Content/ThirdPerson/Blueprints/BP_ThirdPersonCharacter.uasset"
    wanted = MESHES["plain" if "plain" in sys.argv else "elf"]
    print(script(CHANGE % wanted))
    data = asset.read_bytes()
    print("written to disk:", {name: path.encode() in data for name, path in MESHES.items()})
