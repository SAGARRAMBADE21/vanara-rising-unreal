# Project context

What this project is and how it works. The rules for working on it are in [AGENTS.md](AGENTS.md), the state of the work is in [PROGRESS.md](PROGRESS.md).
Last checked against the code and the running game on 31 December 2026.

## Overview

**Vanara Rising** is an exploration game in Unreal Engine 5.9 for Windows, set in the land of the Kishkindha Kand, the part of the Ramayana about the monkey people (Vanara). The player walks and swims through nature in third person. There are no quests, points or sounds so far. Enemies exist only in the battle test, a level of its own.

| Level | What it is | State |
| --- | --- | --- |
| `/Game/Maps/Valley` | forest valley, 4 x 4 km, with a river, a lake, a waterfall of 415 m and snowy peaks. Since 31 December the **valley mouth** joins it in the east: the boulder land of `Corner`, 0.9 x 1 km, walkable for 590 x 400 m. Opens at start | the valley's own land is finished and must not be changed |
| `/Game/Maps/Corner` | the same boulder spot alone, as it was first built and approved | kept as the source of the valley mouth; not part of the game's way |
| `/Game/Battle/Arena` | **the battle, a beta**: 43 m wide ring in a copy of `Corner` at (66, 146), planted like it, only nothing tall in the ring. Start it with `battle.cmd` or open the level and press Play | works, see `PROGRESS.md` |

An older version made with Godot lives in its own repo, `vanara-rising`. Nothing here uses it.

## Tech stack

- **Unreal Engine 5.9.0**, Blueprints only, no C++. DirectX 12, Shader Model 6, Lumen (light and reflections), Nanite with foliage, virtual shadow maps, TSR.
- **Unreal plugins** (`VanaraRising.uproject`): Python scripting, Editor Scripting Utilities, ModelContextProtocol and AllToolsets (the connection for assistants), Water, PCG, Procedural Vegetation Editor, Dynamic Wind.
- **Python 3.11** with `numpy`, `scipy` and `pillow`, outside the editor. **Blender 5.3.1** for the falling boulders.
- Target computer: laptop with an RTX 5050 (8 GB) and 16 GB of memory. Mobile and other systems were never tried.

## How it is built

Everything is made by scripts. Nobody edits by hand in Unreal.

```
measured heights, scans ──> Python scripts ──> small data files (JSON, PNG, in git)
                                                      │
                     unreal/call.py ──> Unreal editor ┘──> levels and assets in Content/ (not in git)
```

`unreal/call.py` talks to the open editor at `http://localhost:8000/mcp`. The editor's own server listens on this computer only; `Config/DefaultEditorPerProjectUserSettings.ini` starts it. Through it scripts run Python in the editor or use its tools, for example `BlueprintToolsets.BlueprintDslToolset/Write` for blueprint logic. `python unreal/call.py list_toolsets` lists them all.

### Folders

| Folder | Content |
| --- | --- |
| `unreal/` | scripts that build the valley, the figure and swimming; `call.py`, `start.sh`, `photo.py` |
| `land/`, `ground/`, `plants/`, `physics/` | the valley's data: heights and water, surfaces, places of plants, places of loose stones and logs |
| `corner/` | the boulder spot: land, fallen rocks, plants, bending |
| `mouth/` | joins the spot to the valley's east edge: the land between, more boulders and plants, river, backdrop with a hole |
| `sky/` | the five skies |
| `battle/` | the battle test, in this order: `trails.py` (outside), `bring.py` (inside), `effects.py names`, `stubs.py`, `foes.py`, `princess.py`, `rules.py` (outside), `arena.py` (inside), `effects.py` (outside, ten minutes). `make.py` holds helpers and the switch for the sounds of `sounds.py` |
| `check/` | tests in the running game |
| `figure/` | `swim.py` makes the swimming strokes. `elf_poses.py`, `elf_bones.py`, `elf.py`, `elf_look.py` (in this order) give the elf her skeleton, face and neck, bring her into Unreal and take pictures; `bridge.py` opens her stage; `elf_play.py` makes her the player, or the plain figure again. The unicorn: `unicorn_bones.py`, `unicorn_moves.py`, `ride_fit.py`, `ride.py`, then `unicorn.py` in Unreal, `unicorn_look.py` for pictures; `unicorn_shape.py` holds its bones. The monsters: `monster_bones.py`, `monster_moves.py`, then `monster.py` in Unreal and `monster_look.py` for pictures; `monster_shape.py` holds their joints and says which point hangs on which bone. The princess in war mode: `war_arms.py` (sword, bow, arrow, thrown blade), `war_bones.py`, `war_walks.py` (in Unreal, reads its walk and run), `war_moves.py`; `lighter.py` takes away triangles that nobody can see. `hanuman/` and `characters/` are stopped trials, not used |
| `review/` | plan, blueprint, list of asset sources, pictures |
| `Config/` | project settings: graphics memory limits, start level, default quality |
| `Content/` (not in git, 5.3 GB) | Unreal assets, see below |
| `Saved/` (not in git) | Unreal's logs, screenshots and saves, and the scripts' intermediate files |

