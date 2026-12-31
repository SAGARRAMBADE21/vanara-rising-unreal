"""The test spot: finds trees and bushes that stand in the water. python check/dry.py, after corner/plants.py. (corner/check.py finds rocks in the air.)"""
import json

import numpy as np

water, places, wrong = np.load("Saved/corner_zones.npz")["depth"], json.load(open("corner/places.json")), 0
for kind in ("alder", "oak", "bamboo", "banana", "pachira", "shrub", "bush", "stump"):
    at = np.array(places[kind])[:, :2]
    bad = water[np.rint(at[:, 1] + 504).astype(int), np.rint(at[:, 0] + 504).astype(int)] > -.12
    wrong += int(bad.sum())
    print(kind, len(at), "in the water:", int(bad.sum()), at[bad][:4].tolist())
raise SystemExit(wrong and f"{wrong} in the water")
