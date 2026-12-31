"""Pictures of the five skies in the running game: python check/skies.py [modes, e.g. 034] [degrees to the right] [degrees up] [x,y] -> Saved/check/sky_<mode>.jpg
x,y is another place than the start, in metres on the valley's map. 0 Day, 1 Sunrise, 2 Sunset, 3 Night, 4 Northern Lights"""
import sys
import time

from game import do, picture, start

modes, right, up, place = (sys.argv[1:] + ["01234", "0", "4", ""][len(sys.argv) - 1:])[:4]
start()
do(f'c = G.get_player_controller(w, 0); s = G.get_actor_of_class(w, unreal.PlayerStart).get_actor_rotation(); c.set_control_rotation(unreal.Rotator(roll=0, pitch={up}, yaw=s.yaw + {right}))')
if place:
    x, y = map(float, place.split(","))
    do(f"X, Y = {(x - 2032) * 100}, {(y - 2032) * 100}; h = unreal.SystemLibrary.line_trace_single(w, unreal.Vector(X, Y, 90000), unreal.Vector(X, Y, -5000), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [p], unreal.DrawDebugTrace.NONE, True); "
       f"p.set_actor_location(unreal.Vector(X, Y, h.to_tuple()[4].z + 100), False, True)")
    time.sleep(8)                                      # the plants grow at the new place
for m in modes:
    do(f'sky.call_method("Choose", args=({m}, 0.1))')
    time.sleep(6)                                      # exposure and bounced light need a moment
    print(picture(f"Saved/check/sky_{m}.jpg"))
if place:
    do("p.set_actor_location(G.get_actor_of_class(w, unreal.PlayerStart).get_actor_location(), False, True)")      # so that game.stop() does not take this for a player's walk
