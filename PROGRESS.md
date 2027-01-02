# Progress

Where the work stands. Update this file with every significant change, see [AGENTS.md](AGENTS.md). What the project is: [PROJECT_CONTEXT.md](PROJECT_CONTEXT.md).
Last update: 31 December 2026.

## Five skies and a menu: done, waiting for the owner's look

The owner asked on 31 December for Day, Sunrise, Sunset, Night and Northern Lights, with a menu. The full wish:

- Day keeps its look. Changes between skies take 3 to 5 seconds, without a restart.
- The player chooses the sky before the game starts and in the pause menu, on cards with a preview picture.
- Optional: the day goes round by itself, or a random sky at each start. The last choice is saved and comes back.
- Only the look changes: controls, camera, movement and land stay as they are. It must run steadily.

| Part | State |
| --- | --- |
| Shader for stars, moon, Milky Way, shooting stars, northern lights | works; a shooting star was seen in a picture on 31 December |
| Sky actor, table of the five skies, changes | works; Day to Northern Lights was clean in the valley, over 4 seconds and also at once |
| Speed | measured from the new start with `check/speed.py`, freshly started editor, 78 to 84 °C: Day 36, Northern Lights 31 pictures a second. After an hour of tests in the same editor it fell to 18 to 23, whichever sky was on: the memory was full, see Known problems |
| Sunrise and Sunset | sun moved to the open ends of the valley, looked at from the start and at the river: right. Also looked at in the valley mouth |
| Night, Northern Lights | seen at the lake, in the forest and in the valley mouth. The eyes now adapt further, so that the ground can be seen under the trees |
| Saving the choice | tested: comes back after the end of the game, after Start again and in the other level |
| Day going round, random sky | tested: one whole round in the right order (with faster time); three starts gave three different skies |
| Menu before the start and in the pause, preview cards | tested in the editor with real clicks and the key P (`check/menu.py`). Not tested: Quit, Esc and the menu in the game alone (`play.cmd`), gamepad |

## Also in work: the elf and her unicorn

The owner chose one elf (green dress, long train), a face from a bust of their own, and on 31 December asked for her in the game instead of the plain figure. She must otherwise look as in the model; the chest is 3 cm fuller, as the owner wished.

| Part | State |
| --- | --- |
| Skeleton, face, neck (`figure/elf_bones.py`) | works: 119 bones, 3,017,484 triangles. The face hangs on the head and cannot blink or talk. How it was made: `../sources/elf/girl` (not in git) |
| In Unreal (`figure/elf.py`), with skin materials | works; pictures of eight movements on the level `/Game/Tripo/Stage` with `figure/elf_look.py` |
| In the game (`figure/elf_play.py`, `unreal/figure.py`) | she stands, walks, runs and swims (`python check/elf.py`). Jumping, a bank, bending plants and the pause with P not tested with her |
| Camera | the mouse goes around her (she used to turn with it); motion blur 0.08 instead of 0.5, because she melted into the forest when the view turned |
| Speed with her and the unicorn | fresh editor, chip at 86 °C and slowed by the heat: Day 28, Northern Lights 34 pictures a second; the elf alone had 42 and 47 on a cooler chip. In one running game: 27 to 30 with both, 32 without the unicorn, 35 without both, so the unicorn costs about 4 and the elf about 2. Its shadow costs nothing that can be measured. Graphics memory 7.0 of 8 GB. With a full main memory it falls to 13 to 15 |
| Train (the long skirt) | 1.39 million triangles, four times as many as in the model, as the owner wished. It gives way to her legs (`unreal/skirt.py`, run it again after `figure/elf.py`): seen on the stage while walking, running, jumping (`Saved/elf/skirt.jpg`); in the game the numbers are right, no clear picture yet. From below, its two layers flicker at the hem |
| Spikes | 306 points hung on the wrong bone (`calm` in `figure/elf_bones.py`); fixed, one thin spike at the left elbow is left |
| Unicorn (`figure/unicorn_shape.py`, `unicorn_bones.py`, `unicorn_moves.py`, `unicorn.py`) | in the game: the owner's file with all 2,566,144 triangles, 33 bones; stands, walks, trots and gallops by its speed |
| Riding (`unreal/ride.py`, `figure/ride.py`, `figure/ride_fit.py`) | works, tested with `python check/ride.py`: it appears near her at the start and walks up to her; E mounts, E dismounts, from more than 4.8 m away E calls it; up to 11 m/s. Her skirt is fitted to its back. Not tested: riding through deep water, jumping, slopes, the pause |

## Also in work: the battle (beta)

Asked for on 2 January: war-mode princess against the undead as boss and several ghouls, on a small separate piece of land, with effects for the weapons. The valley is not touched.

