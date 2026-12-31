"""What grows on the forest floor, seen from eye height in the running game: python check/plants.py x,y,degrees [x,y,degrees ...] -> Saved/check/plants.jpg
x, y are metres on the valley's map, degrees the direction to look in (0 = east, 90 = south)."""
import sys
import time

from game import do, picture, start
from PIL import Image

places = [tuple(map(float, a.split(","))) for a in sys.argv[1:]]
sheet = Image.new("RGB", (960 * min(2, len(places)), 540 * ((len(places) + 1) // 2)))
start()
for i, (x, y, turn) in enumerate(places):
    do(f"X, Y = {(x - 2032) * 100}, {(y - 2032) * 100}; h = unreal.SystemLibrary.line_trace_single(w, unreal.Vector(X, Y, 90000), unreal.Vector(X, Y, -5000), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [p], unreal.DrawDebugTrace.NONE, True); "
       f"p.set_actor_location(unreal.Vector(X, Y, h.to_tuple()[4].z + 100), False, True); G.get_player_controller(w, 0).set_control_rotation(unreal.Rotator(roll=0, pitch=-10, yaw={turn}))")
    time.sleep(25 if len(places) == 1 else 14)             # the plants grow at the new place, Unreal makes one patch of one model per frame
    sheet.paste(Image.open(picture(f"Saved/check/plants_{i}.jpg")).resize((960, 540)), (i % 2 * 960, i // 2 * 540))
    print(x, y, "done", flush=True)
sheet.save("Saved/check/plants.jpg", quality=88)
do("p.set_actor_location(G.get_actor_of_class(w, unreal.PlayerStart).get_actor_location(), False, True)")      # so that game.stop() does not take this for a player's walk
