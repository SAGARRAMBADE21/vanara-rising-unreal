"""The battle in the running game: python check/battle.py [speed|look|hands|walk|fall|sword|bow|blade|dash|boss|all] -> Saved/check/battle_<name>.jpg

Opens nothing: the arena must be open (python unreal/call.py battle/arena.py). Plays the princess from outside, says who has how much life
left, and takes pictures in the middle of each movement (the game runs slower for the picture). Ends the game again."""
import glob
import sys
import time

sys.path.insert(0, "check")
from game import do, script, start
from PIL import Image

FOES = 'F = [a for a in G.get_all_actors_of_class(w, unreal.Character) if a.get_class().get_name() in ("BP_Ghoul_C", "BP_Boss_C")]; '
SAY = FOES + 'r = dict(life=round(p.get_editor_property("Health")), busy=round(p.get_editor_property("Busy"), 2), foes=[(a.get_class().get_name()[3:7], round(a.get_editor_property("Health")), a.get_editor_property("Awake"), a.get_editor_property("Dead"), round(a.get_distance_to(p))) for a in F])'
SEE = 'c = G.get_player_controller(w, 0); c.set_control_rotation(unreal.Rotator(roll=0, pitch=%s, yaw=p.get_actor_rotation().yaw + (%s)))'
NEAR = FOES + 'L = [a for a in F if not a.get_editor_property("Dead") and a.get_class().get_name() == "BP_%s_C"]; L.sort(key=lambda a: a.get_distance_to(p)); t = L[0].get_actor_location(); d = p.get_actor_location() - t; d.z = 0; d = d.normal(); q = t + d * %s; q.z = t.z + 20; p.set_actor_location(q, False, True); p.set_actor_rotation(unreal.MathLibrary.find_look_at_rotation(q, unreal.Vector(t.x, t.y, q.z)), True)'
shots = []
VIEW = (4, 134, 1530, 992)                                                        # where the game lies in a picture of the editor window (1920 x 1032)


def frames():
    return int(do("r = unreal.SystemLibrary.get_frame_count()").rstrip("]").split(", ")[-1])


def speed(seconds=4):
    a, t = frames(), time.time()
    time.sleep(seconds)
    return round((frames() - a) / (time.time() - t), 1)


def shoot(name, pitch=-8, yaw=0):
    """A picture of the window with bars and words; Unreal's own high resolution picture comes out shifted here and a moment late."""
    do(SEE % (pitch, yaw))
    a = frames()
    for _ in range(40):                                                            # the camera follows softly: wait for some frames
        if frames() > a + 8:
            break
        time.sleep(.1)
    old = set(glob.glob("Saved/Screenshots/*/*.png"))
    do('unreal.SystemLibrary.execute_console_command(w, "Shot showui")')
    for _ in range(60):
        time.sleep(.2)
        new = set(glob.glob("Saved/Screenshots/*/*.png")) - old
        if new:
            time.sleep(.5)
            shots.append(Image.open(new.pop()).convert("RGB").crop(VIEW))
            print(name, flush=True)
            return
    print("no picture of", name)


def slow(pace):
    """Slow motion: also the short stops after a blow go back to this pace."""
    do(f'p.set_editor_property("Pace", {pace}); p.set_editor_property("StopUntil", 0.0); G.set_global_time_dilation(w, {pace})')


def at(call, wait, name, pitch=-8, yaw=35):
    """Starts a movement in slow motion and takes the picture when so many seconds of the game have passed."""
    slow(.05)
    begin = do(f'p.call_method("{call}"); r = G.get_time_seconds(w)')
    until = float(begin.rstrip("]").split(", ")[-1]) + wait
    do(SEE % (pitch, yaw))
    while float(do("pass").split(",")[1]) < until:
        time.sleep(.05)
    slow(.002)
    shoot(name, pitch, yaw)
    slow(1)


