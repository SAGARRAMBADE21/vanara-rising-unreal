"""Puts pictures next to each other on grey. python row.py out.jpg a.png b.png ..."""
import sys
from PIL import Image
a = [Image.open(p).convert("RGBA") for p in sys.argv[2:]]; w = Image.new("RGB", (sum(x.width for x in a), max(x.height for x in a)), (74, 80, 84)); x0 = 0
for x in a: w.paste(x, (x0, 0), x); x0 += x.width
w.save(sys.argv[1], quality=88)