In `Content/`, made by our scripts: `Maps`, `__ExternalActors__` (the actors of `Valley`), `Ground`, `Far`, `Water`, `Snow`, `Physics`, `Swim`, `Corner`, `Mouth`, `Sky`, `Elf`, `Unicorn`, `Monsters`, `Battle`. Bought or free packs: `Megaplant_Library`, `PN_*`, `Fab`, `Scans`. From Unreal's template: `Characters`, `Input`, `ThirdPerson`.

Outside this folder, beside it: `../sources` (scans and measured maps, 4.7 GB) and `../tools` (Blender). `ground/`, `plants/` and `corner/land.py` read from `../sources`.

### Coordinates

- Unreal: centimetres, x to the east, y to the south, z up.
- Valley data: metres on the height map, 0 to 4064. Unreal x = (map x − 2032) × 100, the same for y. The valley floor lies at height 0.
- Corner data: metres from the middle of the spot, called u and v. In the level `Corner`: Unreal = metres × 100.
- The same spot in the valley is turned half round: x = 2410 − u, y = 1660 − v, height = z − 4.3 (metres from the middle of the valley, `mouth/ground.json`). The valley ends at x = 2032. `mouth/places.json` uses the valley's map metres, `mouth/rocks.json` u and v.
- In Python `unreal.Rotator(roll, pitch, yaw)` takes roll first.

## What happens in the game

