# Instructions for every AI assistant

These rules are for any coding assistant (Codex, Claude, Gemini, Cursor or another). They replace earlier chat history: what is not written here, in `PROJECT_CONTEXT.md` or in `PROGRESS.md`, you do not know.

## Before you start

1. Read this file, then [PROJECT_CONTEXT.md](PROJECT_CONTEXT.md) (what the project is and how it works), then [PROGRESS.md](PROGRESS.md) (where the last session stopped).
2. Run `git log --oneline -5` and `git status`. If they contradict `PROGRESS.md`, trust git and the code, and correct the document.
3. If the Unreal editor is open, run `python unreal/call.py check/state.py`. It says which level is open, whether the game is running and what is unsaved.
4. Continue with the first open item under "Next steps" in `PROGRESS.md`, unless the owner asks for something else.

## Before you stop

Update the documents in the same commit as the work, after every significant change:

- `PROGRESS.md`: always. Move finished items, write down new problems, add a line to the log (date, what, commit), rewrite "Next steps" so that a stranger can go on.
- `PROJECT_CONTEXT.md`: when the structure, a mechanic, a saved file, a dependency or a decision changes.
- `AGENTS.md`: when the owner gives a new lasting rule.

Write only what you checked in the code or in the running game, and say how you checked it. Write "not tested" where that is true. Keep the files short: replace old text instead of adding to it. Never put keys, tokens, passwords, e-mail addresses or the names of private folders into them, because this repo is public.

## The owner's rules

These are decisions. Do not change them without asking.

**Asking first**
- Ask before every download or installation. Name it, its source, its size and why it is needed, then wait for a yes. Everything else inside the project may be decided without asking.
- Never enter passwords, create accounts or accept licences. The owner does that.
- The owner does no manual work in Unreal. Scripts do everything.

