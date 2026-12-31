"""Puts pictures side by side: python strip.py out.jpg a.png b.png ... [--cols n] [--grid] """
import sys
from PIL import Image
a = sys.argv[1:]
cols = int(a[a.index("--cols") + 1]) if "--cols" in a else 99
if "--cols" in a: i = a.index("--cols"); del a[i:i + 2]
im = [Image.open(p).convert("RGB") for p in a[1:]]
rows = [im[i:i + cols] for i in range(0, len(im), cols)]
W = max(sum(i.width for i in r) for r in rows); H = sum(max(i.height for i in r) for r in rows)
o = Image.new("RGB", (W, H), (20, 20, 22)); y = 0
for r in rows:
    x = 0
    for i in r: o.paste(i, (x, y)); x += i.width
    y += max(i.height for i in r)
o.save(a[0], quality=92)
