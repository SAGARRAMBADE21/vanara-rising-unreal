# Vanara Rising, in Unreal Engine 5.9

An exploration game in the land of the Kishkindha Kand, the story of the rise of the Vanara army. You walk and swim in third person. It takes nothing from the earlier Godot version, which has its own repo: [vanara-rising](https://github.com/SAGARRAMBADE21/vanara-rising).

The world is a forest valley with a river, a lake and a waterfall (level `Valley`). Follow the river downstream to the east, and you come out between giant boulders: the valley mouth. That land was first built alone, as the test spot `Corner`, which still exists as a level of its own.

![Where the valley opens to the boulder land](review/mouth.jpg)

![The forest floor of the valley, two places](review/floor.jpg)

![The menu with the five skies](review/menu.jpg)

- [review/plan.md](review/plan.md): what is built, in which order, and what is done
- `land/`: the scripts that turn measured heights into the land
- `plants/`: the scripts that decide where every tree, reed, stone and trunk lies, and prepare the scanned models
- `physics/`: where the loose stones, branches and floating logs lie. `figure/`: the swimming strokes, computed from the figure's bones
- `ground/`: the scripts that fetch the scanned surfaces and work out where each one lies

- `corner/`: the boulder spot, from its land to the plants that bend away from the figure. `mouth/`: joins it to the valley
- `sky/`: Day, Sunrise, Sunset, Night and Northern Lights. Chosen in the menu before the start and in the pause (key P)
- `check/`: tests in the running game
- `figure/hanuman/`, `figure/characters/`: trials for a figure of our own. **Stopped, the game does not use them**

Working on it, by hand or with an AI assistant: [AGENTS.md](AGENTS.md) (rules), [PROJECT_CONTEXT.md](PROJECT_CONTEXT.md) (how it works, what is saved where), [PROGRESS.md](PROGRESS.md) (where the work stands).

## Open it

1. Install Unreal Engine 5.9, and Python with `numpy`, `scipy` and `pillow`.
2. Run `python land/water.py`, then `python land/fall.py`. They cut the river and lake beds into the measured land and compute the waterfall. Then `python ground/fetch.py` (491 MB from Poly Haven, saved beside this folder in `sources/polyhaven`), `python ground/pack.py`, `python ground/cover.py` and `python plants/place.py`. `python land/far.py <yosemite_2m.npy>` builds the mountains around the valley; `land/measured.py` makes that file from the four measured maps.
3. Run `sh unreal/start.sh` (Git Bash). It opens the editor. The first time it says that the map is missing.
4. Run `python unreal/call.py` with each of these in turn: `unreal/shape.py` (land), `unreal/sky.py` (sun, air, clouds), `unreal/water.py` (river, lake, stream), `unreal/fall.py` (waterfall and rapids), `unreal/surfaces.py` (scans), `unreal/scans.py` (stones, dead wood and flowers from Poly Haven; run `python plants/fetch.py` and `python plants/cut.py` before it), `unreal/grass.py` (grass, flowers, twigs), `unreal/ground.py` (the land's material), `unreal/snow.py` (snowy versions of the plant and stone materials), `unreal/trees.py` (trees, bushes, reeds, stones, dead wood), `unreal/far.py` (the mountains around), `unreal/figure.py` (Unreal's own figure as a stand-in) and `unreal/walk.py` (solid trunks, edges, starting point; `plants/trunks.json` holds the measured stems of every tree model, made by `unreal/trunks.py`, once for each of the six kinds, and `plants/trunks.py`). `unreal/slim.py` makes the oversized pictures of the bought plants smaller, so that everything fits into 8 GB of graphics memory. After that the Play button works.
   Loose things: `python physics/place.py`, then `unreal/physics.py` (weights, shapes and friction; logs float). `physics/rest.json` says where each one came to rest. To let them fall again, delete that file, run `unreal/physics.py`, twice `unreal/settle.py`, and `unreal/physics.py` once more.
   Swimming: `unreal/bones.py`, then `python figure/swim.py`, `unreal/swim_moves.py` (the two strokes), `unreal/ripple.py` (foam and rings on the water) and, without `call.py`, `python unreal/swim.py` (when the figure swims, how the river carries it, how it leaves the water). `python unreal/opening.py` keeps the picture black until the grass around the figure has grown.
   `unreal/walktest.py` lets the figure walk a route by itself and `unreal/walktest_read.py` reads how fast the pictures came.
5. `play.cmd` starts the game alone in full screen. Close the editor first: alone it runs faster and needs little more than half of the graphics memory.
6. `python unreal/photo.py pictures` takes the pictures from the fixed places. Run `unreal/calm.py` before and after it: it switches off, and on again, the slowdown of an editor window in the background.
7. If something was moved by a wrong click, `unreal/home.py` puts it back.

### The test spot

In this order: `python corner/land.py`, `corner/cover.py`; in the editor `corner/export.py`; with Blender `corner/fall.py` (the boulders fall into place); `python corner/check.py` (finds rocks in the air), `python corner/plants.py`; then in the editor, each with `python unreal/call.py`: `corner/level.py`, `solid.py`, `look.py`, `maps.py`, `grass.py`, `mix.py`, `rocks.py`, `trees.py`, `walk.py`, `bend.py`; at the end `python corner/bend_actor.py`. The first lines of each script say what it does.

### The valley mouth

After the test spot and the valley: `python mouth/land.py`, `mouth/far.py`, `mouth/cover.py`; with Blender `blender -b --python mouth/fall.py`; `python mouth/check.py` (takes out boulders that hang in the air), `python mouth/plants.py`, `python mouth/check.py` once more. Then with the valley open in the editor, each with `python unreal/call.py`: `mouth/level.py`, `mouth/river.py`, `mouth/backdrop.py`, `mouth/rocks.py`, `mouth/trees.py`, `unreal/bend.py`. `python mouth/photo.py pictures` takes pictures from fixed places.

### The skies

`python sky/pictures.py`, then `python unreal/call.py sky/dome.py`, then `python sky/actor.py`. They work in every level. The numbers are in `sky/modes.py`; after a change there only the last script is needed. Then the menu: `python sky/cards.py` takes the pictures for its cards in the running game, `python sky/menu.py` builds it.

The snow line is one rule in `unreal/snow.hlsl`, used by the land, the mountains around it, the trees and the stones.

The scripts reach the editor over `localhost:8000`, which other computers cannot open.

## What is not in this repo

The level files, because the scripts above build them. The figure and its controls: copy `Characters`, `Input` and `ThirdPerson/Blueprints` from the third-person template that comes with Unreal into `Content/`.

Epic's plants, rocks and materials may be used in the game but not handed on as files, so they are not on GitHub. `review/assets.md` lists each one with its page. Add them to the project with the Fab window in Unreal before running `unreal/grass.py`.
