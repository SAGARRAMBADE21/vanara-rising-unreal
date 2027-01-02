"""The sounds of the battle, computed from nothing: no recordings, no licences (runs from outside, about half a minute).

    python battle/sounds.py            -> Saved/battle/sounds/*.wav and Saved/battle/sounds.png (what they look like: time and pitch)
    python battle/sounds.py bring      the same, and then into Unreal: /Game/Battle/Sounds, with two distances (Near, Far)

Swishes, blows and steps are filtered noise and ringing metal; the bow is a plucked string; the monsters are a throat (rough pulses
through moving resonances). Names with a number at the end are variants of one sound; the logic picks one by chance."""
import json
import sys
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.io import wavfile

HERE = Path(__file__).resolve().parents[1]
OUT, RATE = HERE / "Saved/battle/sounds", 48000
rng = np.random.default_rng(11)
n_ = lambda s: int(s * RATE)
time_ = lambda s: np.arange(n_(s)) / RATE
noise = lambda s: rng.standard_normal(n_(s))
curve = lambda s, *points: np.interp(np.linspace(0, 1, n_(s)), *np.array(points).T)
bell = lambda t, at, rise, fall: np.exp(-np.where(t < at, ((t - at) / rise) ** 2, (t - at) / fall))


def band(x, low, high, order=2):
    return signal.sosfilt(signal.butter(order, [low, min(high, RATE * .48)], "band", fs=RATE, output="sos"), x)


def shaped(x, shape):
    """Filters a sound with a shape that moves: shape(time, frequency) -> loudness."""
    f, t, z = signal.stft(x, RATE, nperseg=1024, noverlap=896)
    return signal.istft(z * shape(t[None, :], np.maximum(f, 20)[:, None]), RATE, nperseg=1024, noverlap=896)[1][:len(x)]


