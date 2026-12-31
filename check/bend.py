"""Do small plants bend away from the figure? Two pictures from the same place, left without and right with the bending: python check/bend.py [x y] -> Saved/check/bend.jpg
x and y are metres on the map (test spot: metres from the middle + 2032); without them it is a place with many herbs by the valley's river."""
import sys
import time

from game import do, picture, start
from PIL import Image

x, y = [float(v) for v in sys.argv[1:3]] if len(sys.argv) > 2 else (3191.4, 2686.5)
start()
do(f"X, Y = {(x - 2032) * 100}, {(y - 2032) * 100}; h = unreal.SystemLibrary.line_trace_single(w, unreal.Vector(X, Y, 90000), unreal.Vector(X, Y, -5000), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [p], unreal.DrawDebugTrace.NONE, True); "
   "p.set_actor_location(unreal.Vector(X, Y, h.to_tuple()[4].z + 100), False, True)")
do("c = G.get_player_controller(w, 0); c.set_control_rotation(unreal.Rotator(roll=0, pitch=-32, yaw=-90))")
time.sleep(9)                                          # grass grows at the new place
wake = 'k = next(a for a in G.get_all_actors_of_class(w, unreal.Actor) if a.get_class().get_name() == "Wake_C"); k.set_actor_tick_enabled(%s); '
do(wake % "False" + 'f = unreal.load_asset("/Game/Corner/Bend/Figure"); [unreal.MaterialLibrary.set_vector_parameter_value(w, f, n, unreal.LinearColor(0, 0, -1000000, 0)) for n in ("Now", "Soon", "Late")]')
time.sleep(1)
sheet = Image.new("RGB", (1920, 1080))
sheet.paste(Image.open(picture("Saved/check/now.jpg")).crop((320, 0, 1280, 900)).resize((960, 900)), (0, 0))
do(wake % "True")
time.sleep(3)
sheet.paste(Image.open(picture("Saved/check/now.jpg")).crop((320, 0, 1280, 900)).resize((960, 900)), (960, 0))
sheet.crop((0, 0, 1920, 900)).save("Saved/check/bend.jpg", quality=90)
print(do(f"a = p.get_actor_location(); s = G.get_actor_of_class(w, unreal.PlayerStart); r = [round(a.x), round(a.y), round(a.z)]; "
         f"p.set_actor_location(s.get_actor_location(), False, True) if abs(a.x - {(x - 2032) * 100}) + abs(a.y - {(y - 2032) * 100}) < 100 else None"))      # back to the start, so that game.stop() does not take this for a player's walk
