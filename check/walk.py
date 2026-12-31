"""Lets the figure walk the route of unreal/walktest.py and takes pictures on the way: python check/walk.py <seconds> [x,y x,y ...] -> Saved/check/walk_<n>.jpg, and how many pictures a second the game made.
The points are metres on the map (test spot: metres from the middle + 2032); without points it takes those of the last time, in Saved/route.json.
Switch the background slowdown off before it (unreal/calm.py), or everything runs at 8 pictures a second."""
import json
import os
import sys
import time

from game import not_playing, picture, script

not_playing()
if len(sys.argv) > 2 or not os.path.exists("Saved/route.json"):
    json.dump([[float(v) for v in a.split(",")] for a in sys.argv[2:]], open("Saved/route.json", "w"))
end = time.time() + float(sys.argv[1] if len(sys.argv) > 1 else 40)
print(script(open("unreal/walktest.py", encoding="utf8").read()))
time.sleep(8)
n = 0
while time.time() < end:
    n += 1
    picture(f"Saved/check/walk_{n}.jpg")
    time.sleep(3)
open("Saved/stop", "w").close()                         # walktest_read.py then ends the game
print(script(open("unreal/walktest_read.py", encoding="utf8").read())[:300])
frames, passed, by = json.load(open("Saved/walk.json"))["frames"], 0, {}
for ms in frames:
    passed += ms / 1000
    by.setdefault(int(passed // 5), []).append(ms)
print("pictures a second, every 5 seconds:", [round(1000 * len(v) / sum(v)) for v in by.values()])
