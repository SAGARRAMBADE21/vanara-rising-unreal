"""How many pictures a second each sky allows: python check/speed.py [modes, e.g. 034]. The figure stands at the start and looks ahead.
Also says how hot the graphics chip is: above about 85 degrees it slows down and the numbers are worthless."""
import subprocess
import sys
import time

from game import do, start

count = lambda: [float(v) for v in do("r = (unreal.SystemLibrary.get_frame_count(), unreal.SystemLibrary.get_console_variable_int_value('r.LumenScene.Lighting.ForceLightingUpdate'))").replace("(", "").replace(")", "").strip("[]").split(",")[1:]]
start()
for m in sys.argv[1] if len(sys.argv) > 1 else "01234":
    do(f'sky.call_method("Choose", args=({m}, 1.0))')
    time.sleep(7)
    a, t = count(), time.time()
    time.sleep(3)
    b, u = count(), time.time()
    chip = subprocess.run("nvidia-smi --query-gpu=temperature.gpu,clocks.gr,memory.used --format=csv,noheader", capture_output=True, text=True, shell=True).stdout.strip()
    print(f"sky {m}: {(b[1] - a[1]) / (u - t):.0f} pictures a second", "(light still being renewed)" if b[2] else "", "| chip:", chip, flush=True)