- **Start:** game mode `BP_ThirdPersonGameMode`, figure `BP_ThirdPersonCharacter`, controller `BP_ThirdPersonPlayerController`, all in `/Game/ThirdPerson/Blueprints`. The picture stays black for 4 seconds until the grass has grown, then fades in (`unreal/opening.py`).
- **Controls:** W A S D or arrow keys to move, mouse to look, space to jump. Gamepad: left stick, right stick, lower face button. P opens and closes the menu during the game; Esc too, but not in the editor, where it ends the game.
- **Walking:** 5.5 m/s, slower in water up to the chest (`unreal/figure.py`, `unreal/swim.py`). Trunks are solid: unseen cylinders placed along the measured stems. Unseen walls stand at the edges (`unreal/walk.py`).
- **Her skirt:** `/Game/Elf/ABP_Skirt` runs after every movement of hers (post process of her mesh) and lifts the eight strips behind her legs (`unreal/skirt.py`). On the unicorn it rests, there the seat holds the fitted cloth. In the editor it stands still, because Unreal runs it only in a game.
- **The battle** (`/Game/Battle`): `BP_Princess` is the player (left mouse: three sword strokes, right mouse: bow, Q: thrown blade, Shift: dash, R: again), `BP_Foe` holds the logic of all enemies, `BP_Ghoul` and `BP_Boss` are the same with other numbers, `BP_BattleMode` counts and calls, `BP_BattleHands` holds keys and bars (`Hud`). All waiting is counted in the tick. The light trail of a stroke is a surface computed from the real path of the blade. `BP_Warm` shows every effect once behind the black picture at the start, so that nothing has to be prepared in the fight. The sky is set to sunset only there; the saved choice stays.
- **Her arms in the battle:** a movement is a table of poses (`figure/war_moves.py`): where the fist is, where the blade points. The rest is searched for the whole movement at once: how the elbow stands and how the blade is rolled, so that the wrist never bends too far and nothing jumps.
- **The monsters** (`/Game/Monsters`, only in the battle): 34 bones each. The sculptures are one piece, so arms grown onto ribs or thighs, chains and cloth are cut apart and closed in `figure/monster_shape.py`. The undead came without colours; they were painted point by point and lie in its two sets of picture places (red, green; blue, roughness), because Unreal drops colours of points when a figure uses Nanite.
- **Riding:** E mounts and dismounts the unicorn or calls it (`unreal/ride.py`). The player stays the same blueprint: the unicorn is a second mesh in it, `Unicorn`, and the elf hangs on its bone `saddle`; the one that waits is the actor `/Game/Unicorn/BP_Unicorn`. `Fast`, `Push` and `Turn` hold speed, acceleration and turning. After `unreal/figure.py` or `unreal/swim.py` run `unreal/ride.py` and `unreal/opening.py` again.
- **Swimming:** begins where the water is about 1.5 m deep. Front crawl when moving, treading water when not, the river carries the figure along. Space does nothing in open water; at a bank the figure pulls itself out (`unreal/swim.py`).
- **Physics (valley):** 394 loose stones, blocks and branches with real weights, 12 floating logs (`unreal/physics.py`). Their resting places are in `physics/rest.json`.
- **Bending plants:** small plants and grass lean away from the figure in both levels; trees, bracken ferns, bulrushes and snowy plants do not. The actor `/Game/Corner/Bend/Wake` writes the figure's place into the parameter collection `/Game/Corner/Bend/Figure` every frame; copies of the plant materials read it (`corner/bend.py`, `corner/bend_actor.py`, `unreal/bend.py` for the valley). The game mode puts the actor into every level that has none.
- **Sky:** the game mode creates the actor `/Game/Sky/Sky` in every level, so no level file changes. It takes the lights of the level as Day and moves between five rows of numbers from `sky/modes.py`: 0 Day, 1 Sunrise, 2 Sunset, 3 Night, 4 Northern Lights. `sky/dome.hlsl` draws stars, Milky Way, moon, shooting stars and northern lights.
  - `Choose(Which, Seconds)` changes the sky softly. `Keep` saves the choice.
  - By Day the sun climbs from 18° at the lake to 27° at the valley mouth while the figure walks there (`CLIMB` in `sky/modes.py`). At 18° the mountains would keep the mouth in shade.
  - `Cycle` lets the day go round by itself: 40 s change, 100 s stay. `Surprise` picks a random sky at the start. Below about 38 pictures a second the northern lights are drawn in fewer steps.
  - Sun and moon stand where the real mountains leave room for them. The horizon round the lake is 13 to 40 degrees high; only the two ends of the valley are open. The sun rises over the river's exit in the east-southeast (8°) and sets at the other end in the west (10.5°); the moon hangs clear over the peaks (20.5°). Where a mountain stands before the sun, the ground lies in shade.
  - Light follows nature as far as the game allows: every light has a source that can be seen in the sky, the northern lights shine only weakly on the ground, and there is no moon beside them.
  - **Menu** `/Game/Sky/Menu` (`sky/menu.py`): five cards with pictures from the game, two switches (the day passes by itself, a different sky at every start), Play or Continue, Start again, Quit. The controller `BP_ThirdPersonPlayerController` opens it at every start of a level and with the key. The game is not frozen behind it, so that the new sky can be seen coming; only the figure stands still (its `CustomTimeDilation` is 0 in the pause).

## State and saved data

There is no database, no online account, no cloud save, and nothing is written to the registry by this project. All paths are relative to the project folder.

| Data | Where | Format | Written | Read |
| --- | --- | --- | --- | --- |
| Chosen sky | `Saved/SaveGames/sky.sav`, slot name `sky`, user index `0` | Unreal's binary SaveGame, class `/Game/Sky/Kept` | event `Keep` of `/Game/Sky/Sky`. called by every press on a card or switch of the menu | at the start of every level, by the same actor |
| Graphics and window settings | `Saved/Config/WindowsEditor/GameUserSettings.ini` | text (INI) | Unreal itself | Unreal itself |
| Default quality for a new computer | `Config/DefaultGameUserSettings.ini` (in git) | text (INI) | by hand | when the file above is missing |
| Player progress | **not saved** | | | every start begins at the level's start point; loose stones and logs lie as at first |

Fields of `Kept`: `Mode` (integer, 0 to 4 as above), `Cycle` (yes/no), `Surprise` (yes/no), `Used` (yes/no, has no use so far).

While the game runs, state lives only in variables: `Swimming`, `WaterLevel`, `RippleWait`, `ClimbLeft`, `WaterFlow` in the figure; `Mode`, `Now`, `From`, `Goal`, `Part`, `Span` and others in the sky actor; the figure's place in the collection `Figure`. It is gone when the level ends.

