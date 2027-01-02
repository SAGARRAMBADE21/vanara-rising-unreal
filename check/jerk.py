"""Does the fight jerk? python check/jerk.py -> every picture that took longer than 33 ms, and what happened just then.

Fights for a quarter of a minute at normal speed (sword, bow, thrown blade, dash, boss) while Unreal's recorder runs. Nobody may play."""
import csv
import glob
import sys
import time

import numpy as np

sys.path.insert(0, "check")
from battle import BIG, FOES, NEAR, back
from game import do, start

run = lambda text: do(f'unreal.SystemLibrary.execute_console_command(w, "{text}")')


def more(rows, head, i):
    """What took longer in this picture than three pictures before."""
    number = lambda r, k: float(r[k]) if k < len(r) and r[k] not in ("", None) and r[k].replace(".", "").replace("-", "").isdigit() else 0.0
    out = [(number(rows[1 + i], k) - number(rows[max(1, i - 2)], k), n.replace("Exclusive/", "")) for k, n in enumerate(head) if n.startswith(("GPU/", "Exclusive/GameThread", "Exclusive/RenderThread"))]
    return sorted([o for o in out if o[0] > 1.5], reverse=True)[:5]


def main():
    start(3.2)                                                                     # the picture has just come out of the black
    do('p.set_editor_property("Safe", 600.0)')
    old = set(glob.glob("Saved/Profiling/CSV/*.csv"))
    run("r.GPUCsvStatsEnabled 1")
    run("csvprofile start")
    zero, told = time.time(), []
    ready = 'p.set_editor_property("Busy", 0.0); '
    steps = [("first ghoul", NEAR % ("Ghoul", 400)), ("sword 1", NEAR % ("Ghoul", 150) + "; " + ready + 'p.set_editor_property("Combo", 0); p.call_method("Slash")'), ("sword 2", ready + 'p.set_editor_property("Combo", 1); p.call_method("Slash")'),
             ("sword 3", ready + 'p.set_editor_property("Combo", 2); p.call_method("Slash")'), ("blade", ready + 'p.call_method("Throw")'), ("dash", ready + 'p.call_method("Dash")'),
             ("bow", ready + 'p.call_method("Shoot")'), ("arrow", 'p.set_editor_property("Loose", True)'), ("ghoul dies", FOES + 'next(a for a in F if a.get_class().get_name() == "BP_Ghoul_C" and not a.get_editor_property("Dead")).call_method("Hurt", (200.0, p.get_actor_location(), 300.0))'),
             ("boss wakes", NEAR % ("Boss", 420)), ("boss smashes", BIG + 'b.set_editor_property("Busy", 0.0); b.call_method("Attack", (600.0,))'), ("boss at half", BIG + 'b.call_method("Hurt", (330.0, p.get_actor_location(), 100.0))'), ("boss dies", BIG + 'b.call_method("Hurt", (400.0, p.get_actor_location(), 100.0))')]
    for name, code in steps:
        told.append((time.time() - zero, name))
        do(code)
        time.sleep(1.5 if name in ("bow", "boss smashes", "boss at half") else .9)
    time.sleep(3.5)
    run("csvprofile stop")
    for _ in range(40):
        time.sleep(.5)
        new = set(glob.glob("Saved/Profiling/CSV/*.csv")) - old
        if new:
            break
    time.sleep(1)
    rows = list(csv.reader(open(new.pop(), encoding="utf8", errors="replace")))
    head = rows[0]
    col = lambda n: np.array([float(r[head.index(n)] or 0) for r in rows[1:-2] if len(r) > head.index(n)])
    frame, game, draw, chip = (col(n) for n in ("FrameTime", "GameThreadTime", "RenderThreadTime", "GPUTime"))
    at = np.cumsum(frame) / 1000
    long = np.where(frame > 33)[0]
    print(f"{len(frame)} pictures, middle {np.median(frame):.1f} ms, one in a hundred longer than {np.percentile(frame, 99):.0f} ms, longest {frame.max():.0f} ms, {len(long)} longer than 33 ms")
    for i in long:
        since = [(t, n) for t, n in told if t <= at[i] + .15][-1:] or [(0, "start")]
        what = [f"{at[i] - since[0][0]:.1f} s after {since[0][1]}" + (", memory tidied" if any("GC#" in r[0] for r in rows[max(1, i - 2):i + 3]) else "")]
        print(f"   after {at[i]:5.1f} s: {frame[i]:4.0f} ms  (game {game[i]:.0f}, draw {draw[i]:.0f}, chip {chip[i]:.0f})  {what[0]}: more than usual {', '.join(f'{n} +{v:.0f}' for v, n in more(rows, head, i))}")
    back()


if __name__ == "__main__":
    main()
