"""Pictures of the five skies in the running game: python check/skies.py [modes, e.g. 034] [degrees to the right] [degrees up] -> Saved/check/sky_<mode>.jpg
0 Day, 1 Sunrise, 2 Sunset, 3 Night, 4 Northern Lights"""
import sys
import time

from game import do, picture, start

modes, right, up = (sys.argv[1:] + ["01234", "0", "4"][len(sys.argv) - 1:])[:3]
start()
do(f'c = G.get_player_controller(w, 0); s = G.get_actor_of_class(w, unreal.PlayerStart).get_actor_rotation(); c.set_control_rotation(unreal.Rotator(roll=0, pitch={up}, yaw=s.yaw + {right}))')
for m in modes:
    do(f'sky.call_method("Choose", args=({m}, 0.1))')
    time.sleep(6)                                      # exposure and bounced light need a moment
    print(picture(f"Saved/check/sky_{m}.jpg"))
