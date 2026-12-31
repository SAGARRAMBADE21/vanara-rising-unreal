"""Gives the owner's unicorn a skeleton (runs from outside, about a minute).

    python figure/unicorn_bones.py       -> ../sources/unicorn/unicorn_bones.glb, then figure/unicorn.py brings it into Unreal

Reads ../sources/unicorn/unicorn.glb (not in git): the owner's sculpture, one piece, no skeleton. Its surface and its
pictures stay as they are, only nothing on it is smoother than MATTE. The skeleton is in figure/unicorn_shape.py, the
movements are made by figure/unicorn_moves.py. The pose of the sculpture is the rest pose."""
import io
import json
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from elf_bones import place, write
from unicorn_shape import NAMES, PARENT, TALL, from_file, joints, parts, weights

SOURCE = Path(__file__).resolve().parents[2] / "sources/unicorn"
MATTE = .45
AT_ONCE = 200000


def read(file):
    """Points, directions, places on the picture, triangles and the three pictures."""
    data = memoryview(file.read_bytes())
    size = struct.unpack("<I", data[12:16])[0]
    g, blob = json.loads(bytes(data[20:20 + size])), data[28 + size:]

    def get(i, kind, n):
        a = g["accessors"][i]
        v = g["bufferViews"][a["bufferView"]]
        return np.frombuffer(blob, kind, a["count"] * (n if a["type"] != "SCALAR" else 1), v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, n)
    p, look = g["meshes"][0]["primitives"][0], g["materials"][0]
    has, short = p["attributes"], g["accessors"][p["indices"]]["componentType"] == 5123

    def picture(t):
        v = g["bufferViews"][g["images"][g["textures"][t["index"]]["source"]]["bufferView"]]
        return bytes(blob[v.get("byteOffset", 0):v.get("byteOffset", 0) + v["byteLength"]])
    body = look["pbrMetallicRoughness"]
    return (get(has["POSITION"], "<f4", 3), get(has["NORMAL"], "<f4", 3), get(has["TEXCOORD_0"], "<f4", 2), get(p["indices"], "<u2" if short else "<u4", 3),
            [picture(body["baseColorTexture"]), picture(body["metallicRoughnessTexture"]), picture(look["normalTexture"])])


def main():
    points, normals, uv, faces, pictures = read(SOURCE / "unicorn.glb")
    p = from_file(points / points[:, 1].max()).astype("f4")
    colour = np.asarray(Image.open(io.BytesIO(pictures[0])).convert("RGB").resize((2048, 2048))).astype("i2")
    c = colour[(uv[:, 1] % 1 * 2047).astype(int), (uv[:, 0] % 1 * 2047).astype(int)]
    green = c[:, 1] > c[:, 0] * 1.05
    part = parts(p, green)
    share = np.concatenate([weights(p[i:i + AT_ONCE], green[i:i + AT_ONCE], part[i:i + AT_ONCE]).astype("f4") for i in range(0, len(p), AT_ONCE)])
    red, rough, metal = Image.open(io.BytesIO(pictures[1])).convert("RGB").split()
    out = io.BytesIO()
    Image.merge("RGB", (red, rough.point([round(255 * MATTE + v * (1 - MATTE)) for v in range(256)]), metal)).save(out, "JPEG", quality=95)
    pictures[1] = out.getvalue()
    at, _ = joints()
    rest = np.array([place(np.eye(3), a * TALL) for a in at])
    n = from_file(normals, False)
    write(SOURCE / "unicorn_bones.glb", [("Unicorn", pictures, p * TALL, n, uv, faces, share)], rest, NAMES, PARENT)
    print(f"{len(NAMES)} bones, {len(faces)} triangles, points on each part:", {k or "trunk": int((part == k).sum()) for k in np.unique(part)})


if __name__ == "__main__":
    main()
