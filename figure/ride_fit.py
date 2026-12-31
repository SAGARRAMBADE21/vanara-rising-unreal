"""Lays the elf's train onto the unicorn's back, so that no part of it goes into the body: python figure/ride_fit.py -> figure/ride_train.json, read by figure/ride.py.
Skins both figures at rest in the saddle, looks how deep the cloth is inside the unicorn, and turns the 32 train bones
until it lies MARGIN above the skin. Runs from outside, under a minute."""
import json
import struct
import sys
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
MARGIN = 4.0                                              # cm between cloth and skin
CELL = 3.0


def read(file, every):
    """Some points of a figure: place, its bones and shares, and the bones' names and mothers; Unreal's axes, centimetres."""
    with open(file, "rb") as h:
        size = struct.unpack("<I", h.read(20)[12:16])[0]
        g, base = json.loads(h.read(size)), 28 + size

        def get(i):
            a = g["accessors"][i]
            v = g["bufferViews"][a["bufferView"]]
            kind, n = {5126: "<f4", 5123: "<u2", 5121: "u1"}[a["componentType"]], {"VEC3": 3, "VEC4": 4, "MAT4": 16}[a["type"]]
            h.seek(base + v["byteOffset"])
            return np.frombuffer(h.read(a["count"] * n * np.dtype(kind).itemsize), kind).reshape(-1, n)
        has = g["meshes"][0]["primitives"][0]["attributes"]
        p, j, w = (get(has[k])[::every] for k in ("POSITION", "JOINTS_0", "WEIGHTS_0"))
        names = [g["nodes"][i]["name"] for i in g["skins"][0]["joints"]]
    return p[:, [0, 2, 1]].astype("f8") * 100, j.astype(int), w / 65535.0, names


def skin(points, joint, share, turn, at, home):
    """turn, at: the bones now; home: the bones at rest, as (turn, place)."""
    out = np.zeros_like(points)
    for b in np.unique(joint[share > 0]):
        for k in range(4):
            m = (joint[:, k] == b) & (share[:, k] > 0)
            if m.any():
                out[m] += share[m, k, None] * (turn[b].apply(home[b][0].inv().apply(points[m] - home[b][1])) + at[b])
    return out


def unicorn():
    """The skin of the unicorn around the saddle while it stands: how high it reaches over every place, seen from the saddle."""
    import unicorn_moves as um
    p, j, w, names = read(HERE.parent / "sources/unicorn/unicorn_bones.glb", 5)
    top = None
    for frame in (0, 45, 90, 135):
        rows = um.idle()[0][frame]
        turn, at = [], []
        for i, up in enumerate(um.PARENT):
            r = R.from_quat(rows[i, 3:])
            turn.append(r if up < 0 else turn[up] * r)
            at.append(rows[i, :3] if up < 0 else at[up] + turn[up].apply(rows[i, :3]))
        q = skin(p, j, w, turn, at, [(R.identity(), um.at[i]) for i in range(len(names))])
        s = names.index("saddle")
        q = turn[s].inv().apply(q - at[s])
        top = q if top is None else np.r_[top, q]
    return top


