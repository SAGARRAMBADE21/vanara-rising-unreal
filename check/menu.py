"""Tries the menu of the skies in the running game: python check/menu.py look | choose | pause | again | keep | round | chance | level | hand
look: a picture of the menu before the start. choose: presses the five cards one after the other. pause: goes on, opens the pause, moves on. again: starts again from the pause.
keep: chooses a sky, ends the game, starts it anew and sees whether the choice came back.
round: the day passes by itself (the game's time runs twelve times faster). chance: a random sky at three starts. level: chooses a sky and goes to the other level.
hand: clicks on the words of the menu and the key P, with Unreal's own tools for tests. Pictures: Saved/check/menu_<name>.jpg
In all others the buttons are pressed by script. The player's own saved choice is put back at the end."""
import atexit
import glob
import json
import os
import re
import shutil
import sys
import time

from game import call, do, start, stop
from PIL import Image

SAVED, ASIDE = "Saved/SaveGames/sky.sav", "Saved/check/sky.sav"
PAGE = 'c = G.get_player_controller(w, 0); m = c.get_editor_property("Page"); '
STATE = PAGE + ('r = dict(menu=bool(m), mode=sky.get_editor_property("Mode"), part=round(sky.get_editor_property("Part"), 2), cycle=sky.get_editor_property("Cycle"), surprise=sky.get_editor_property("Surprise"), '
                'mouse=c.get_editor_property("bShowMouseCursor"), move_off=c.is_move_input_ignored(), look_off=c.is_look_input_ignored(), body_time=p.get_editor_property("custom_time_dilation"), level=w.get_name(), '
                'lines=[m.get_editor_property(f"Line{i}").get_render_opacity() for i in range(5)] if m else None, go=str(m.get_editor_property("GoText").get_text()) if m else None, at=[round(v) for v in p.get_actor_location().to_tuple()])')
press = lambda name: do(PAGE + f'm.get_editor_property("{name}").get_editor_property("on_clicked").broadcast()')


def look(name):
    """A picture with the menu in it; HighResShot would leave it out."""
    old = set(glob.glob("Saved/Screenshots/*/*.png"))
    do('unreal.SystemLibrary.execute_console_command(w, "shot showui")')
    for _ in range(30):
        time.sleep(.5)
        new = set(glob.glob("Saved/Screenshots/*/*.png")) - old
        if new:
            time.sleep(.8)
            im = Image.open(new.pop()).convert("RGB")
            im = im.crop((0, 134, 1530, 998)) if im.size == (1920, 1032) else im          # without the editor around it
            im.save(f"Saved/check/menu_{name}.jpg", quality=90)
            print("picture", name, im.size, flush=True)
            return
    raise SystemExit("no picture came")


def back():
    if os.path.exists(ASIDE):
        shutil.move(ASIDE, SAVED)
    elif os.path.exists(SAVED):
        os.remove(SAVED)


what = sys.argv[1]
if os.path.exists(SAVED):
    shutil.copy(SAVED, ASIDE)
atexit.register(back)                                   # runs after the game has been ended
start(menu=True)
print("start", do(STATE), flush=True)
if what == "look":
    do(PAGE + 'm.get_editor_property("Round").set_is_checked(True)')          # only the look of the switch, it is not saved
    look("start")
if what == "choose":
    for i in (1, 2, 3, 4, 0):
        press(f"Card{i}")
        time.sleep(2)
        half = do(STATE)
        time.sleep(4.5)
        print("card", i, "| after 2 s", half.split("'cycle'")[0], "| after 6.5 s", do(STATE), flush=True)
        if i in (2, 4):
            look(f"card{i}")
if what == "pause":
    press("Go")
    time.sleep(1)
    print("playing", do(STATE), flush=True)
    do('G.get_player_controller(w, 0).call_method("Open menu", args=(False,))')
    time.sleep(1)
    print("pause", do(STATE), flush=True)
    press("Card3")
    time.sleep(6)
    look("pause")
    press("Go")
    time.sleep(1)
    print("goes on", do(STATE), flush=True)
if what == "again":
    press("Card2")
    press("Go")
    time.sleep(1)
    do("p.set_actor_location(p.get_actor_location() + unreal.Vector(0, 0, 200), False, True)")
    do('G.get_player_controller(w, 0).call_method("Open menu", args=(False,))')
    time.sleep(1)
    press("Again")
    time.sleep(14)
    print("started again", do(STATE), flush=True)
    look("again")
if what == "keep":
    press("Card4")
    time.sleep(1)
    print("chosen", do(STATE), "| file", os.path.getsize(SAVED), flush=True)
    stop()
    time.sleep(4)
    start(menu=True)
    print("came back", do(STATE), flush=True)
switch = lambda name, on: do(PAGE + f'm.get_editor_property("{name}").set_is_checked({on}); m.get_editor_property("{name}").get_editor_property("on_check_state_changed").broadcast({on})')
if what == "round":
    switch("Round", True)
    press("Go")
    do("G.set_global_time_dilation(w, 12.0)")                # each sky stays 100 seconds, the change takes 40
    seen, end = [], time.time() + 60
    while time.time() < end and len(seen) < 11:
        now = do('r = [sky.get_editor_property("Mode"), round(sky.get_editor_property("Part"), 1)]')
        when, mode, part = re.match(r"\[True, ([\d.]+), \[(\d), ([\d.]+)", now).groups()
        if not seen or seen[-1][1:] != (mode, part):
            seen.append((round(float(when)), mode, part))
        time.sleep(1)
    print("round (second of the game, sky, how far the change is):", seen, flush=True)
    do("G.set_global_time_dilation(w, 1.0)")
if what == "level":
    press("Card2")
    press("Go")
    time.sleep(1)
    do('G.open_level(w, "/Game/Maps/Corner")')
    time.sleep(15)
    print("other level", do(STATE), flush=True)
    look("level")
if what == "chance":
    switch("Chance", True)
    for i in range(3):
        press("Go")
        time.sleep(1)
        do('G.get_player_controller(w, 0).call_method("Open menu", args=(False,))')
        time.sleep(1)
        press("Again")
        time.sleep(13)
        print("chance", do(STATE), flush=True)
if what == "hand":
    FIND, ACT = "WidgetFinder.WidgetFinderSubsystem/", "WidgetExecutor.WidgetExecutorSubsystem/"
    call.use(FIND + "StartService")
    atexit.register(call.use, FIND + "StopService")

    def click(word):
        """Finds a word on the screen and clicks on it."""
        found = json.loads(call.use(FIND + "WaitForQuery", request=dict(query=f"and(type(STextBlock), text({word}), visible(true))", timeoutSeconds=8, limit=3))[0])
        refs = re.findall(r'"ref": ?"([^"]+)"', json.dumps(found))
        if len(refs) != 1:
            raise SystemExit(f"{word}: {len(refs)} places found " + json.dumps(found)[:600])
        print("  click:", call.use(ACT + "Click", request=dict(ref=refs[0]))[0][:160], flush=True)
        time.sleep(1.5)

    def key(name):
        call.use("InputToolset.InputToolset/ApplyInput", request=dict(entries=[dict(key=dict(keyName=name), value=dict(x=1, y=0, z=0))], durationSeconds=.1))
        time.sleep(1.5)

    short = lambda: "menu %s, sky %s" % re.search(r"'menu': (\w+), 'mode': (\d)", do(STATE)).groups()
    print("before:", short(), flush=True)
    for what, how in (("Night", click), ("Play", click), ("P", key), ("P", key), ("P", key), ("Sunset", click), ("Continue", click)):
        how(what)
        print(what, how.__name__, "->", short(), flush=True)
