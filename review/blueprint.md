# Blueprint for the new land and the underworld

Drawn on 31 December 2026, before anything was built. The owner said yes to the test spot (step 1) the same day; what was built is described below. The first try, rock pillars computed by a script, was rejected by the owner: they looked like cut-off blocks and did not belong to the valley.

![The boulder land](blueprint_1_land.jpg)

![The underworld](blueprint_2_underworld.jpg)

## What the research showed

- The real Kishkindha is Anegundi and Hampi in Karnataka: hills of giant granite boulders beside a river, with palms, bananas and stone temples. That is the look to aim for.
- Real land with this shape, measured to one metre and free for any use, is Joshua Tree in California (US Geological Survey). The first valley is granite too, so both fit together. Ten other places were compared, among them Alabama Hills, Zion, Chiricahua, Kauai, Maui and the karst towers of Puerto Rico.
- Photo-scanned rocks are better than computed ones. The whole Quixel Megascans library on Fab has been free again since November 2026.
- Granite caves have no stalactites. They are gaps under giant boulders and fallen roofs, with roots hanging in. No stalactite pack is needed.

## What it is built from

| For | Source | Price | State |
| --- | --- | --- | --- |
| Shape of the land | US Geological Survey, Joshua Tree, 1 m | free, public domain | downloaded, 16 MB |
| Cliffs, cave walls and cave roofs | Megascans: [Massive Nordic Coastal Cliff](https://www.fab.com/listings/08fc1d81-3d5b-463c-9110-bb95dfa6c53f) (15 x 21 x 15 m, stands in the test spot as the rock tower), [Huge Nordic Coastal Cliff](https://www.fab.com/listings/b8f36286-30a9-4ed9-a770-bf27023505c1), [Nordic Forest Cliff Large](https://www.fab.com/listings/3a67a52f-0d3c-4f84-aa60-67b771062e0a) | free | the first one downloaded |
| Boulders | Megascans: Mossy Forest Boulder A and B, Nordic Beach Boulder, Tundra Lichened Boulder, Nordic Forest Rock Large. The three pieces of the first list turned out to be only 1 to 3 m and flat; these are round like the granite of Hampi and sharp enough to be 4 to 9 m large | free | downloaded; the last one is not placed yet |
| Bamboo, bananas, ferns, trees, grass, reeds | already in the first valley | free | ready |
| Temple walls | Megascans: [Ancient Temple Wall](https://www.fab.com/listings/8eafe1dd-4631-4308-acfd-bfc69c56a498), [Ancient Temple Stone](https://www.fab.com/listings/677a5a0d-aac5-4104-a791-f1d16671715d); scans of real temples in Karnataka by Perspectiv: [Belur](https://sketchfab.com/3d-models/belur-pathaleshwaraswamy-temple-wall-aac698c1c989458eba21db12c190a58f), [Aralaguppe](https://sketchfab.com/3d-models/channakeshwara-temple-wall-3d-scan-874fda1f754248659c84605dccc66e79) | free; the Karnataka scans need a credit line (CC BY) | not downloaded yet |
| Whole temple kit, as another way | [Kadamba Style Indian Temple Megapack](https://www.fab.com/listings/ab6fad59-47b8-4b35-9442-124fc001d7cb): 130 pieces, style of Karnataka, not made with AI | about 7,485 rupees before tax | the owner decides |

Checked on their own pages as free: Massive Nordic Coastal Cliff, Mossy Boulder, Ancient Temple Wall. The other Megascans belong to the same library; their price is checked again before each download.

Left out: [South Indian Temple & Fort Ruins](https://www.fab.com/listings/61330bc0-48db-4d21-89df-9efb27943003), because its page says it was made with AI. The [Ancient Temple Ruins](https://www.fab.com/listings/460311fc-fd70-4660-ac6f-1d5aac245f5c) kit was free only until 13 January 2026.

Still open: a scanned banyan tree and a coconut palm. No free one has been found yet.

## The test spot

![The test spot in Unreal](corner.jpg)

A level of its own, `/Game/Maps/Corner`; nothing of the first valley was changed. Its scripts are in the folder `corner`.

- **Land:** the real gap between two boulder hills in Joshua Tree, 1 km wide, one height per metre, with a river cut into the dry stream bed.
- **Rocks:** 681 scanned rocks. None was set by hand: they fell on the land and rolled until they lay (rigid bodies in Blender). A check finds every rock that touches neither the land nor another rock; there is none.
- **Plants:** the kinds of the first valley. The low ones grow in clumps: one of 14 kinds leads, two others mix in, and the next clump is led by another kind. A check finds trees that stand in the water; there is none.
- **Water:** clear green river water instead of the valley's turquoise.
- **Light:** the sun stands where the whole spot is lit.
- **Played on the RTX 5050 laptop:** walking on both banks and swimming across work. About 39 pictures a second; about 22 when the laptop was hot and its graphics chip slowed itself down.
- **Grass:** complete 4 seconds after the start, as the picture fades in; before, it took 12. Unreal makes one patch of grass per frame, and this land now has its own short list of grass models.
- **Plants give way:** small plants, flowers and grass bend away from the figure and swing back behind it. Only this land's own copies of the materials do that; the first valley is unchanged.
- **The rock tower:** the big scanned cliff stands on the north bank, its foot in the ground, with 65 fallen rocks around it.

![Plants bend away from the figure](corner_bend.jpg)

![The rock tower across the river](corner_tower.jpg)

## Order

1. One corner of 60 x 60 m by the river, built only from scanned rocks and the existing plants: built, waiting for the owner's opinion. Nothing else is built before the owner likes it.
2. The boulder land around it, place by place.
3. The underworld as a level of its own.

A picture comes from Unreal after every step.
