"""Fewer triangles for a figure, without losing what can be seen (used by figure/monster_bones.py and figure/war_bones.py, not run by itself).

The points that stay keep their own place, direction, colour and bones; where the surface is even, points go first. Done with
meshoptimizer.dll from Blender's folder. Why: with all triangles the battle asked for 18 GB of memory, and this computer has 16."""
import ctypes

import numpy as np

from elf_bones import UNPACKER


def lighter(points, normals, look, faces, want):
    """look: colours or picture places. Returns the triangles that stay, as numbers of the old points."""
    if len(faces) <= want:
        return faces
    dll = ctypes.CDLL(str(UNPACKER))
    simplify = dll.meshopt_simplifyWithAttributes
    simplify.restype = ctypes.c_size_t
    p = np.ascontiguousarray(points, "f4")
    a = np.ascontiguousarray(np.c_[normals, look], "f4")
    weight = np.array([.6] * 3 + [.9] * look.shape[1], "f4")
    f = np.ascontiguousarray(faces, "u4").ravel()
    out, error = np.zeros(len(f), "u4"), ctypes.c_float()
    at = lambda v: v.ctypes.data_as(ctypes.c_void_p)
    size = ctypes.c_size_t
    n = simplify(at(out), at(f), size(len(f)), at(p), size(len(p)), size(12), at(a), size(a.shape[1] * 4), at(weight), size(a.shape[1]), None, size(int(want) * 3), ctypes.c_float(1.0), ctypes.c_uint(0), ctypes.byref(error))
    print(f"   {len(faces)} triangles become {n // 3}, at most {error.value * np.ptp(p, axis=0).max() * 10:.2f} mm away from before")
    return out[:n].reshape(-1, 3)