def near(call, wait, name, yaw, far=165, pitch=-4):
    """As at(), but the camera stands close to her: for her hands."""
    slow(.15)
    begin = do(f'{call}; r = G.get_time_seconds(w)')
    until = float(begin.rstrip("]").split(", ")[-1]) + wait
    while float(do("pass").split(",")[1]) < until:
        time.sleep(.03)
    slow(.0005)
    for what, value in (("enable_camera_lag", "False"), ("socket_offset", "unreal.Vector(0, 0, 0)"), ("target_offset", "unreal.Vector(0, 0, -44)"), ("target_arm_length", far)):
        do(f'p.get_component_by_class(unreal.SpringArmComponent).set_editor_property("{what}", {value}, unreal.PropertyAccessChangeNotifyMode.NEVER)')         # NEVER: else Unreal builds her anew and the sword falls out of her hand
    shoot(name, pitch, yaw)
    for what, value in (("target_offset", "unreal.Vector(0, 0, 0)"), ("enable_camera_lag", "True")):
        do(f'p.get_component_by_class(unreal.SpringArmComponent).set_editor_property("{what}", {value}, unreal.PropertyAccessChangeNotifyMode.NEVER)')
    slow(1)


def sheet(name):
    w = 2 if len(shots) < 5 else 3
    page = Image.new("RGB", (1000 * w, 563 * -(-len(shots) // w)))
    for i, s in enumerate(shots):
        page.paste(s.resize((1000, 563), Image.LANCZOS), (1000 * (i % w), 563 * (i // w)))
    page.save(f"Saved/check/battle_{name}.jpg", quality=90)
    shots.clear()


def back():
    slow(1)
    do("p.set_actor_location(G.get_actor_of_class(w, unreal.PlayerStart).get_actor_location(), False, True)")


BIG = FOES + 'b = next(a for a in F if a.get_class().get_name() == "BP_Boss_C"); '


def main():
    wanted = sys.argv[1:] or ["look"]
    start(5)
    print(do(SAY), flush=True)
    if {"speed", "all"} & set(wanted):
        print("pictures a second:", speed(), "| without monsters:", (do(FOES + "[a.set_actor_hidden_in_game(True) or a.set_actor_tick_enabled(False) for a in F]"), speed())[1],
              "| also without her:", (do("p.set_actor_hidden_in_game(True)"), speed())[1], flush=True)
        do(FOES + "[a.set_actor_hidden_in_game(False) or a.set_actor_tick_enabled(True) for a in F]; p.set_actor_hidden_in_game(False)")
    if {"look", "all"} & set(wanted):
        shoot("from behind", -10, 0)
        shoot("from the front", -6, 165)
        do(SEE % (-12, 20))
        time.sleep(2.5)
        shoot("they come", -10, 15)
        sheet("look")
        print(do(SAY), flush=True)
    if {"hands", "all"} & set(wanted):
        do(FOES + "[a.set_actor_hidden_in_game(True) or a.set_actor_tick_enabled(False) for a in F]")
        ready = 'p.set_editor_property("Busy", 0.0); '
        near("pass", .1, "she stands", 150)
        near("pass", .1, "from her right", -75)
        for k, (stroke, waits) in enumerate((("SlashA", (.16, .33)), ("SlashB", (.14, .36)), ("SlashC", (.27, .55)))):
            for wait in waits:
                near(ready + f'p.set_editor_property("Combo", {k}); p.call_method("Slash")', wait, f"{stroke} {wait}", 150, 210)
                time.sleep(.9)
        near(ready + 'p.call_method("Shoot")', .62, "the bow", -75, 190)
        do('p.set_editor_property("Loose", True)')
        time.sleep(1)
        do(FOES + "[a.set_actor_hidden_in_game(False) or a.set_actor_tick_enabled(True) for a in F]")
        sheet("hands")
    if {"walk", "all"} & set(wanted):
        do(FOES + "[a.set_actor_hidden_in_game(True) or a.set_actor_tick_enabled(False) for a in F]")
        for name, speed_, yaws in (("walks", 200, (150, -60)), ("runs", 560, (150, -60, 0))):
            do("p.set_actor_location(G.get_actor_of_class(w, unreal.PlayerStart).get_actor_location(), False, True)")
            do(f'p.get_component_by_class(unreal.CharacterMovementComponent).set_editor_property("max_walk_speed", {speed_}, unreal.PropertyAccessChangeNotifyMode.NEVER)')
            end = time.time() + 1.3
            while time.time() < end:
                do("p.add_movement_input(p.get_actor_forward_vector(), 1.0, True)")
            slow(.002)
            for yaw in yaws:
                shoot(f"{name} {yaw}", -6, yaw)
            slow(1)
        do(FOES + "[a.set_actor_hidden_in_game(False) or a.set_actor_tick_enabled(True) for a in F]")
        sheet("walk")
        back()
    if {"fall", "all"} & set(wanted):
        do(f'p.set_editor_property("Safe", 0.0); p.call_method("Hurt", (500.0, p.get_actor_location() + p.get_actor_forward_vector() * 100))')
        time.sleep(.45)
        slow(.002)
        shoot("she falls", -14, 130)
        slow(1)
        time.sleep(1.6)
        shoot("she lies", -20, 110)
        sheet("fall")
        return
    STILL = 'p.set_editor_property("Safe", 60.0); '                                     # nothing hurts her while the pictures are taken
    if {"sword", "all"} & set(wanted):
        for k, (name, wait) in enumerate((("SlashA", .31), ("SlashB", .30), ("SlashC", .46))):
            do(STILL + NEAR % ("Ghoul", 150))
            do(f'p.set_editor_property("Combo", {k}); p.set_editor_property("Busy", 0.0)')
            at("Slash", wait, name, -10, 62)
            time.sleep(.8)
            print(do(SAY), flush=True)
        sheet("sword")
    if {"bow", "all"} & set(wanted):
        do(STILL + NEAR % ("Ghoul", 900))
        do('p.set_editor_property("Busy", 0.0); p.call_method("Shoot"); c = G.get_player_controller(w, 0); c.set_control_rotation(unreal.Rotator(roll=0, pitch=-4, yaw=p.get_actor_rotation().yaw))')
        time.sleep(1.4)
        shoot("drawn", -4, 0)
        do('p.set_editor_property("Loose", True)')
        slow(.25)
        time.sleep(.35)
        slow(.002)
        shoot("the arrow flies", -4, 0)
        slow(1)
        time.sleep(1)
        print(do(SAY), flush=True)
        sheet("bow")
    if {"blade", "all"} & set(wanted):
        do(STILL + NEAR % ("Ghoul", 700))
        do('p.set_editor_property("Busy", 0.0)')
        at("Throw", .28, "she throws", -8, 40)
        slow(.25)
        time.sleep(1.1)
        slow(.002)
        shoot("the blade flies", -10, 0)
        slow(1)
        time.sleep(1.6)
        print("blade is back:", do('r = not p.get_editor_property("BladeOut")'), do(SAY), flush=True)
        sheet("blade")
    if {"dash", "all"} & set(wanted):
        do(STILL + 'p.set_editor_property("Busy", 0.0)')
        a = do("r = [round(p.get_actor_location().x), round(p.get_actor_location().y)]")
        at("Dash", .16, "dash", -8, 70)
        time.sleep(.6)
        print("from", a, "to", do("r = [round(p.get_actor_location().x), round(p.get_actor_location().y)]"), flush=True)
        sheet("dash")
    if {"boss", "all"} & set(wanted):
        do(STILL + NEAR % ("Boss", 900))
        time.sleep(1.6)
        shoot("the boss wakes", -4, 0)
        time.sleep(2.6)
        do(STILL + NEAR % ("Boss", 330))
        for kind, name, wait, far in ((1, "smash", 1.36, 560.0), (2, "sweep", .95, 200.0)):
            do(BIG + 'b.set_editor_property("Busy", 0.0); b.set_editor_property("Pause", 0.0)')
            for _ in range(12):                                                         # it chooses by itself: wait until it does this one
                do(BIG + f'b.set_editor_property("Busy", 0.0); b.call_method("Attack", ({far},)); r = b.get_editor_property("Kind")')
                if f", {kind}]" in do(BIG + 'r = b.get_editor_property("Kind")'):
                    break
            slow(.25)
            time.sleep(wait / .25)
            slow(.002)
            shoot(name, -6, 0)
            slow(1)
            time.sleep(1.5)
        print(do(SAY), flush=True)
        do(BIG + 'b.call_method("Hurt", (330.0, p.get_actor_location(), 100.0))')
        time.sleep(2.4)
        print("at half its life:", do(SAY), flush=True)
        shoot("it roars, more ghouls rise", -8, 0)
        do(BIG + 'b.call_method("Hurt", (400.0, p.get_actor_location(), 100.0))')
        time.sleep(3.2)
        shoot("victory", -12, 0)
        time.sleep(3.6)
        shoot("it crumbles", -12, 0)
        print(do(SAY), do('r = G.get_game_mode(w).get_editor_property("Won")'), flush=True)
        sheet("boss")
    back()


if __name__ == "__main__":
    main()
