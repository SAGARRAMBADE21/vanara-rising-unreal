"""The battle without the editor, as battle.cmd starts it, with real keys and the real mouse: python check/battle_alone.py [screen percentage]

    -> pictures a second, long pictures, Saved/check/battle_alone.jpg. Takes a good minute; the editor must be closed (sh unreal/start.sh
       /Game/Battle/Arena opens it again). The owner's screen is taken meanwhile: say so before.
She walks to the ghouls, strikes, shoots, throws and dashes for half a minute. Keys are only sent while the game is the window in front."""
import csv
import ctypes
import glob
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageGrab

HERE = Path(__file__).resolve().parents[1]
csv.field_size_limit(10 ** 8)
user = ctypes.windll.user32
user.SetProcessDPIAware()
KEYS = dict(w=0x11, q=0x10, r=0x13, shift=0x2A, d=0x20, a=0x1E)                     # places on the keyboard
RECORDS = os.path.join(os.environ["LOCALAPPDATA"], "UnrealEngine", "5.9", "Saved", "Profiling", "CSV", "*.csv")          # the game alone writes there, not into the project
FRAMES = 1250                                                                       # pictures that are recorded: about half a minute


class Key(ctypes.Structure):
    _fields_ = [("vk", ctypes.c_ushort), ("scan", ctypes.c_ushort), ("flags", ctypes.c_ulong), ("time", ctypes.c_ulong), ("extra", ctypes.c_void_p)]


class Mouse(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long), ("data", ctypes.c_ulong), ("flags", ctypes.c_ulong), ("time", ctypes.c_ulong), ("extra", ctypes.c_void_p)]


class Either(ctypes.Union):
    _fields_ = [("key", Key), ("mouse", Mouse)]


class Input(ctypes.Structure):
    _fields_ = [("kind", ctypes.c_ulong), ("what", Either)]


def in_front():
    pid = ctypes.c_ulong()
    user.GetWindowThreadProcessId(user.GetForegroundWindow(), ctypes.byref(pid))
    return pid.value == game.pid


def send(**values):
    if in_front():
        one = Input(kind=1 if "scan" in values else 0)
        for name, value in values.items():
            setattr(one.what.key if "scan" in values else one.what.mouse, name, value)
        user.SendInput(1, ctypes.byref(one), ctypes.sizeof(Input))


def key(name, seconds=.1):
    send(scan=KEYS[name], flags=0x8)
    time.sleep(seconds)
    send(scan=KEYS[name], flags=0xA)


def click(right=False, seconds=.08):
    send(flags=0x8 if right else 0x2)
    time.sleep(seconds)
    send(flags=0x10 if right else 0x4)


def main():
    global game
    if "UnrealEditor.exe" in subprocess.run(["tasklist"], capture_output=True, text=True).stdout:
        raise SystemExit("close the editor first")
    line = next(l for l in (HERE / "battle.cmd").read_text().splitlines() if l.startswith("start"))
    words = [w.strip('"') for w in re.findall(r'-ExecCmds="[^"]*"|"[^"]*"|\S+', line.split(" ", 2)[2].replace("%~dp0", str(HERE) + "\\"))]
    words = [w.replace('-ExecCmds="', "-ExecCmds=") for w in words]
    if len(sys.argv) > 1:
        words = [re.sub(r"r\.ScreenPercentage \d+", "r.ScreenPercentage " + sys.argv[1], w) for w in words]
    print(" ".join(words[2:]))
    old, zero = set(glob.glob(RECORDS)), time.time()
    game = subprocess.Popen(words + [f"-csvCaptureFrames={FRAMES}", "-csvGpuStats"])
    pictures = []
    try:
        while not in_front():
            time.sleep(.5)
            if time.time() - zero > 60 or game.poll() is not None:
                raise SystemExit("the game did not come to the front")
        print(f"window after {time.time() - zero:.0f} s", flush=True)
        while np.asarray(ImageGrab.grab().resize((64, 36))).mean() < 25 or time.time() - zero < 12:              # black while it loads
            time.sleep(.5)
            if time.time() - zero > 90:
                raise SystemExit("the picture stays black")
        print(f"picture after {time.time() - zero:.0f} s", flush=True)
        time.sleep(1)
        look = lambda: pictures.append(ImageGrab.grab().convert("RGB").resize((960, 540), Image.LANCZOS))
        look()
        key("w", 2.2)
        end = time.time() + 30
        turn = 0
        while time.time() < end and in_front():
            for _ in range(3):
                click()
                time.sleep(.45)
            if turn in (1, 3, 5):
                look()
            (lambda: key("q"), lambda: click(True, 1.0), lambda: key("shift"))[turn % 3]()
            time.sleep(.9)
            turn += 1
        look()
        for _ in range(30):                                                          # the recording ends by itself after so many pictures
            new = set(glob.glob(RECORDS)) - old
            if new:
                break
            time.sleep(.5)
        time.sleep(1.5)
    finally:
        if game.poll() is None:
            game.terminate()
    page = Image.new("RGB", (1920, 540 * -(-len(pictures) // 2)))
    for i, p in enumerate(pictures):
        page.paste(p, (960 * (i % 2), 540 * (i // 2)))
    page.save(HERE / "Saved/check/battle_alone.jpg", quality=90)
    if not new:
        raise SystemExit("no recording came")
    numbers(new.pop())


def numbers(path):
    rows = list(csv.reader(open(path, encoding="utf8", errors="replace")))
    head = rows[0]
    col = lambda n: np.array([float(r[head.index(n)] or 0) for r in rows[1:-2] if len(r) > head.index(n)])
    frame, work, draw, chip = (col(n) for n in ("FrameTime", "GameThreadTime", "RenderThreadTime", "GPUTime"))
    at = np.cumsum(frame) / 1000
    fight = at > at[-1] - 27                                                              # without loading and the black picture
    f = frame[fight]
    print(f"{1000 / np.median(f):.0f} pictures a second in the fight (middle {np.median(f):.1f} ms: game {np.median(work[fight]):.1f}, draw {np.median(draw[fight]):.1f}, chip {np.median(chip[fight]):.1f}), one in a hundred longer than {np.percentile(f, 99):.0f} ms, {(f > 33).sum()} of {len(f)} longer than 33 ms, longest {f.max():.0f} ms")
    for i in np.where(fight & (frame > 33))[0][:20]:
        print(f"   {at[-1] - at[i]:5.1f} s before the end: {frame[i]:4.0f} ms  (game {work[i]:.0f}, draw {draw[i]:.0f}, chip {chip[i]:.0f})")


if __name__ == "__main__":
    main()
