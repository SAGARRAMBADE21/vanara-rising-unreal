# Progress

Where the work stands. Update this file with every significant change, see [AGENTS.md](AGENTS.md). What the project is: [PROJECT_CONTEXT.md](PROJECT_CONTEXT.md).
Last update: 31 December 2026.

## Now in work: five skies and a menu

The owner asked on 31 December for Day, Sunrise, Sunset, Night and Northern Lights, with a menu. The full wish:

- Day keeps its look. Changes between skies take 3 to 5 seconds, without a restart.
- The player chooses the sky before the game starts and in the pause menu, on cards with a preview picture.
- Optional: the day goes round by itself, or a random sky at each start. The last choice is saved and comes back.
- Only the look changes: controls, camera, movement and land stay as they are. It must run steadily.

| Part | State |
| --- | --- |
| Shader for stars, moon, Milky Way, shooting stars, northern lights | works. Shooting stars were not seen in a picture yet |
| Sky actor, table of the five skies, changes | works; Day to Northern Lights was clean in the valley, over 4 seconds and also at once |
| Speed | measured in the valley with `check/speed.py`, laptop at 85 to 89 °C: Day 30, Northern Lights 40, Night 41, Sunrise 39, Sunset 36 pictures a second. The new skies cost no speed |
| Sunrise and Sunset | good in the test spot, not looked at in the valley |
| Night, Northern Lights | seen in both levels, still being tuned |
| Saving the choice | tested: the file is written and read back. Nothing in the game calls it yet |
| Day going round, random sky | written, not tested |
| Menu before the start and in the pause, preview cards | script `sky/menu.py` written, never run; the card pictures `sky/cards/0.jpg` to `4.jpg` are missing |

## Also in work: a figure, the elf

The owner chose one elf (green dress, long train) and wants her exactly as she looks, with a skeleton. A newer version was rejected. The plain figure stays in the game until the owner says yes to her.

| Part | State |
| --- | --- |
| Skeleton (`figure/elf_bones.py`) | works: 119 bones, 87 of them turned exactly like the plain figure's (compared in Unreal) |
| In Unreal (`figure/elf.py`), only on the level `/Game/Tripo/Stage` | works: all 1,694,060 triangles with Nanite; stands, walks and runs with the plain figure's movements (`Saved/elf/stage.jpg`) |
| Face | the model has none. Five proposals in `Saved/elf/five_faces.jpg` wait for the owner; the trial scripts are in `../sources/elf/faces` |
| Train | its 32 bones hang stiffly from the hips, and the back leg goes through it. Physics not begun |
| Speed in the game, swimming, jumping, turning | not tested |

## Next steps

0. Elf: put the chosen face on her (head bone, own material), then physics for the train on the stage. Ask before she goes into the game. No order at Tripo Studio without a yes that names the price.

1. Sky: place moon and low sun so that they can be seen from the valley's starting point, where trees and mountains hide them.
2. Look at Sunrise and Sunset in the valley and at Night and Northern Lights in the test spot once more; find a shooting star in a picture.
3. Menu: take the five card pictures (300 x 188) with `check/skies.py`, then run `python sky/menu.py`. It makes the widget `/Game/Sky/Menu` with five cards, switches for the round of the day and the random sky, and buttons to go on, start again and quit. In the editor Esc ends the game, so P opens the pause too.
4. Test: choice before the start, pause, restart, change of level, saved choice after a restart.

## Done

- Valley: land, water, waterfall, ten scanned surfaces, about 373,000 trees and large plants, mixed kinds of land, snow, light, mountains out to 10 km.
- Figure: walking, solid trunks, swimming with two strokes, climbing out at banks, rings and foam on the water.
- Physics: loose stones and branches, floating logs.
- Opening that waits for the grass. `play.cmd` for the game alone.
- **Valley mouth:** the boulder land of `Corner` joined to the valley at the river's exit in the east, with 309 more boulders on the way, about 129,000 plants, solid trunks, and a sun that climbs on the way there.
- Small plants and grass bend in the whole valley.
- Forest floor of the valley in mixed clumps of eight kinds; castor plants only here and there.
- Boulder spot `Corner`: 681 fallen boulders, 14 kinds of low plants in clumps, plants that bend, a rock tower, clear river water.
- Test helpers in `check/`.

## Known problems

