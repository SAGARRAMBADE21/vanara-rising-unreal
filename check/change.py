"""A soft change from one sky to another, seen every two seconds: python check/change.py <from> <to> [seconds, default 4] -> Saved/check/change.jpg. Numbers of the skies as in check/skies.py."""
import sys
import time

from game import do, picture, start
from PIL import Image

old, new, seconds = sys.argv[1], sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 4
start()
do("c = G.get_player_controller(w, 0); s = G.get_actor_of_class(w, unreal.PlayerStart).get_actor_rotation(); c.set_control_rotation(unreal.Rotator(roll=0, pitch=6, yaw=s.yaw))")
do(f'sky.call_method("Choose", args=({old}, 0.1))')
time.sleep(10)
first = float(do("pass").split(",")[1])
do(f'sky.call_method("Choose", args=({new}, {seconds}))')
sheet, when = Image.new("RGB", (1920, 1620)), []
for i in range(6):
    when.append(round(float(do("pass").split(",")[1]) - first, 1))
    sheet.paste(Image.open(picture("Saved/check/now.jpg", "960x540")), (i % 2 * 960, i // 2 * 540))
    time.sleep(.3)
sheet.save("Saved/check/change.jpg", quality=88)
print("seconds after the choice:", when, "| pictures a second now:", do("r = round(1 / G.get_world_delta_seconds(w))"))
