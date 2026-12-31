"""Walks the figure by itself along points and says where it got stuck or fell: python check/way.py <seconds> x,y x,y ... -> Saved/check/way_<n>.jpg
The figure is put on the first point and walks to the others; points are metres on the valley's map. "lake" instead of points: from the lake along the river to its exit and into the valley mouth, 6 minutes; "lake2/7" is the second of seven parts of that way, "lake3-7/7" the third to the last."""
import atexit
import json
import math
import sys
import time

from game import do, picture, script, start

STEP = '''
import json, math, sys, types, unreal
box = sys.modules["way_box"] = types.ModuleType("way_box")
box.route, box.goal, box.slow, box.aside, box.stuck, box.track, box.t, box.off, box.tries, box.turn = %s, 0, 0.0, 0.0, [], [], 0.0, False, 0, 0
see = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
def step(d):
    w = see.get_game_world()
    who = w and unreal.GameplayStatics.get_player_character(w, 0)
    if not who or box.off or box.t > %f:                       # ends by itself, in case this script is cut off
        return
    box.t += d
    at, v = who.get_actor_location(), who.get_velocity().length()
    x, y = at.x / 100 + 2032, at.y / 100 + 2032
    if not box.track or box.t - box.track[-1][0] > .5:
        box.track.append([round(box.t, 1), round(x, 1), round(y, 1), round(at.z / 100, 1), round(v / 100, 1), bool(who.get_editor_property("Swimming"))])
    if box.goal >= len(box.route):
        return
    gx, gy = box.route[box.goal]
    if math.hypot(gx - x, gy - y) < 6:
        box.goal += 1; box.tries = 0
        return
    turn = math.degrees(math.atan2(gy - y, gx - x))
    box.slow = box.slow + d if v < 60 else 0.0
    if box.slow > .5:
        if not box.stuck or math.hypot(box.stuck[-1][0] - x, box.stuck[-1][1] - y) > 4:
            box.tries = 0
        box.tries += 1; box.stuck.append([round(x), round(y)]); box.slow = 0.0                  # right, left, right again, each time further and longer
        box.turn = (60 + 20 * min(box.tries, 5)) * (1 if box.tries %% 2 else -1); box.aside = box.t + .6 + .35 * min(box.tries, 6)
    a = math.radians(turn + (box.turn if box.aside > box.t else 0))
    who.add_movement_input(unreal.Vector(math.cos(a), math.sin(a), 0), 1.0, False)
    c = unreal.GameplayStatics.get_player_controller(w, 0); now = c.get_control_rotation()
    c.set_control_rotation(unreal.Rotator(0, -8, now.yaw + ((turn - now.yaw + 180) %% 360 - 180) * min(1, d * 2)))
box.handle = unreal.register_slate_post_tick_callback(step)
"on"'''
OFF = '''
import sys, unreal
b = sys.modules.pop("way_box", None)
if b:
    b.off = True
    unreal.unregister_slate_post_tick_callback(b.handle)
"off"'''                                                     # or it goes on steering the figure, also when somebody plays
seconds = float(sys.argv[1])
if sys.argv[2].startswith("lake"):
    route = [(2790, 2640), (2870, 2668), (2960, 2668)]
    line = [(p["x"], p["y"]) for p in json.load(open("land/water.json"))["river_out"]][3:]
    for a, b in zip(line[::3], line[1::3]):                    # 32 m beside the river, on its right bank
        s = math.hypot(b[0] - a[0], b[1] - a[1])
        route.append((a[0] - (b[1] - a[1]) / s * 32, a[1] + (b[0] - a[0]) / s * 32))
    route += [(4090, 3735), (4200, 3712), (4300, 3706), (4400, 3692)]
    if "/" in sys.argv[2]:                                     # cut at the points that divide the length evenly
        part, of = sys.argv[2][4:].split("/")
        first, last, of = int(part.split("-")[0]), int(part.split("-")[-1]), int(of)
        far = [0.0]
        for a, b in zip(route, route[1:]):
            far.append(far[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
        cut = [min(range(len(far)), key=lambda i: abs(far[i] - far[-1] * k / of)) for k in range(of + 1)]
        route = route[cut[first - 1]:cut[last] + 1]
        print(f"{far[cut[last]] - far[cut[first - 1]]:.0f} m of {far[-1]:.0f}", route[0], "to", route[-1])
else:
    route = [tuple(map(float, p.split(","))) for p in sys.argv[2:]]
start()
x, y = route[0]


def put(x, y):
    do(f"X, Y = {(x - 2032) * 100}, {(y - 2032) * 100}; h = unreal.SystemLibrary.line_trace_single(w, unreal.Vector(X, Y, 90000), unreal.Vector(X, Y, -5000), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [p], unreal.DrawDebugTrace.NONE, True); "
       f"p.set_actor_location(unreal.Vector(X, Y, h.to_tuple()[4].z + 100), False, True)")


put(x, y)
time.sleep(1)
script(OFF)
atexit.register(script, OFF)
script(STEP % (json.dumps(route[1:]), seconds + 20))
end, n, state = time.time() + seconds, 0, None                  # one picture every 15 seconds
while time.time() < end:
    n += 1
    picture(f"Saved/check/way_{n}.jpg", "960x540")
    state = json.loads(json.loads(script('import json, sys\nb = sys.modules["way_box"]\njson.dumps([b.goal, len(b.route), b.stuck, b.track[-1], b.tries])'))["returnValue"])
    if state[0] >= state[1]:
        break
    if state[4] > 9:                                           # no way round found: goes on from the next point
        print("gave up at", state[2][-1], flush=True)
        put(*route[state[0] + 1])
    time.sleep(max(0, min((seconds - 8) / 6 - 3, 12)) if seconds > 30 else 0)
track = json.loads(json.loads(script('import json, sys\nb = sys.modules["way_box"]; b.off = True\njson.dumps(b.track)'))["returnValue"])
json.dump(track, open("Saved/check/way.json", "w"))
print("points reached", state[0], "of", state[1], "| stuck at", state[2], "| end", track[-1], "| lowest", min(t[3] for t in track), "highest", max(t[3] for t in track), "| swam", sum(t[5] for t in track) * .5, "s |", n, "pictures")
do("p.set_actor_location(G.get_actor_of_class(w, unreal.PlayerStart).get_actor_location(), False, True)")      # so that game.stop() does not take this for a player's walk