def add(*parts):
    """Lays sounds over each other: (sound, start, loudness)."""
    out = np.zeros(max(n_(at) + len(x) for x, at, _ in parts))
    for x, at, loud in parts:
        x = x.copy()
        k = min(480, len(x) // 4)
        x[-k:] *= np.linspace(1, 0, k)                                                # no click where a part ends
        out[n_(at):n_(at) + len(x)] += x / (np.abs(x).max() + 1e-9) * loud
    return out


def air(x, long=.35, much=.18, dark=3500):
    """A little open air around it: a few early echoes from the rocks and a short tail."""
    t = time_(long * 3)
    tail = signal.sosfilt(signal.butter(1, dark, fs=RATE, output="sos"), rng.standard_normal(len(t))) * np.exp(-t / long * 2.2) * (t > .012)
    for at, loud in ((.031, 9), (.057, 7), (.083, 5), (.129, 4)):
        tail[n_(at)] += loud
    wet = signal.fftconvolve(x, tail)
    dry = np.r_[x, np.zeros(len(wet) - len(x))]
    return dry + wet / (np.abs(wet).max() + 1e-9) * np.abs(x).max() * much


def metal(s, base, partials=9, decay=.25, seed=0):
    r = np.random.default_rng(seed)
    t = time_(s)
    return sum(np.sin(2 * np.pi * base * (k ** 1.37) * r.uniform(.97, 1.03) * t + r.uniform(0, 6)) * np.exp(-t / (decay / k ** .55)) / k ** .6 for k in range(1, partials + 1))


def thump(s, high, low, decay):
    t = time_(s)
    f = low + (high - low) * np.exp(-t * 32)
    return np.sin(2 * np.pi * np.cumsum(f) / RATE) * np.exp(-t / decay)


def swish(s, peak, low, high, wide=.55, ring=0.0, seed=0):
    """Air cut by a blade: the pitch climbs to the moment of the blow and falls after it."""
    t = time_(s)
    go = bell(t, peak, peak * .42, s * .13)
    centre = lambda tt: low * (high / low) ** np.clip(np.where(tt < peak, np.exp(-((tt - peak) / (peak * .5)) ** 2), np.exp(-(tt - peak) / (s * .16))), 0, 1)
    x = shaped(noise(s), lambda tt, f: np.exp(-(np.log2(f / centre(tt)) / wide) ** 2) + .25 * np.exp(-(np.log2(f / (centre(tt) * 2.6)) / .4) ** 2)) * go
    return add((x, 0, 1.0), (metal(s, 2100, 6, .3, seed) * bell(t, peak, .05, .16), 0, ring)) if ring else x


def throat(s, pitch, formants, rough=.35, breath=.5, flutter=(28, .5), drive=3.0, voices=1, seed=0):
    """pitch: points (part of the time, Hz); formants: a list of (points, width, loudness)."""
    r = np.random.default_rng(seed)
    t, n = time_(s), n_(s)
    slow = lambda f: np.interp(t, np.arange(0, s + 1 / f, 1 / f), r.standard_normal(len(np.arange(0, s + 1 / f, 1 / f))))
    x = np.zeros(n)
    for v in range(voices):
        f0 = curve(s, *pitch) * (1 + .03 * slow(9) + rough * .16 * slow(70)) * (1 + .035 * (v - (voices - 1) / 2))
        phase = np.cumsum(f0) / RATE + r.uniform()
        pulse = (1 - (phase % 1)) ** 3 - .25                                         # a hard pulse every time the throat closes
        half = .5 + .5 * np.cos(np.pi * np.floor(phase))                               # every second one weaker: that makes it growl
        x += pulse * (1 - rough * .75 * half)
    x = x / np.abs(x).max() + breath * .42 * r.standard_normal(n) * (.45 + .55 * np.clip(x, 0, 1))
    x *= 1 - flutter[1] * (.5 + .5 * np.sin(2 * np.pi * np.cumsum(flutter[0] * (1 + .25 * slow(5))) / RATE))
    at = np.linspace(0, 1, 200)
    lines = [(np.interp(at, *np.array(p).T), w, a) for p, w, a in formants]
    y = shaped(x, lambda tt, f: sum(a * np.exp(-(np.log2(f / np.interp(tt / s, at, p)) / w) ** 2) for p, w, a in lines) + .03)
    return np.tanh(y / (np.abs(y).max() + 1e-9) * drive)


def fade(x, start=.004, end=.05):
    x = x.copy()
    a, b = n_(start), min(n_(end), len(x) // 2)
    x[:a] *= np.linspace(0, 1, a)
    x[-b:] *= np.linspace(1, 0, b) ** 2
    return x


def crunch(s, low, high, grains, seed):
    """Grass, earth or bones: many tiny clicks."""
    r = np.random.default_rng(seed)
    x = np.zeros(n_(s))
    at = (r.beta(1.3, 3.2, grains) * (len(x) - 400)).astype(int)
    for a in at:
        k = r.integers(40, 380)
        x[a:a + k] += r.standard_normal(k) * np.exp(-np.arange(k) / (k * .25)) * r.uniform(.2, 1)
    return band(x, low, high)


def make():
    s = {}
    for i, (low, high) in enumerate(((300, 2300), (340, 2700), (280, 2000)), 1):
        s[f"swing{i}"] = air(swish(.55, .27, low, high, ring=.10, seed=i), .2, .08)
    s["swing_heavy"] = air(add((swish(.85, .42, 170, 1700, .7, .12, 5), 0, 1), (swish(.85, .44, 90, 520, .6), 0, .8)), .25, .10)
    for i in range(1, 4):                                                             # a blade goes into dry flesh and bone
        s[f"hit{i}"] = air(add((thump(.28, 190 + 20 * i, 58, .06), 0, .9), (band(noise(.14), 500, 3600) * np.exp(-time_(.14) / .022), 0, .75), (crunch(.22, 900, 6500, 46, i), .004, .55),
                               (metal(.5, 1750 + 210 * i, 8, .16, i), .002, .20)), .22, .14)
    s["hit_heavy"] = air(add((thump(.5, 170, 42, .13), 0, 1), (band(noise(.2), 300, 3000) * np.exp(-time_(.2) / .035), 0, .8), (crunch(.35, 600, 6000, 90, 9), .004, .7), (metal(.8, 1380, 10, .3, 7), .002, .26)), .35, .2)
    t = time_(.72)
    creak = np.zeros_like(t)
    at = np.cumsum(rng.uniform(.006, .030, 60) * np.linspace(1.5, .6, 60))
    for a in at[at < .62]:
        k = n_(a)
        q = np.exp(-np.arange(900) / 130.) * np.sin(2 * np.pi * rng.uniform(520, 980) * np.arange(900) / RATE)
        creak[k:k + 900] += q[:len(creak) - k] * rng.uniform(.3, 1)
    s["bow_draw"] = fade(add((creak * curve(.72, (0, .3), (.8, 1), (1, .2)), 0, .8), (band(noise(.72), 900, 4200) * curve(.72, (0, 0), (.3, .5), (.85, 1), (1, 0)), 0, .16)))
    m, pluck = n_(1 / 118.), rng.standard_normal(n_(1 / 118.))                            # the string, as a plucked one
    line = np.zeros(n_(.5))
    line[:m] = pluck
    for k in range(m + 1, len(line)):
        line[k] += .4965 * (line[k - m] + line[k - m - 1])
    s["bow_release"] = air(add((band(line, 90, 2600), 0, .75), (band(noise(.06), 700, 6000) * np.exp(-time_(.06) / .010), 0, .9), (swish(.5, .07, 700, 3600, .5), .01, .7)), .2, .10)
    s["arrow_hit"] = air(add((thump(.25, 260, 85, .05), 0, .9), (band(noise(.08), 800, 5000) * np.exp(-time_(.08) / .013), 0, .9), (metal(.9, 3100, 7, .5, 3) * curve(.9, (0, 1), (1, 0)), .01, .22), (metal(.9, 4650, 5, .6, 4), .03, .12)), .3, .2)
    s["blade_throw"] = air(add((swish(.7, .30, 240, 2600, .6), 0, 1), (metal(.9, 1900, 9, .5, 8), .26, .32)), .3, .14)
    t = time_(2.6)
    turns = (.5 + .5 * np.sin(2 * np.pi * 4.2 * t - 1.5)) ** 2
    spin = shaped(noise(2.6), lambda tt, f: np.exp(-(np.log2(f / (700 * 2 ** (1.3 * (.5 + .5 * np.sin(2 * np.pi * 4.2 * tt - 1.5))))) / .5) ** 2)) * (.15 + turns)
    s["blade_spin"] = fade(add((spin, 0, .9), (metal(2.6, 1240, 5, 3.0, 6) * (.3 + .7 * turns), 0, .20)), .05, .3)
    s["blade_catch"] = air(add((metal(.7, 2350, 9, .32, 9), 0, .8), (band(noise(.03), 1500, 7000) * np.exp(-time_(.03) / .006), 0, .6)), .2, .1)
    s["dash"] = air(add((swish(.5, .12, 180, 1300, .8), 0, 1), (crunch(.3, 1200, 7000, 60, 21), .02, .35)), .2, .06)
    for i in range(1, 5):
        s[f"step{i}"] = fade(add((crunch(.19, 1100, 7500, 52 + 6 * i, 30 + i), 0, .8), (thump(.1, 150, 70, .022), 0, .5)))
    for i in range(1, 4):
        s[f"boss_step{i}"] = air(add((thump(.55, 96 + 7 * i, 33, .15), 0, 1), (crunch(.4, 250, 3800, 110, 40 + i), .01, .42), (band(metal(.5, 1500 + 120 * i, 6, .1, 50 + i), 900, 6000), .03, .09)), .3, .12)
    # the ghoul: thin, dry and high
    mouth = lambda a, b, c: [(a, .34, 1.0), (b, .24, .9), (c, .22, .7)]
    for i, top in enumerate((690, 820), 1):
        s[f"ghoul_scream{i}"] = air(throat(1.5, [(0, 240), (.16, top), (.62, top * .9), (1, 260)], mouth([(0, 600), (.2, 1150), (1, 700)], [(0, 1500), (.2, 2300), (1, 1700)], [(0, 3000), (1, 3300)]), .8, .9, (41, .55), 3.4, 2, 60 + i)
                                    * curve(1.5, (0, 0), (.05, .7), (.2, 1), (.7, .85), (1, 0)), .5, .3)
    for i, low in enumerate((150, 185, 128), 1):
        s[f"ghoul_growl{i}"] = air(throat(.62, [(0, low), (.35, low * 1.9), (1, low * .8)], mouth([(0, 520), (.4, 900), (1, 560)], [(0, 1300), (.4, 1900), (1, 1350)], [(0, 2900), (1, 2700)]), .9, .8, (33, .6), 3.0, 1, 70 + i)
                                   * curve(.62, (0, 0), (.15, 1), (.55, .8), (1, 0)), .3, .16)
    for i, high in enumerate((520, 610), 1):
        s[f"ghoul_hurt{i}"] = air(throat(.36, [(0, high), (.3, high * 1.25), (1, high * .5)], mouth([(0, 1000), (1, 700)], [(0, 2100), (1, 1500)], [(0, 3200), (1, 2900)]), .7, .7, (47, .4), 3.0, 1, 80 + i) * curve(.36, (0, 0), (.06, 1), (.5, .6), (1, 0)), .3, .16)
    s["ghoul_die"] = air(add((throat(1.35, [(0, 560), (.25, 430), (1, 90)], mouth([(0, 1050), (1, 480)], [(0, 2000), (1, 1150)], [(0, 3100), (1, 2500)]), .95, .9, (19, .75), 3.0, 1, 91) * curve(1.35, (0, 0), (.04, 1), (.5, .6), (1, 0)), 0, 1),
                             (thump(.4, 110, 48, .09), 1.05, .55), (crunch(.4, 400, 5000, 80, 92), 1.05, .4)), .4, .22)
    # the undead: wide, deep, three throats at once
    deep = lambda o: [([(0, 210), (.25, 210 + 210 * o), (1, 220)], .42, 1.0), ([(0, 560), (.25, 560 + 320 * o), (1, 560)], .30, .75), ([(0, 1250), (.3, 1250 + 500 * o), (1, 1200)], .28, .42), ([(0, 2500), (1, 2400)], .3, .18)]
    sub = lambda sec, hz: np.sin(2 * np.pi * np.cumsum(curve(sec, (0, hz), (.3, hz * 1.25), (1, hz * .8))) / RATE)
    s["boss_roar"] = air(add((throat(2.7, [(0, 52), (.18, 92), (.65, 84), (1, 46)], deep(1.0), .9, .85, (23, .5), 4.2, 3, 101) * curve(2.7, (0, 0), (.06, .6), (.2, 1), (.72, .9), (1, 0)), 0, 1), (sub(2.7, 40) * curve(2.7, (0, 0), (.2, 1), (.7, .8), (1, 0)), 0, .5),
                             (band(noise(2.7), 900, 5200) * curve(2.7, (0, 0), (.22, 1), (.7, .6), (1, 0)), 0, .14)), .9, .4, 2400)
    for i, hz in enumerate((58, 66), 1):
        s[f"boss_growl{i}"] = air(add((throat(.95, [(0, hz), (.4, hz * 1.5), (1, hz * .8)], deep(.6), .9, .7, (21, .55), 3.6, 2, 110 + i) * curve(.95, (0, 0), (.2, 1), (.6, .8), (1, 0)), 0, 1), (sub(.95, 38) * curve(.95, (0, 0), (.3, 1), (1, 0)), 0, .4)), .5, .22, 2400)
    s["boss_hurt"] = air(throat(.6, [(0, 84), (.25, 118), (1, 52)], deep(.9), .8, .7, (27, .4), 3.6, 2, 121) * curve(.6, (0, 0), (.08, 1), (.5, .7), (1, 0)), .4, .2, 2400)
    s["boss_die"] = air(add((throat(3.0, [(0, 104), (.2, 88), (.7, 46), (1, 26)], deep(.9), .95, .9, (13, .7), 4.0, 3, 131) * curve(3.0, (0, 0), (.04, 1), (.5, .75), (1, 0)), 0, 1), (thump(1.2, 78, 27, .4), 2.15, .9), (crunch(.9, 150, 3500, 260, 132), 2.15, .5)), .9, .35, 2400)
    s["boss_sweep"] = air(add((swish(1.0, .55, 90, 760, .8), 0, 1), (band(metal(1.0, 1100, 7, .2, 140) * bell(time_(1.0), .55, .12, .15), 700, 6000), 0, .16)), .3, .1)
    s["slam"] = air(add((thump(1.5, 120, 26, .36), 0, 1), (band(noise(.5), 60, 900) * np.exp(-time_(.5) / .11), 0, .9), (band(noise(.06), 800, 6000) * np.exp(-time_(.06) / .012), 0, .5), (crunch(1.4, 200, 5200, 420, 151), .03, .55)), .8, .35, 1800)
    s["her_hurt1"] = air(add((thump(.2, 150, 62, .05), 0, 1), (crunch(.16, 700, 5000, 34, 161), 0, .5), (metal(.35, 2600, 6, .08, 162), .01, .18)), .2, .1)
    s["her_hurt2"] = air(add((thump(.22, 130, 55, .055), 0, 1), (band(noise(.1), 400, 2600) * np.exp(-time_(.1) / .02), 0, .6), (metal(.35, 2250, 6, .08, 164), .012, .2)), .2, .1)
    s["rise"] = air(add((band(noise(1.5), 35, 260) * curve(1.5, (0, 0), (.35, 1), (1, 0)), 0, 1), (crunch(1.4, 200, 4200, 380, 171)[::-1], 0, .55)), .5, .2, 2000)
    s["ash"] = fade(add((crunch(2.0, 2200, 11000, 900, 181) * curve(2.0, (0, .3), (.3, 1), (1, 0)), 0, .6), (band(noise(2.0), 1500, 8000) * curve(2.0, (0, 0), (.3, 1), (1, 0)), 0, .25), (metal(2.0, 2900, 6, 1.4, 182) * curve(2.0, (0, 0), (.3, 1), (1, 0)), 0, .10)), .05, .6)
    horn = lambda hz, sec, k: sum(np.sin(2 * np.pi * hz * h * time_(sec) + .004 * np.sin(2 * np.pi * 5 * time_(sec)) * hz * h / 40) / h ** 1.5 for h in range(1, 9)) * curve(sec, (0, 0), (.08, 1), (.7, .8), (1, 0))
    s["victory"] = air(add(*[(horn(hz, 3.2 - at, 1), at, .5) for hz, at in ((146.8, 0), (220.0, .22), (293.7, .44), (370.0, .66), (440.0, .88))], (metal(3.0, 880, 6, 2.0, 191), .9, .16)), 1.4, .5, 3000)
    s["fell"] = air(add(*[(horn(hz, 3.0 - at, 1), at, .5) for hz, at in ((146.8, 0), (138.6, .5), (110.0, 1.0), (73.4, 1.0))], (thump(1.5, 80, 30, .5), 0, .7)), 1.4, .5, 1800)
    # forest air, 24 seconds that run round without a seam: wind, leaves, crickets, now and then a bird far away
    long, over = 24.0, 3.0
    full = long + over
    t = time_(full)
    gust = lambda seed, f: (lambda r: np.interp(t, np.arange(0, full + 1 / f, 1 / f), gaussian(r.random(len(np.arange(0, full + 1 / f, 1 / f))))))(np.random.default_rng(seed))
    gaussian = lambda v: np.convolve(np.pad(v, 2, "edge"), [.1, .2, .4, .2, .1], "valid")
    wind = band(noise(full), 90, 620) * (.35 + .9 * gust(1, .45)) + .5 * band(noise(full), 400, 1500) * (.1 + gust(2, .6) ** 2)
    leaves = band(noise(full), 2400, 8800) * (.06 + gust(2, .6) ** 2.2)
    cricket = np.sin(2 * np.pi * 4350 * t) * (np.sin(2 * np.pi * 31 * t) > .1) * (np.sin(2 * np.pi * 1.35 * t) > -.1) * (.4 + .6 * gust(5, .2))
    birds = np.zeros(len(t))
    r = np.random.default_rng(77)
    for at in (2.3, 2.8, 7.9, 12.4, 12.8, 13.3, 19.6, 22.9):
        q = time_(r.uniform(.10, .22))
        f = r.uniform(2300, 3900) * (1 + .22 * np.sin(2 * np.pi * r.uniform(5, 13) * q + r.uniform(0, 6)))
        birds[n_(at):n_(at) + len(q)] += np.sin(2 * np.pi * np.cumsum(f) / RATE) * np.hanning(len(q)) * r.uniform(.4, 1)
    birds = air(birds, 1.2, .8, 4200)[:len(t)]
    whole = add((wind, 0, .8), (leaves, 0, .40), (cricket, 0, .035), (birds, 0, .07))
    a, b = n_(long), n_(over)
    w = np.linspace(0, np.pi / 2, b)
    whole[:b] = whole[:b] * np.sin(w) + whole[a:a + b] * np.cos(w)
    s["forest"] = whole[:a]
    return s


BRING = '''
import os, unreal
store, tools, home = unreal.EditorAssetLibrary, unreal.AssetToolsHelpers.get_asset_tools(), "/Game/Battle/Sounds"
folder = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Saved/battle/sounds")
jobs = []
for f in sorted(os.listdir(folder)):
    j = unreal.AssetImportTask()
    j.filename, j.destination_path, j.destination_name = os.path.join(folder, f), home, f[:-4]
    j.automated = j.replace_existing = True
    jobs.append(j)
tools.import_asset_tasks(jobs)
store.load_asset(home + "/forest").set_editor_property("looping", True)
for name, inner, far in (("Near", 350.0, 3200.0), ("Far", 900.0, 7000.0)):
    path = f"{home}/{name}"
    a = store.load_asset(path) if store.does_asset_exist(path) else tools.create_asset(name, home, unreal.SoundAttenuation, unreal.SoundAttenuationFactory())
    s = a.get_editor_property("attenuation")
    s.set_editor_properties(dict(attenuation_shape_extents=unreal.Vector(inner, 0, 0), falloff_distance=far, distance_algorithm=unreal.AttenuationDistanceModel.NATURAL_SOUND))
    a.set_editor_property("attenuation", s)
store.save_directory(home, only_if_is_dirty=False, recursive=True)
str([len(jobs), [round(store.load_asset(f"{home}/{n}").get_editor_property("duration"), 2) for n in ("swing1", "boss_roar", "forest")]])
'''

if __name__ == "__main__":
    from PIL import Image
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("*.wav"):
        old.unlink()
    all_ = make()
    tiles = []
    for name, x in all_.items():
        x = fade(x, .002, .03) if name != "forest" else x
        x = signal.sosfilt(signal.butter(2, 24, "high", fs=RATE, output="sos"), x) if name != "forest" else x
        x = x / np.abs(x).max() * (.5 if name == "forest" else .92)
        wavfile.write(OUT / f"{name}.wav", RATE, (x * 32767).astype("<i2"))
        z = np.abs(signal.stft(x[:n_(3.2)], RATE, nperseg=1024)[2])
        rows = np.geomspace(2, 430, 110).astype(int)
        v = np.clip((20 * np.log10(z[rows][::-1] + 1e-6) + 90) / 62, 0, 1)
        im = Image.fromarray((v * 255).astype("u1")).resize((max(8, int(190 * min(len(x) / RATE, 3.2) / 3.2)), 110))
        page = Image.new("L", (200, 128), 0)
        page.paste(im, (0, 14))
        from PIL import ImageDraw
        ImageDraw.Draw(page).text((2, 1), f"{name} {len(x) / RATE:.2f} s", fill=255)
        tiles.append(page)
    sheet = Image.new("L", (200 * 9, 128 * -(-len(tiles) // 9)))
    for i, p in enumerate(tiles):
        sheet.paste(p, (200 * (i % 9), 128 * (i // 9)))
    sheet.save(HERE / "Saved/battle/sounds.png")
    (HERE / "battle/sounds.json").write_text(json.dumps(sorted(all_), indent=0))                         # the names, for the logic
    print(len(all_), "sounds,", round(sum(len(x) for x in all_.values()) / RATE), "seconds")
    if "bring" in sys.argv:
        from make import script
        print(script(BRING))