- **Back up** the player's data: copy `Saved/SaveGames/` and `GameUserSettings.ini` while the game is closed. The game makes no backups.
- **Restore:** put them back while the game is closed.
- **Reset:** delete `Saved/SaveGames/sky.sav` (the sky is Day again) or `GameUserSettings.ini` (Unreal writes a new one).
- A packaged game was never built. Unreal then normally uses `%LOCALAPPDATA%\VanaraRising\Saved\SaveGames\`; not checked for this project.

**The world itself** is saved in `Content/`, which exists only on the owner's computer and has no backup on GitHub. The scripts can build it again, but only with the packs from Fab and the files in `../sources`. To back it up, close the editor and copy `Content/`. `Saved/before_east/`, `Saved/before_bend/` and `Saved/before_mouth/` hold copies of `Maps` and `__ExternalActors__` from 31 December 2026: before the test spot, before the valley's plants could bend, and before the valley mouth. `python unreal/call.py unreal/home.py` undoes accidental moves of plants and mountains in the valley, and saves the level.

## Setup

[README.md](README.md) has all steps in order. In short, on a computer where `Content/` already exists:

1. `sh unreal/start.sh` in Git Bash opens the editor and loads the valley. Unreal must be in `C:\Program Files\Epic Games\UE_5.9`.
2. Play in the editor, or close it and start `play.cmd`: the game alone, in full screen, with more speed.

On a new computer, `Content/` must be built with the scripts, after the owner has added the packs from Fab. The measured map for `corner/land.py` (US Geological Survey, Joshua Tree, 1 m) has no download script; the file names are at the top of that script.

## Dependencies and licences

[review/assets.md](review/assets.md) and [review/blueprint.md](review/blueprint.md) list every source. Fab and Megascans packs and Unreal's template may be used in the game but not handed on as files. Poly Haven is CC0. The heights are public domain. The elf was made with Tripo Studio in the owner's account; `Plugins/Tripo3DUEBridge` is Tripo's own plugin 1.1.0 (not in git, not needed to build anything; it puts a received model into whichever level is open). The pictures of the sky are computed by `sky/pictures.py`.

## Technical decisions

| Decision | Reason |
| --- | --- |
| Unreal instead of Godot | the owner was not satisfied with the look in Godot |
| Real measured heights | invented terrain looked wrong; both landscapes are real granite land |
| Boulders fall in a physics simulation | rocks set by hand hung in the air |
| `Content/` stays out of git | licences, and its size |
| The larger low plants of the valley stand in clumps: places 6.4 m apart, eight kinds, about a fifth of the places empty, one kind leading and a second in between (`CLUMPS` in `unreal/ground.py`, the models in `unreal/grass.py`) | spread evenly, one kind covered the whole forest floor and looked sown |
| Low plants of the test spot stand in mixed clumps, grass lists are short | Unreal makes one patch of grass per frame, and long lists left the ground bare for 12 seconds |
| The elf has a skeleton of her own that may use the plain figure's movements (`compatible_skeletons`), and stands in that figure's rest pose | the plain figure's movements play on her without copies (standing, walking and running seen), and `SK_Mannequin` stays as it is |
| Materials are copied before they are changed for `Corner` | the valley must stay as it is |
| The boulder land joins the valley at the river's exit, turned half round | the real valley floor goes on there, the river flows on in the right direction, and the light falls as in `Corner`. The valley's own land was not touched: only two backdrop pieces, the unseen wall in the east and the list of the level changed |
| The game starts on the open lake shore, 9 m in front of the first starting point | trees hid the sky there, and with it the moon, the low sun and the northern lights |
| The large leaves of the tropical plants let less light through than in the bought pack (`SOFT` in `corner/bend.py`) | they glowed under the night sky |
| The sky actor is created at the start of the game | works in every level without changing one |
| Night is only about 40 times darker than day; the exposure does the rest | Unreal remembers bounced light for a while; with a real night the old daylight glowed for minutes |
| During a change of the sky and 2.5 seconds after it, Lumen works out all bounced light in every frame (event `Fresh`) | bit by bit, as Unreal does it normally, a forest glowed in daylight under the night sky for 25 seconds |
| Limits for graphics memory in `Config/DefaultEngine.ini` | the game must fit into 8 GB; above that it falls to about 10 pictures a second |
