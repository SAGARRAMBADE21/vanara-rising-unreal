"""Fetches the free Megascans rocks of the test spot through the running editor's Fab tools.
python unreal/fab.py            lists the files Fab offers for each
python unreal/fab.py <word>     fetches, for each rock, the file whose name contains the word
python unreal/fab.py <word> 9fe77d07 ...   only these"""
import json, sys, time
from call import use

ROCKS = {
    "9fe77d07-75a8-43eb-afed-058b157fdcf9": "Mossy Forest Boulder A",
    "8cf6b5fa-fc74-4e00-aa37-8cb239bf9782": "Mossy Forest Boulder B",
    "f371c789-1e31-4e91-af35-1fdb8b2ae746": "Nordic Beach Boulder",
    "5990e60d-c3b8-4bf3-9d60-013ffa87db32": "Tundra Lichened Boulder",
    "58697649-903a-484b-b6a7-90ea78b0c131": "Nordic Forest Rock Large",
    "08fc1d81-3d5b-463c-9110-bb95dfa6c53f": "Massive Nordic Coastal Cliff",
}
T = "FabToolset.FabToolset/"
word, only = (sys.argv[1:2] or [""])[0], sys.argv[2:]
for i, name in ROCKS.items():
    if only and not i.startswith(tuple(only)):
        continue
    d = json.loads(json.loads(use(T + "GetFabListingDetails", listingId=i)[0])["returnValue"])
    if not d["free"] or d["aiGenerated"]:
        print(name, "is not free any more or made with AI: left out"); continue
    try:
        r = json.loads(json.loads(use(T + "InstallFabListing", listingId=i, title=name, assetFormat="gltf")[0])["returnValue"])
    except SystemExit as e:
        print(name, str(e)[:400]); continue
    files = r.get("files") or []
    print(name, "|", r.get("status"), "|", [f["fileName"] for f in files], flush=True)
    if word and files:
        f = next((f for f in files if word in f["fileName"].lower()), None)
        if f:
            print("   ", use(T + "InstallFabListing", listingId=i, title=name, assetFormat="gltf", fileId=f["fileId"])[0][:300], flush=True)
