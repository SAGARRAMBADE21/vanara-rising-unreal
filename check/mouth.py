"""The valley mouth in the running game: pictures from the way in, and the speed there: python check/mouth.py [place ...], two or three at a time -> Saved/check/mouth_<place>.jpg and mouth.jpg
A place is the figure's place in the level (metres) and the direction it looks in (degrees, 0 = east, 90 = south)."""
import sys
import time

from game import do, picture, start
from PIL import Image

PLACES = {"exit": (1990, 1672, 5), "seam": (2045, 1682, 175), "way": (2180, 1652, 0), "gate": (2300, 1672, -5), "spot": (2451, 1654, 175), "tower": (2416, 1653, 100), "water": (2380, 1665, 0), "end": (2560, 1640, 170)}
count = lambda: float(do("r = unreal.SystemLibrary.get_frame_count()").strip("[]").split(",")[2])
start()
names = sys.argv[1:] or ["way", "spot"]
sheet = Image.new("RGB", (1920, 540 * ((len(names) + 1) // 2)))
for i, n in enumerate(names):
    x, y, turn = PLACES[n]
    do(f"X, Y = {x * 100}, {y * 100}; h = unreal.SystemLibrary.line_trace_single(w, unreal.Vector(X, Y, 90000), unreal.Vector(X, Y, -5000), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [p], unreal.DrawDebugTrace.NONE, True); "
       "p.set_actor_location(unreal.Vector(X, Y, h.to_tuple()[4].z + 100), False, True)")
    do(f"c = G.get_player_controller(w, 0); c.set_control_rotation(unreal.Rotator(roll=0, pitch=-6, yaw={turn}))")
    time.sleep(5)
    a, t = count(), time.time()
    time.sleep(2)
    b, u = count(), time.time()
    sheet.paste(Image.open(picture(f"Saved/check/mouth_{n}.jpg")).resize((960, 540)), (i % 2 * 960, i // 2 * 540))
    print(n, f"{(b - a) / (u - t):.0f} pictures a second,", do("s = G.get_actor_of_class(w, unreal.DirectionalLight); a = p.get_actor_location(); r = [round(a.x / 100), round(a.y / 100), round(a.z / 100, 1), 'sun', round(-s.get_actor_rotation().pitch, 1)]"), flush=True)
sheet.save("Saved/check/mouth.jpg", quality=88)
do("p.set_actor_location(G.get_actor_of_class(w, unreal.PlayerStart).get_actor_location(), False, True)")      # so that game.stop() does not take this for a player's walk
