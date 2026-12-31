"""The elf in the running game: pictures while she stands, walks, runs into a turn and jumps: python check/elf.py [x,y] -> Saved/check/elf.jpg
x,y are metres on the valley's map; without them she stays at the start. Prints her mesh, her movements, her speed and the side
she is seen from (0 from behind, 180 from the front: the mouse must be able to go around her)."""
import sys
import time

from game import do, picture, script, start
from PIL import Image

SEE = 'c = G.get_player_controller(w, 0); a = p.get_actor_rotation().yaw; c.set_control_rotation(unreal.Rotator(roll=0, pitch=%s, yaw=a + (%s))); '
SAY = 'c = G.get_player_controller(w, 0); v = p.get_velocity(); r = [p.mesh.get_skeletal_mesh_asset().get_name(), p.mesh.get_anim_instance().get_class().get_name() if p.mesh.get_anim_instance() else "NO MOVEMENTS", round(v.length()), "in the air" if p.character_movement.is_falling() else "", "seen from", round((c.get_control_rotation().yaw - p.get_actor_rotation().yaw) % 360)]'
WALK = '''
import sys, types, unreal
box = sys.modules["elf_box"] = types.ModuleType("elf_box")
box.t, box.turn, box.on = 0.0, %s, True
see = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
def step(d):
    w = see.get_game_world()
    who = w and unreal.GameplayStatics.get_player_character(w, 0)
    box.t += d
    if who and box.on and box.t < 9:
        who.add_movement_input(unreal.MathLibrary.rotate_angle_axis(who.get_actor_forward_vector(), box.turn, unreal.Vector(0, 0, 1)), %s, False)
    elif box.on:
        box.on = False; unreal.unregister_slate_post_tick_callback(box.handle)
box.handle = unreal.register_slate_post_tick_callback(step)
"walking"
'''


def main():
    start(9)
    if len(sys.argv) > 1:
        x, y = (float(v) for v in sys.argv[1].split(","))
        do(f"X, Y = {(x - 2032) * 100}, {(y - 2032) * 100}; h = unreal.SystemLibrary.line_trace_single(w, unreal.Vector(X, Y, 90000), unreal.Vector(X, Y, -5000), unreal.TraceTypeQuery.ECC_VISIBILITY, False, [p], unreal.DrawDebugTrace.NONE, True); "
           "p.set_actor_location(unreal.Vector(X, Y, h.to_tuple()[4].z + 100), False, True)")
        time.sleep(8)
    shots = []

    def shoot(name, pitch, yaw):
        do(SEE % (pitch, yaw))
        time.sleep(1.2)
        print(name, do(SAY), flush=True)
        shots.append(Image.open(picture("Saved/check/now.jpg")).crop((350, 0, 1250, 900)))
    shoot("stands, from behind", -8, 0)
    shoot("stands, from the front", -4, 170)
    shoot("stands, from the side", -6, 80)
    for name, turn, much in (("walks", 0, .35), ("runs", 0, 1.0), ("runs in a circle", 25, 1.0)):
        script(WALK % (turn, much))
        time.sleep(1.5)
        shoot(name, -8, {"walks": 150, "runs": 90}.get(name, 35))
        time.sleep(1)
    do("p.jump()")
    time.sleep(.25)
    print("jumps", do(SAY))
    do("p.set_actor_location(G.get_actor_of_class(w, unreal.PlayerStart).get_actor_location(), False, True)")
    sheet = Image.new("RGB", (2700, 1800))
    for i, s in enumerate(shots):
        sheet.paste(s, (900 * (i % 3), 900 * (i // 3)))
    sheet.resize((1800, 1200), Image.LANCZOS).save("Saved/check/elf.jpg", quality=92)


main()
