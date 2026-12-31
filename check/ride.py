"""Mounting, riding and dismounting in the running game: python check/ride.py [x,y] -> Saved/check/ride.jpg
x,y are metres on the valley's map; without them it begins at the start. Says what happens at every step: is the unicorn there,
does it come, does she sit on it, how fast it gets, does she get off again."""
import sys
import time

from game import do, picture, script, start
from PIL import Image

SEE = 'c = G.get_player_controller(w, 0); a = p.get_actor_rotation().yaw; c.set_control_rotation(unreal.Rotator(roll=0, pitch=%s, yaw=a + (%s)))'
HORSE = 'h = next((a for a in G.get_all_actors_of_class(w, unreal.Character) if a.get_class().get_name() == "BP_Unicorn_C"), None); '
SAY = HORSE + ('r = dict(riding=p.get_editor_property("Riding"), speed=round(p.get_velocity().length()), swims=p.get_editor_property("Swimming"), waits=round(p.get_distance_to(h)) if h else None, '
               'hangs_on=str(p.mesh.get_attach_socket_name()), moves=p.mesh.get_anim_instance().get_class().get_name() if p.mesh.get_anim_instance() else None, radius=round(p.capsule_component.get_unscaled_capsule_radius()))')
WALK = '''
import sys, types, unreal
box = sys.modules["elf_box"] = types.ModuleType("elf_box")
box.t, box.last = 0.0, %s
see = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
def step(d):
    w = see.get_game_world(); who = w and unreal.GameplayStatics.get_player_character(w, 0); box.t += d
    if who and box.t < box.last:
        who.add_movement_input(unreal.MathLibrary.rotate_angle_axis(who.get_actor_forward_vector(), %s, unreal.Vector(0, 0, 1)), 1.0, False)
    else:
        unreal.unregister_slate_post_tick_callback(box.handle)
box.handle = unreal.register_slate_post_tick_callback(step)
"moving"
'''
shots = []


def shoot(name, pitch, yaw):
    do(SEE % (pitch, yaw))
    time.sleep(1.0)
    print(name, do(SAY), flush=True)
    shots.append(Image.open(picture("Saved/check/now.jpg")).crop((350, 0, 1250, 900)))


start(9)
if len(sys.argv) > 1:
    x, y = (float(v) for v in sys.argv[1].split(","))
    do(f"X, Y = {(x - 2032) * 100}, {(y - 2032) * 100}; h = unreal.SystemLibrary.line_trace_single(w, unreal.Vector(X, Y, 90000), unreal.Vector(X, Y, -5000), unreal.TraceTypeQuery.ECC_VISIBILITY, False, [p], unreal.DrawDebugTrace.NONE, True); "
       "p.set_actor_location(unreal.Vector(X, Y, h.to_tuple()[4].z + 100), False, True)")
    time.sleep(7)
    print("called", do('p.call_method("Ride"); ' + SAY))
    time.sleep(4)
shoot("waiting", -8, 150)
do('p.call_method("Ride")')
time.sleep(1.2)
shoot("mounted, from the side", -6, 85)
shoot("mounted, from behind", -8, 0)
script(WALK % (11, 4))
time.sleep(4.2)
shoot("riding", -8, 60)
time.sleep(1.2)
shoot("riding fast", -8, 0)
time.sleep(4.5)
print("stopped", do(SAY))
do('p.call_method("Ride")')
time.sleep(1.2)
shoot("dismounted", -8, 30)
do("p.set_actor_location(G.get_actor_of_class(w, unreal.PlayerStart).get_actor_location(), False, True)")
sheet = Image.new("RGB", (2700, 1800))
for i, s in enumerate(shots):
    sheet.paste(s, (900 * (i % 3), 900 * (i // 3)))
sheet.resize((1800, 1200), Image.LANCZOS).save("Saved/check/ride.jpg", quality=92)
