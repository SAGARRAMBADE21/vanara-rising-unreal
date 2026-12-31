"""Shared by the checks: starts the game in the editor, runs code in it, takes pictures, ends it. Only while nobody else is playing."""
import atexit
import glob
import json
import os
import sys
import time

sys.path.insert(0, "unreal")
import call
from PIL import Image


def script(source, wait=60):
    """Like call.script, but waits while the editor is busy, for example while it sets up a big level."""
    end = time.time() + wait
    while True:
        try:
            return call.script(source)
        except SystemExit as why:
            if "slow task" not in str(why) or time.time() > end:
                raise
            time.sleep(2)


def not_playing():
    script("1")                                         # waits until the editor answers
    call.not_playing()


HEAD = '''import unreal
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world(); G = unreal.GameplayStatics
p = G.get_player_character(w, 0) if w else None
sky = next((a for a in G.get_all_actors_of_class(w, unreal.Actor) if a.get_class().get_name() == "Sky_C"), None) if w else None
r = None
if p:
    %s
str([bool(p), G.get_time_seconds(w) if w else 0, r])'''


def do(code):
    """Runs one line of code in the running game: p is the figure, sky the sky actor, w the world, G GameplayStatics; what is put into r comes back."""
    return json.loads(script(HEAD % code))["returnValue"]


def start(seconds=7, wait=70, menu=False):
    """Starts the game and waits until it has run for some seconds: the picture is black for the first four, see unreal/opening.py. The menu is closed, unless it is wanted."""
    not_playing()
    script('import unreal\nunreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_begin_play()\n"ok"')
    atexit.register(stop)
    end = time.time() + wait
    while time.time() < end:
        now = do("pass")
        if now.startswith("[True") and float(now.split(",")[1]) > seconds:
            if not menu:
                try:
                    do('G.get_player_controller(w, 0).call_method("Close menu")')
                except SystemExit as why:
                    if "find function" not in str(why):         # there is no menu before sky/menu.py has run
                        raise
            return
        time.sleep(.8)
    raise SystemExit("the game did not start")


def stop():
    """Ends the game, but not when somebody has taken over the figure and walked away with it."""
    if do("s = G.get_actor_of_class(w, unreal.PlayerStart); r = p.get_horizontal_distance_to(s) > 300").rstrip("]").endswith("True"):
        print("somebody is playing: the game stays open")
    else:
        script('import unreal\nunreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_end_play()\n"ok"')


def picture(path, size="1600x900"):
    """Takes a picture of the running game."""
    old = set(glob.glob("Saved/Screenshots/*/*.png"))
    do(f'unreal.SystemLibrary.execute_console_command(w, "HighResShot {size}")')
    for _ in range(30):
        time.sleep(.5)
        new = set(glob.glob("Saved/Screenshots/*/*.png")) - old
        if new:
            time.sleep(.8)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            Image.open(new.pop()).convert("RGB").save(path, quality=90)
            return path
    raise SystemExit("no picture came")