| Part | State |
| --- | --- |
| War-mode princess (`figure/war_bones.py`) | the owner's "elven warrior" with the princess's face, painted in the princess's colours; 682,890 triangles, 99 bones. Walks, runs, jumps with Unreal's movements |
| Her fighting movements (`figure/war_moves.py`) | stance, three strokes, bow, throw, dash, hurt: seen outside Unreal; in the game so far the stance and the strokes |
| Sword | cut out of the owner's "forest warrior princess"; the part of the handle inside her fist is new. The blue sword was dropped at the owner's wish. The thrown blade still comes from that file |
| Arena (`battle/arena.py`) | works |
| Ghouls | wake each other, strike, step back and circle her; "She fell" and the bars work (`check/battle.py look`) |
| Sword | all three strokes land, 16, 16 and 30 life each (`check/battle.py sword`) |
| Bow, thrown blade, dash, the boss's own strokes, victory, the key R, `battle.cmd` | written and compiled, **not tested in the game yet** |
| Effects (`battle/effects.py`) | all nine are built. **At the moment all figures glow white in Unreal:** the node that ties light to the exposure had no input. Corrected in `battle/bring.py`, which must run once more; the result was not seen yet |
| Speed | in the editor, on battery (graphics chip at 547 MHz): 15 pictures a second, 17 without monsters, so the figures cost little. Not measured on mains |

## Also in work: two monsters

The owner's files `ghoul monster` and `undead monster`, asked for on 2 January. They stand on the stage `/Game/Tripo/Stage` and fight in the battle, not in the game.

| Part | State |
| --- | --- |
| Ghoul | 220,000 of 998,424 triangles (at most 0.8 mm off), 34 bones; stands, creeps (1.25 m/s), runs (5.2 m/s), claws, screams. No stretched skin in seven poses (`check/monster.py`) |
| Undead | 420,000 of 2,260,171 triangles (at most 1.8 mm off), 34 bones; stands, trudges (1.15 m/s), charges (3.9 m/s), smashes with both fists, roars. Its colours are painted by us (`../sources/monsters/paint`, not in git). 155 triangles at the armpits stretch when both fists are up |
| Not done | eyes and single fingers have no bones |

## Next steps

00. The battle: `sh unreal/start.sh /Game/Battle/Arena`, `python unreal/call.py battle/bring.py`, `python battle/foes.py`, `python battle/princess.py`, look at `python check/battle.py sword`; then test bow, thrown blade, dash, boss, victory and restart in the running game; measure the speed on mains power.

0. Ride through water and over slopes, jump with the unicorn, pause while riding, measure the speed with it. No order at Tripo Studio without a yes that names the price.

1. Try the menu in the game alone with `play.cmd`: Esc, Quit, full screen.
2. See whether the game alone keeps its speed over an hour of play.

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
- A turquoise strip lies along the shore of the valley's lake, and the mist on the lake is thin. That is part of the valley, so only change it when the owner asks.
- The valley's river bed is shallow in its last 2 metres, so the river crosses a ford where the valley mouth begins. Digging there would change the valley's land.
- Bracken ferns, bulrushes, bananas and snowy plants do not bend.
- Unreal 5.9 crashed once when the picture `/Game/Sky/noise` was opened by two quick double-clicks while the game ran (assertion in the texture editor).
- Memory is short: with the editor open about 1 GB is free. The editor needs 15 GB (memory and page file together) and grew to 23 GB after an hour and a half of imports; then the game ran at 2 pictures a second until the editor was restarted. On 31 December a start failed because the memory ran out; the second try worked. Restart the editor after about an hour of tests or imports, and never measure speed while another program calculates.
- Never tested: other computers, mobile, a packaged game.

## Waiting for the owner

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
| 31 Dec 2026 | The elf has a skeleton and moves in Unreal, on a stage of her own; nothing of the game changed | `de64348` |
| 31 Dec 2026 | The menu: five cards with pictures from the game, two switches, before the start and in the pause (P). The start moved 9 m to the open shore; sun and moon stand where the mountains leave room; no stars after sunrise; leaves no longer glow at night; the forest at night is easier to see | this commit |
| 31 Dec 2026 | The elf has a face and is the player now; the mouse goes around her; less motion blur. While her stage was opened, Unreal closed once because Windows cut off the graphics chip ("device removed"); cause unknown | this commit |
| 31 Dec 2026 | The elf travels on her unicorn. When the owner says that something "gets blend", it means that one thing goes into another | `25da60d` |
| 2 Jan 2027 | Two monsters from the owner's files, a ghoul and an undead, have skeletons and five movements each, on the stage only. The owner disliked the first scream of the ghoul: the jaw pulled its nose down and the arms were stretched out; jaw and pose are new. Unreal drops colours of points under Nanite, so they travel in the picture places | this commit |
