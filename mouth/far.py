"""The valley mouth, step 2: the two pieces of the backdrop mountains (land/far.py) that lie where the new land is, made again with a hole for it.
python mouth/far.py -> Saved/mouth/far_2_3.glb, far_3_3.glb. The first pieces stay as they are."""
import json
import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = None
code = open("land/far.py", encoding="utf8").read()
m = json.load(open("mouth/ground.json"))
W, E_, N_, S_ = m["left"], m["left"] + m["points"][0] - 1, m["top"], m["top"] + m["points"][1] - 1
start, end = code.index("import json"), code.index("xs, ys = (")
code = code[start:end].replace('sys.argv[1]', '"../sources/yosemite/yosemite_2m.npy"').replace('OUT = Path("ground/work/far")', 'OUT = Path("Saved/mouth")')
for was, now in (("x, y = np.arange(x0, x1 + 1, cell), np.arange(y0, y1 + 1, cell)",                                       # the borders of the hole are lines of the grid
                  "x, y = np.unique(np.r_[np.arange(x0, x1 + 1, cell), W, E_]), np.unique(np.r_[np.arange(y0, y1 + 1, cell), [k for k in (N_, S_) if y0 < k < y1]]).astype(int)"),
                 ("np.gradient(h, cell)", "np.gradient(h, y, x)"),
                 ("    faces = [np.c_[a, c, b], np.c_[b, c, d]]\n",
                  "    hole = ((x[:-1] >= W) & (x[1:] <= E_))[None, :] & ((y[:-1] >= N_) & (y[1:] <= S_))[:, None]\n    keep = ~hole.ravel()\n    a, b, c, d = a[keep], b[keep], c[keep], d[keep]\n    faces = [np.c_[a, c, b], np.c_[b, c, d]]\n"),
                 ("    faces += [np.c_[rim, nxt, m], np.c_[nxt, mn, m]]\n",                                                 # no curtain between the valley and the new land: it stuck out of the river bank
                  "    side = lambda i: (x[i % cols] == W) & (y[i // cols] >= N_) & (y[i // cols] <= S_)\n    k = ~(side(rim) & side(nxt))\n    faces += [np.c_[rim, nxt, m][k], np.c_[nxt, mn, m][k]]\n"),
                 ("    points, ups, faces = np.r_[points, low]",
                  "    iy, ix = np.where((y >= N_) & (y <= S_))[0], np.where((x >= W) & (x <= E_))[0]\n    for line in (n[iy[0], ix] if y[iy[0]] == N_ and N_ > y0 else None, n[iy[-1], ix] if y[iy[-1]] == S_ else None, n[iy, ix[-1]]):      # a curtain round the hole too, seen from both sides\n"
                  "        if line is not None:\n            base = len(points) + len(low); low = np.r_[low, points[line] - (0, 40, 0)]; rim = np.r_[rim, line]; q = base + np.arange(len(line)); p0, p1, q0, q1 = line[:-1], line[1:], q[:-1], q[1:]\n"
                  "            faces += [np.c_[p0, p1, q0], np.c_[p1, q1, q0], np.c_[p1, p0, q0], np.c_[p1, q0, q1]]\n    points, ups, faces = np.r_[points, low]")):
    assert code.count(was) == 1, was
    code = code.replace(was, now)
space = dict(__name__="far", W=W, E_=E_, N_=N_, S_=S_)
exec(compile(code, "far.py", "exec"), space)
for r, c, y0, y1 in ((2, 3, -2032, 2032), (3, 3, 2032, 6096)):
    print(f"far_{r}_{c}", space["tile"](f"far_{r}_{c}", 2032, 6096, y0, y1, 8), "triangles")