def main():
    import ride
    body = unicorn()
    tail = (body[:, 1] < -66) & (np.abs(body[:, 0]) < 40)
    near = (np.abs(body[:, 0]) < 60) & (body[:, 1] < 10) & (body[:, 1] > -150) & (body[:, 2] > -110)
    body = body[near]
    # distance from an axis that runs through the middle of the trunk: works for the back, the flanks and the croup alike
    deep = -38.0
    way = lambda p: np.arctan2(p[:, 0], p[:, 2] - deep)
    far = lambda p: np.hypot(p[:, 0], p[:, 2] - deep)
    na, ny = 48, 60
    cell = lambda p: (np.clip(((way(p) + np.pi) / (2 * np.pi) * na).astype(int), 0, na - 1), np.clip(((p[:, 1] + 150) / 160 * ny).astype(int), 0, ny - 1))
    skin_at = np.zeros((na, ny))
    a, b = cell(body)
    np.maximum.at(skin_at, (a, b), far(body))
    from scipy.ndimage import maximum_filter
    skin_at = maximum_filter(skin_at, size=(3, 3), mode=("wrap", "nearest"))

    p, j, w, names = read(HERE.parent / "sources/elf/elf_bones.glb", 170)
    cloth = [names.index(f"train_{c}_0{k + 1}") for c in ride.CHAINS for k in range(4)]
    keep = (np.isin(j, cloth) & (w > .15)).any(1)
    p, j, w = p[keep], j[keep], w[keep]
    # everything but the 32 cloth bones stands still, so it is added up only once
    got = ride.seat(.25, 0.0)
    turn, at = {}, {}
    for n in names:                                                      # mothers come before their children in her file
        r, q = (R.from_quat(got[n][3:]), got[n][:3]) if n in got else (ride.local[n][1], ride.local[n][0])
        up = ride.up.get(n)
        turn[n], at[n] = (turn[up] * r, at[up] + turn[up].apply(q)) if up in turn else (r, q)
    home = [(ride.rest[n][1], ride.rest[n][0]) for n in names]
    still = skin(p, j, np.where(np.isin(j, cloth), 0, w), [turn[n] for n in names], [at[n] for n in names], home)
    share = np.stack([np.where(j == b, w, 0).sum(1) for b in cloth], 1)                            # point, bone
    inner = np.stack([home[b][0].inv().apply(p - home[b][1]) for b in cloth], 1)                  # each point as seen by each bone at rest
    steps = np.array([ride.local[names[b]][0] for b in cloth]).reshape(8, 4, 3)
    steps[:, 0] = ride.begins(turn["pelvis"])
    rest = np.array([home[b][0].as_matrix() for b in cloth]).reshape(8, 4, 3, 3)
    hips_turn, hips_at = turn["pelvis"].as_matrix(), at["pelvis"]
    print(f"{len(p)} points of the cloth, {len(body)} of the unicorn", flush=True)

    def cloth_now(angles):
        lift, wide = np.radians(-angles[..., 0]), np.radians(angles[..., 1])
        cx, sx, cy, sy, o, l = np.cos(lift), np.sin(lift), np.cos(wide), np.sin(wide), np.zeros((8, 4)), np.ones((8, 4))
        tx = np.stack([l, o, o, o, cx, -sx, o, sx, cx], -1).reshape(8, 4, 3, 3)
        ty = np.stack([cy, o, sy, o, l, o, -sy, o, cy], -1).reshape(8, 4, 3, 3)
        whole = ty @ tx @ rest
        place = np.zeros((8, 4, 3))
        up_t, up_p = np.broadcast_to(hips_turn, (8, 3, 3)), np.broadcast_to(hips_at, (8, 3))
        for k in range(4):
            place[:, k] = up_p + np.einsum("cij,cj->ci", up_t, steps[:, k])
            up_t, up_p = whole[:, k], place[:, k]
        return still + np.einsum("pb,bij,pbj->pi", share, whole.reshape(32, 3, 3), inner, optimize=True) + share @ place.reshape(32, 3)

    def cost(angles, tell=False):
        q = cloth_now(angles)
        on = (q[:, 1] < 5) & (q[:, 1] > -148) & (q[:, 2] > -110)
        a, b = cell(q[on])
        into = np.clip(skin_at[a, b] + MARGIN - far(q[on]), 0, 40) * (skin_at[a, b] > 5)
        above = np.clip(far(q[on]) - skin_at[a, b] - 7, 0, 60) * (skin_at[a, b] > 5)
        if tell:
            return (into > MARGIN).mean(), into.max() - MARGIN
        bend = np.abs(np.diff(angles[..., 0], axis=1)).mean() * .006 + (np.diff(angles, axis=0) ** 2).mean() * .0030 + (np.diff(angles[..., 1], axis=1) ** 2).mean() * .0006
        return (into ** 2).mean() + .05 * (above ** 1.6).mean() + bend
    angles = ride.start_angles()
    print("before: %.0f%% of the cloth inside the unicorn, at most %.0f cm deep" % (cost(angles, True)[0] * 100, cost(angles, True)[1]))
    best, step = cost(angles), 16.0
    while step > 2:
        better = False
        for c in range(8):
            for k in range(4):
                for d in (0, 1):
                    for s in (step, -step):
                        trial = angles.copy()
                        trial[c, k, d] += s
                        if abs(trial[c, k, 1]) > 45 or not -5 < trial[c, k, 0] < 112:
                            continue
                        now = cost(trial)
                        if now < best - 1e-4:
                            best, angles, better = now, trial, True
                            break
        if not better:
            step /= 2
        print(f"  step {step:.0f}: {best:.2f}", flush=True)
    print("after: %.0f%% of the cloth inside, at most %.0f cm deep" % (cost(angles, True)[0] * 100, cost(angles, True)[1]))
    if "picture" in sys.argv:                                              # from the side, from behind and from above: grey the unicorn, white the cloth
        from PIL import Image
        q, sheet = cloth_now(angles), np.full((420, 1260, 3), 25, "u1")
        for n, (x, y, order) in enumerate(((lambda p: p[:, 1], lambda p: p[:, 2], lambda p: p[:, 0]), (lambda p: -p[:, 0], lambda p: p[:, 2], lambda p: -p[:, 1]), (lambda p: p[:, 1], lambda p: -p[:, 0], lambda p: p[:, 2]))):
            both, colour = np.r_[body, q], np.r_[np.full(len(body), 90), np.full(len(q), 245)]
            k = np.argsort(order(both))
            u = np.clip((x(both)[k] + (150 if n != 1 else 80)) * 2.4 + 420 * n, 420 * n, 420 * n + 417).astype(int)
            v = np.clip(210 - (y(both)[k] + (40 if n < 2 else 0)) * 2.4, 0, 417).astype(int)
            for i in (0, 1, 2):
                for j_ in (0, 1, 2):
                    sheet[v + i, u + j_] = colour[k][:, None]
        Image.fromarray(sheet).save(HERE / "Saved/unicorn/fit.png")
    (HERE / "figure/ride_train.json").write_text(json.dumps(np.round(angles, 1).tolist()))


if __name__ == "__main__":
    main()
