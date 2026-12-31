"""Run inside the Unreal editor, before everything else: which level is open, is the game running, what is unsaved."""
import unreal

files, editor = unreal.EditorLoadingAndSavingUtils, unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
world = editor.get_game_world() or editor.get_editor_world()          # while the game runs there is no editor world
dict(level=world.get_path_name(),
     game_running=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor(),
     unsaved=[str(p.get_name()) for p in list(files.get_dirty_map_packages()) + list(files.get_dirty_content_packages())])
