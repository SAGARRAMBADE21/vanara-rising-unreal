"""The skies, step 4a: takes the five pictures for the menu's cards in the running game, without the figure: python sky/cards.py [skies, e.g. 34] -> sky/cards/0.jpg to 4.jpg"""
import os
import sys
import time

sys.path.insert(0, "check")
from game import do, picture, start
from PIL import Image

SIZE = (450, 282)                       # one and a half times the size on a full HD screen, so that it stays sharp on larger ones
VIEWS = ((0, 9), (0, 9), (-38, 7), (0, 12), (0, 13))        # for each sky: degrees to the right of the view at the start, degrees up
os.makedirs("sky/cards", exist_ok=True)
start()
do("p.set_actor_hidden_in_game(True)")
for i in map(int, sys.argv[1] if len(sys.argv) > 1 else "01234"):
    right, up = VIEWS[i]
    do(f'G.get_player_controller(w, 0).set_control_rotation(unreal.Rotator(roll=0, pitch={up}, yaw=G.get_actor_of_class(w, unreal.PlayerStart).get_actor_rotation().yaw + {right})); sky.call_method("Choose", args=({i}, 0.1))')
    time.sleep(6)                                      # exposure and bounced light need a moment
    im = Image.open(picture(f"Saved/check/card_{i}.jpg"))
    w = im.height * SIZE[0] / SIZE[1]
    im.resize(SIZE, Image.LANCZOS, ((im.width - w) / 2, 0, (im.width + w) / 2, im.height)).save(f"sky/cards/{i}.jpg", quality=90)