- **Speed:** the goal of 60 pictures a second is not reached. Measured on the RTX 5050: about 45 in the valley with `play.cmd` in full screen; in the editor 47 in the level `Corner`, 38 when the laptop is hot (86 °C). With the valley mouth and the new clumps, in the editor and hot: 33 by Day, 36 at Night, 39 with Northern Lights at the valley's start, 34 to 40 in the valley mouth. Graphics memory 6.8 to 7.1 GB of 8.
- **Night is very dark** under the trees at the valley's start.
- A turquoise strip lies along the shore of the valley's lake, and the mist on the lake is thin. That is part of the valley, so only change it when the owner asks.
- The valley's river bed is shallow in its last 2 metres, so the river crosses a ford where the valley mouth begins. Digging there would change the valley's land.
- Bracken ferns, bulrushes, bananas and snowy plants do not bend.
- Unreal 5.9 crashed once when the picture `/Game/Sky/noise` was opened by two quick double-clicks while the game ran (assertion in the texture editor).
- Memory is short: with the editor open about 1 GB is free. The editor needs 15 GB (memory and page file together) and grew to 23 GB after an hour and a half of imports; then the game ran at 2 pictures a second until the editor was restarted. On 31 December a start failed because the memory ran out; the second try worked.
- Never tested: other computers, mobile, a packaged game.

## Waiting for the owner

- Which of the five faces should the elf get?
- The owner said on 31 December that the valley has "so much stuff". Should it have fewer plants?
- Temple kit for about 7,485 rupees, or free scans? See `review/blueprint.md`.

## Later

- More boulder land beyond the valley mouth, then an underworld with caves and temples: `review/blueprint.md`.
- 60 pictures a second.
- Breaking stones, diving, sounds, saving the player's place: not planned in detail.

## Log

Newest last. Every line is a finished step; the hash is its commit.

| Date | What | Commit |
| --- | --- | --- |
| 30 Dec 2026 | New start in Unreal: plan, measured shape of the valley, first level | `00464fc` to `4536024` |
| 30 Dec 2026 | River, lake, stream, waterfall | `436382d`, `72a1df2` |
| 30 Dec 2026 | Scanned ground and rock | `94f785e` |
| 30 Dec 2026 | Trees, grass, denser forest | `2c81e39` to `646fc72` |
| 30 Dec 2026 | Low sun, colour grading, mountains around; clearer light without yellow haze | `14cde0e`, `2dbba0f` |
| 30 Dec 2026 | Mixed kinds of land; snow. Animals were tried and taken out again | `b983b77`, `5e8100c` |
| 30 Dec 2026 | Fits into 8 GB of graphics memory, `play.cmd` | `c0b4f62` |
| 30 Dec 2026 | Swimming, physics, solid trees, fade-in | `7b98dd9` |
| 31 Dec 2026 | No jumping in deep water, climbing at banks | `e349a5f` |
| 31 Dec 2026 | Own repo for the Unreal version | `7a28e83` |
| 31 Dec 2026 | Computed rock pillars for new land: rejected by the owner and removed. Blueprint with scanned rocks instead | in `304024d` |
| 31 Dec 2026 | The game becomes an exploration game; work on characters stopped | in `5c7eec0` |
| 31 Dec 2026 | Test spot `Corner`; then bending plants, faster grass, rock tower | `304024d`, `567a157` |
| 31 Dec 2026 | Sky: shader, table, actor | `6800157` |
| 31 Dec 2026 | Northern Lights without a moon, calmer stars and colours, soft change tested; checks moved into `check/`; these three documents | `4c9cc2c` |
| 31 Dec 2026 | The owner saw a bright forest under a night sky, which cannot exist. Unreal kept the old daylight for up to 25 seconds; now all bounced light is renewed with every change of the sky (`Fresh` in `sky/actor.py`). The northern lights light the ground more weakly and with less colour | `fc299b2` |
| 31 Dec 2026 | `fc299b2` also contained `figure/queen`, unfinished work of another assistant, by mistake. Taken out of the repo again; the owner then deleted the folder | `0a546ea` |
| 31 Dec 2026 | Plants bend in the valley too. The owner likes `Corner` and wants it in the valley: it is now the valley mouth, east of the river's exit. The owner found the forest floor unreal, full of the same plant: the even carpets became mixed clumps | `fd75431` |
| 31 Dec 2026 | The figure walked the whole way from the lake to the valley mouth by itself (2.7 km, about 9 minutes): every point reached, no fall. It stops at some trunks and has to go round | `067ca2b` |
| 31 Dec 2026 | The elf has a skeleton and moves in Unreal, on a stage of her own; nothing of the game changed | this commit |
