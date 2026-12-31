# Plan

Started on 30 December 2026. Rules: no slop assets, nothing from the trailer is copied, no download without the owner's OK, no keys or passwords in the repo.

## The valley

About 4 by 4 km, one height point per metre, from the measured heights of Yosemite Valley (US Geological Survey, public domain). The map is mirrored and reshaped, so it becomes our own place and not a copy of a park.

| Zone, from low to high | Ground | Plants |
| --- | --- | --- |
| River and lake shore | round river stones | reeds, low bushes, lotus in still water |
| Riverside forest | dark earth, roots, leaves | tall broad trees, ferns, vines |
| Meadow | grass, flowers | single large trees |
| Slope forest | needles, moss, fallen trunks | dense dark trees, ferns |
| Foot of the cliffs | boulders, gravel | bushes, small trees between the rocks |
| Cliffs | bare rock, wet streaks at the waterfalls | grass on ledges |
| Heights | rock and snow | none |

Light: low warm sun from the side, mist over the water.

![Step 1 inside Unreal: shape and daylight only. The squares are the placeholder ground](1_shape.jpg)

![Step 2: the waterfall seen across the lake, and from the foot of the cliffs](2_water.jpg)

![Step 3: ground and rock from photo scans. There are no plants yet](3_ground.jpg)

![Step 4, before the jungle was made denser: jungle at the river, the lake, castor plants below the cliffs, and the valley from above](4_plants.jpg)

![Step 5: denser jungle, low sun, colour grading and mountains behind](5_light.jpg)

Corrected on 30 December: towards the sun the picture was one yellow haze and too bright. Less haze, less brightness, darker water, and a dark helper line over the far shore is gone.

![Corrected light: lake towards the sun, lake shore, bamboo](5_light_fixed.jpg)

More variety on 30 December, as the owner asked: each kind of land now has its own plants, stones and wood.

![Lake shore, shallow water, flower clearing with bamboo, cherry grove](6_kinds_of_land.jpg)

| Kind of land | What grows and lies there |
| --- | --- |
| Shallow water | reeds, tall bulrushes in groups, water plants on the bed, mossy stones, sunken branches and trunks |
| Banks | narrow, uneven gravel with stones and twigs, low water trees, yellow-flowered bushes; grass and trees reach the water |
| Cherry groves near the water | cherry trees in blossom over pink periwinkles |
| Clearings | grass, periwinkles, bushes, single broad trees |
| Banana jungle, bamboo groves | as before, near the water |
| Deep forest | fallen trunks, stumps, upturned roots, bark, branches, nettles, ferns, calathea, leafy shrubs; castor and cassia in patches of their own |
| Foot of the cliffs | sandstone blocks in groups |
| Heights | dry grass, bushes, scattered boulders, slim trees |
| Above about 660 to 880 m | snow on the ground, on trees, bushes and stones; steep walls stay bare |

Snow on 30 December, as the owner asked: on the peaks, on the mountains around the valley and on the trees up there. The forest floor got five more scanned plants, among them ferns, calathea and leafy shrubs. Plants no longer stand in the streams: after a restart Unreal had read blurred maps while it spread them.

![Snowy peaks over the lake, snow on the trees at the rim, the snow line from the valley, the fuller forest floor](7_snow.jpg)

Swimming and physics on 30 December, as the owner asked, with Unreal's own physics. The figure wades slower the deeper it gets, swims a front crawl from 1.25 m depth on, treads water when the player lets go, is carried by the river at about 1 m a second, and can pull itself out over a steep bank. 394 loose stones, blocks and branches have real weights, from 1 to 628 kg, and give way when the figure walks into them. Twelve logs float half sunk on the lake, and a swimmer can push them. Not built yet: breaking stones, and diving.

Corrected on 31 December: the jump key made the figure leap out of open water. It now does nothing there. At a bank or a rock the figure measures the highest edge ahead and pulls itself up; tested with the real key in open water, at a floating log, at five banks and at the shallow shore. Pushing against a steep bank no longer lifts it out of the water, and it stands up as soon as its feet touch ground.

The same day the graphics memory ran over while playing inside the editor. Play in the editor holds most buffers twice. Fog, light and shadow buffers now have the size of Unreal's level "High": 6.75 GB at most instead of more than 7.4.

The owner saw the figure walk through trees. After a restart of the editor Unreal had moved the unseen solid trunks, and the walls at the edge of the valley, to the middle of the map. They are rebuilt so that they stay, and they now follow the measured stems of each tree model; some alders have three.

When the game started, the ground was bare for some seconds until Unreal had set the grass. The picture now stays black for four seconds and fades in when the ground is green.

![Front crawl with foam, a log pushed aside, the river below the lake, solid trees](8_swimming.jpg)

The river follows the bed that water has cut into the real land. Roads and ditches of the park are smoothed away.

The scripts in `unreal/` build the level inside the editor; nobody has to click anything. The numbers are in `land/valley.json`. The valley floor lies at height 0 and the highest rim at about 1,270 m.

## Order

| Step | What | Done when | State |
| --- | --- | --- | --- |
| 1 | Shape | the land stands in Unreal and its outline looks right from the valley floor and from above | done on 30 December: heights in Unreal agree with the measured data to 1 cm at 7 test points |
| 2 | Water | river, lake and one large waterfall | done on 30 December: river (6 km), lake (500 by 330 m), stream with rapids and a waterfall of about 415 m. The mist at its foot does not show yet; it comes with the light in step 5 |
| 3 | Ground | rock, earth and grass follow slope and height, with hard natural borders | done on 30 December: ten photo-scanned surfaces, rock projected from the side in three sizes so that no repeat shows, dark streaks where rain would run down the walls. No sand yet: the shores are river stones |
| 4 | Plants | the seven zones can be told apart, no bare places | done on 30 December, after the owner found the land empty: jungle is now the normal ground and clearings the exception, trees are larger and closer. 373,000 trees, bamboos, bananas and ferns. Ground on the valley floor with no tree within 15 m: 8 of 100 parts instead of 29; what is left is water, shore, rock and clearings. Grass is made earlier and faster, because it came late when the camera moved |
| 5 | Light | the owner likes the picture | standing since 30 December, to be judged by the owner: low sun from the side, colour grading, and real mountains out to 10 km where the world used to end. The square patch in the lake is gone. Open: the mist on the lake is thin, and the spray at the foot of the waterfall has not been seen in a picture yet |
| 6 | Walk | a figure walks through the valley at 60 frames a second on the RTX 5050 | in work. Unreal's own figure walks from the lake, trunks and stones are solid, the edges are closed. The holes in the land that the owner saw while playing came from land and water being loaded only near the camera; they are always loaded now. A route walked by itself for 83 seconds without getting stuck. With the new plants a picture takes about 15 to 16 thousandths of a second in the editor at two places; 60 pictures a second need 16.7. With snow and the fuller forest floor the graphics memory overflowed and the game fell to 11 pictures a second. Smaller plant pictures and memory limits ended that: about 40 a second inside the editor. The game alone in full screen, 1920 by 1080, holds 45 a second at the starting point, slowest 30, with 4.4 of 8 GB in use. Still to do: from 45 to 60. In deep water the figure now swims |
| 6b | Animals | none | deer, foxes, wolves and crows were tried on 30 December and taken out again, as the owner decided |
| 7 | Hanuman, then the story | dropped | the owner decided on 31 December: an exploration game in third person, no work on characters |

The owner sees a picture after every step, before the next one begins.

## Who does what

Claude Code, on the owner's computer. Codex waits until there is work that can be split.
