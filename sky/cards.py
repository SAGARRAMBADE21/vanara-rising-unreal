"""The skies, step 4a: cuts the five pictures of the running game to the size of the menu's cards.
First python check/skies.py 01234 <degrees to the right> <degrees up>, look at Saved/check/sky_<mode>.jpg, then python sky/cards.py -> sky/cards/0.jpg to 4.jpg"""
import os

from PIL import Image

SIZE = (450, 282)                       # one and a half times the size on a full HD screen, so that it stays sharp on larger ones
os.makedirs("sky/cards", exist_ok=True)
for i in range(5):
    im = Image.open(f"Saved/check/sky_{i}.jpg")
    w = im.height * SIZE[0] / SIZE[1]
    im.resize(SIZE, Image.LANCZOS, ((im.width - w) / 2, 0, (im.width + w) / 2, im.height)).save(f"sky/cards/{i}.jpg", quality=90)
