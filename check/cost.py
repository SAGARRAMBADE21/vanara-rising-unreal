"""Where the time of a picture goes in the running game: python check/cost.py [seconds] -> a table; the level that is open is played.

Uses Unreal's own recorder (CSV profiler): the work of the processor (game, draw) and of the graphics chip, part by part, in
milliseconds, as the middle of some hundred pictures. 16.7 ms are 60 pictures a second. Nobody may play meanwhile."""
import csv
import glob
import sys
import time

import numpy as np

sys.path.insert(0, "check")
from game import do, start


def record(seconds=5):
    """Columns of the recording: name -> middle value in ms."""
    old = set(glob.glob("Saved/Profiling/CSV/*.csv"))
    for command in ("r.GPUCsvStatsEnabled 1", "csvprofile start"):
        do(f'unreal.SystemLibrary.execute_console_command(w, "{command}")')
    time.sleep(seconds)
    do('unreal.SystemLibrary.execute_console_command(w, "csvprofile stop")')
    for _ in range(40):
        time.sleep(.5)
        new = set(glob.glob("Saved/Profiling/CSV/*.csv")) - old
        if new:
            break
    else:
        raise SystemExit("no recording came")
    time.sleep(1)
    rows = list(csv.reader(open(new.pop(), encoding="utf8", errors="replace")))
    head = rows[0]
    data = [r for r in rows[1:] if len(r) >= len(head) - 2 and r[0][:1].lstrip("-").isdigit() or (r and r[0] == "")]
    out = {}
    for i, n in enumerate(head):
        v = []
        for r in data[3:]:
            try:
                v.append(float(r[i]))
            except (ValueError, IndexError):
                pass
        if v:
            out[n] = float(np.median(v))
            out[n + " worst"] = float(np.percentile(v, 99))
    return out


def table(c, least=.25):
    main = {k: round(c[k], 1) for k in ("FrameTime", "GameThreadTime", "RenderThreadTime", "RHIThreadTime", "GPUTime", "FrameTime worst") if k in c}
    print("a picture takes:", main, "ms")
    parts = sorted(((v, k) for k, v in c.items() if k.startswith("GPU/") and not k.endswith(" worst") and v >= least), reverse=True)
    print("graphics chip:", ", ".join(f"{k[4:]} {v:.1f}" for v, k in parts[:26]))
    parts = sorted(((v, k) for k, v in c.items() if k.startswith(("Exclusive/GameThread", "Exclusive/RenderThread")) and not k.endswith(" worst") and v >= least and "Wait" not in k), reverse=True)
    print("processor:", ", ".join(f"{k.split('/', 1)[1]} {v:.1f}" for v, k in parts[:16]))


if __name__ == "__main__":
    start(7)
    table(record(float(sys.argv[1]) if len(sys.argv) > 1 else 5))
