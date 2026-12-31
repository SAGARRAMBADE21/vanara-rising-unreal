"""Draws a measuring grid over a straight-on picture: python grid.py in.png out.png cx cz span step [mirror] (metres)"""
import sys
from PIL import Image, ImageDraw
i, o, cx, cz, span, st = sys.argv[1], sys.argv[2], *map(float, sys.argv[3:7]); m = -1 if len(sys.argv) > 7 else 1
im = Image.open(i).convert("RGB"); W, H = im.size; k = max(W, H) / span; d = ImageDraw.Draw(im, "RGBA")
n = int(span / st) + 2
for a in range(-n, n):
    u = round(cx / st) * st + a * st; X = W / 2 + m * (u - cx) * k
    if 0 < X < W: d.line((X, 0, X, H), fill=(255, 220, 0, 150 if a % 2 == 0 else 60)); d.text((X + 2, 2), f"{u:.3f}".rstrip("0"), fill=(255, 255, 0))
    w = round(cz / st) * st + a * st; Y = H / 2 - (w - cz) * k
    if 0 < Y < H: d.line((0, Y, W, Y), fill=(0, 255, 255, 150 if a % 2 == 0 else 60)); d.text((2, Y + 1), f"{w:.3f}".rstrip("0"), fill=(0, 255, 255))
im.save(o)
