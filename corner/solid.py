"""Run inside the Unreal editor: the scanned rocks are solid along their real shape."""
import unreal
out = []
for p in unreal.EditorAssetLibrary.list_assets("/Game/Fab/Megascans/3D", True):
    if "/StaticMeshes/" in p:
        m = unreal.load_asset(p)
        b = m.get_editor_property("body_setup")
        b.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        m.set_editor_property("body_setup", b)
        out.append([m.get_name(), str(m.get_editor_property("body_setup").get_editor_property("collision_trace_flag")), unreal.EditorAssetLibrary.save_loaded_asset(m)])
str(out)