**The game**
- It is an exploration game in third person. Never switch to first person.
- The player is the elf since 31 December (`figure/elf_play.py`; `plain` brings Unreal's plain figure back). Her hair, wreath and dress stay as they are. Do not build other characters unless asked. `figure/hanuman/` and `figure/characters/` are stopped trials.
- The mouse goes around her, so that she can be seen from the front; she turns to where she walks.
- No animals or other creatures unless asked. Asked for on 31 December: the unicorn from the owner's file, on which the elf travels. Asked for on 2 January: the two monsters from the owner's files, a ghoul and an undead; they fight in the battle test and nowhere else so far.
- The battle (asked for on 2 January) is a beta in a level of its own, `/Game/Battle/Arena`, a copy of a small piece of the boulder land: the princess in war mode against several ghouls and the undead as boss. It stays separate: nothing of it goes into the valley or into the player of the game without the owner's word. Its sounds are set aside (`SOUNDS` in `battle/make.py`).
- Never change the land of the valley (`Land` in the level `Valley`). New land joins it from outside, as the valley mouth does (`mouth/`), and new things get names, folders and copies of their own.
- Before building new land: research, a blueprint, scanned assets, then one small spot. Wait for the owner's yes before going on. `Corner` was such a spot; the owner liked it on 31 December and wanted it in the valley.
- Nothing is copied from the trailer that gave the idea: no footage, images or music.
- Light must be possible in nature. No northern lights together with the moon (a bright moon would wash them out), and no land in daylight under a night sky.

**The look**
- The aim is the look of big adventure games. No cheap or generated-looking assets, no rocks shaped by a script. Rocks and plants are photo scans.
- Not too bright, no yellow haze, no bare ground, many kinds mixed. Never sow one tall plant evenly over an area, not even thinly: the owner saw a forest floor full of castor plants and said it does not look real. Larger plants stand in clumps of different kinds.
- Nothing hangs in the air, no tree stands in the water, nobody walks through a trunk, small plants bend when the figure touches them, no jumping out of deep water.
- No helper lines or frames in the picture, in the editor view too.
- Show the owner a picture from the running game after every step.
- Speed is never bought with the look: no coarser picture, light, shadow, clouds, grass or trees (2 January). Only what nobody can see may be saved: work done behind the black picture, one thing after the other instead of all at once, things that are never seen.

**Writing to the owner:** short, simple English. Say plainly what does not work.

## Working with Unreal

- The editor must be open: `sh unreal/start.sh` (Git Bash). It starts or restarts it and loads the whole valley; `sh unreal/start.sh /Game/Battle/Arena` opens only the arena and needs less memory.
- Two kinds of scripts, the first lines of each say which one it is:
  - "run inside the Unreal editor": `python unreal/call.py <script.py>`
  - "runs from outside": `python <script.py>`; these write blueprints and call the editor themselves
- "Not run: the Unreal Editor is running a slow task" means wait and try again. Nothing was changed.
- **Check first whether the owner is playing** (`check/state.py`). Never change blueprints, pictures or levels while the game runs, and do not end a game that somebody else plays.
- Do not save a level that you only opened to look at. Do not save `Valley` at all, unless the owner asked for a change there.
- Before taking pictures or measuring speed, switch the background slowdown off with `python unreal/call.py unreal/calm.py`, or the game runs at 8 pictures a second. The script is a toggle; after every start of the editor the slowdown is on. Switch it on again at the end.
- This laptop has 16 GB of memory and 8 GB of graphics memory. Only one heavy program at a time: no Blender render beside the editor. Above about 85 °C the graphics chip slows down and speed measurements are worthless.

## Code style

- Python 3.11, plus HLSL for materials. There is no C++ compiler on this computer, so game logic is written as Blueprint text (the "DSL" of Unreal's Blueprint tool) inside Python scripts. Examples: `unreal/swim.py`, `corner/bend_actor.py`, `sky/actor.py`.
- Every script begins with a docstring: which step it is, how to run it, what it reads and writes.
- Scripts can run again and again and give the same result. They remove or reuse what they made before, by actor label or asset path.
- Short code, plain English names, comments only for the reason behind something. Numbers that shape the look stand together at the top or in a table (`sky/modes.py`).
- Places are metres in data files and centimetres in Unreal. See "Coordinates" in `PROJECT_CONTEXT.md`.
- Files made by a script go to `Saved/` (not in git), unless another script needs them and they are small.

## Checks before a commit

| Check | Command | Must be |
| --- | --- | --- |
| Rocks in the air | `python corner/check.py`; `python mouth/check.py` | none |
| Trees in the water (test spot) | `python check/dry.py` | 0 |
| The valley mouth | `python check/mouth.py way spot` | figure on the ground, look at `Saved/check/mouth.jpg` |
| Bending plants | `python check/bend.py` | right picture: plants lean away from the feet |
| What grows on the forest floor | `python check/plants.py 2972,2720,120 3048,2776,40` (points on the map, direction to look in) | several kinds in clumps, no kind everywhere, no bare ground |
| The battle | `python check/battle.py speed look` (the arena must be open) | monsters come, bars fall, no grey squares; look at `Saved/check/battle_look.jpg` |
| Her hands in the battle | `python check/arms.py`; `python check/battle.py hands walk fall` | no bone turns more than about 75 degrees from one picture to the next (the quick left arm in the dash is the most); the handle lies in the fist, no wrist looks broken: `Saved/check/battle_hands.jpg` |
| Jerks in the fight | `python check/jerk.py` | no picture longer than about 45 ms |
| The battle alone | close the editor, `python check/battle_alone.py` (real keys, takes the screen for a minute: say so before) | about 43 pictures a second in full screen, no long pictures |
| Skin of the monsters | `python check/monster.py Undead Smash:.42 Roar:.5`, the same with `Ghoul Claw:.3 Scream:.5` (movement and part of its time) | Ghoul 0; Undead Smash not above 155, the others below 10 stretched triangles |
| The skies | `python check/skies.py` | look at the pictures in `Saved/check/` |
| The menu | `python check/menu.py hand` (real clicks and the key P), then `pause`, `again`, `keep`, `round`, `chance`, `level` | the printed state follows each press; no other window of the editor lies over the game |
| A soft change between two skies | `python check/change.py 0 3` | no jump, no old light left |
| Speed of each sky | `python check/speed.py` | not slower than before, see `PROGRESS.md` |
| Walk with pictures and speed | `python check/walk.py 40 2760,2640 2745,2660` (seconds, then points on the map) | not stuck, nothing broken in the pictures |
| The way from the lake to the valley mouth | `python check/way.py 60 lake1/7` to `lake7/7` (parts of a minute; the whole way, 2.7 km: `520 lake`) | not stuck, no fall, look at `Saved/check/way_*.jpg` |
| No licensed files | `git ls-files Content` | empty |
| Nothing private | search the staged diff for tokens, passwords, e-mail addresses and user folders | nothing |

There are no unit tests. The check is the running game and a look at the pictures.

## Git

- Remote `unreal-repo`, branch `main`. The local branch is called `unreal`: `git push unreal-repo unreal:main`. The remote `origin` belongs to the old Godot version. Never push there from here.
- Commit and push after each finished piece of work. The message says in plain words what is different in the game.
- Several assistants may work in this folder at the same time. Add only the files you changed yourself, by name, never `git add -A`. Leave unknown files alone, and do not commit them for others. Only one assistant at a time uses the Unreal editor.
- This folder is a git worktree and shares its stash with other worktrees, so do not use `git stash`.
- `Content/` never goes to GitHub: its licences forbid handing the files on.
