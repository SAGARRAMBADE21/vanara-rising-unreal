"""Which setting really saves time here: python check/tune.py [a|b|c|d] -> ms for a picture with each of them switched on alone.

Every setting is tried in the same running game for three seconds and then taken back. Groups, so that a run takes about a minute:
a = light and shadow, b = things in the land, c = picture and sky, d = cheaper clouds and grass. Nobody may play meanwhile. Uses check/cost.py."""
import sys
import time

sys.path.insert(0, "check")
from cost import record
from game import do, start

run = lambda text: do(f'unreal.SystemLibrary.execute_console_command(w, "{text}")')
FAR = "M = p.get_actor_location(); "
GROUPS = {
    "a": [("no reflections by Lumen", "r.Lumen.Reflections.Allow 0", "r.Lumen.Reflections.Allow 1"),
          ("no coarse shadow pages", "r.Shadow.Virtual.MarkCoarsePagesDirectional 0", "r.Shadow.Virtual.MarkCoarsePagesDirectional 1"),
          ("trees stand still when small", "r.Skinning.DefaultAnimationMinScreenSize 0.3", "r.Skinning.DefaultAnimationMinScreenSize 0.1"),
          ("light: quality medium", "sg.GlobalIlluminationQuality 1", "sg.GlobalIlluminationQuality 2"),
          ("shadows: quality medium", "sg.ShadowQuality 1", "sg.ShadowQuality 2")],
    "b": [("no river", FAR + "[a.set_actor_hidden_in_game(True) for a in G.get_all_actors_of_class(w, unreal.WaterBody) + G.get_all_actors_of_class(w, unreal.WaterZone)]", "[a.set_actor_hidden_in_game(False) for a in G.get_all_actors_of_class(w, unreal.WaterBody) + G.get_all_actors_of_class(w, unreal.WaterZone)]"),
          ("no stones beyond 90 m", FAR + "[a.set_actor_hidden_in_game(True) for a in G.get_all_actors_of_class(w, unreal.StaticMeshActor) if (a.get_actor_location() - M).length() > 9000]", "[a.set_actor_hidden_in_game(False) for a in G.get_all_actors_of_class(w, unreal.StaticMeshActor) if not a.get_actor_label().startswith('Battle')]"),
          ("no grass", "grass.Enable 0", "grass.Enable 1"),
          ("no plants at all", "[a.set_actor_hidden_in_game(True) for a in G.get_all_actors_of_class(w, unreal.Actor) if a.get_actor_label().startswith('Plants ')]", "[a.set_actor_hidden_in_game(False) for a in G.get_all_actors_of_class(w, unreal.Actor) if a.get_actor_label().startswith('Plants ')]")],
    "c": [("no clouds", "r.VolumetricCloud 0", "r.VolumetricCloud 1"), ("no volumetric fog", "r.VolumetricFog 0", "r.VolumetricFog 1"),
          ("picture at 67 percent", "r.ScreenPercentage 67", "r.ScreenPercentage 0"), ("effects: medium", "sg.PostProcessQuality 1", "sg.PostProcessQuality 3")],
    "d": [("clouds: half the samples", "r.VolumetricCloud.ViewRaySampleMaxCount 192 | r.VolumetricCloud.ReflectionRaySampleMaxCount 16", "r.VolumetricCloud.ViewRaySampleMaxCount 768 | r.VolumetricCloud.ReflectionRaySampleMaxCount 80"),
          ("clouds: no shadow on the land", "r.VolumetricCloud.ShadowMap 0", "r.VolumetricCloud.ShadowMap 1"),
          ("clouds: smaller picture", "r.VolumetricRenderTarget.Mode 3", "r.VolumetricRenderTarget.Mode 0"),
          ("grass: two thirds as far", "grass.CullDistanceScale 0.67", "grass.CullDistanceScale 1.0"),
          ("grass: two thirds as dense", "grass.densityScale 0.65 | grass.FlushCache", "grass.densityScale 1 | grass.FlushCache")]}


def act(text):
    do(text) if "(" in text else [run(part.strip()) for part in text.split("|")]



def line(name, c, base=None):
    diff = lambda k: "" if base is None else f" ({c[k] - base[k]:+.1f})"
    print(f"{name:34s} picture {c['FrameTime']:5.1f}{diff('FrameTime')}   chip {c['GPUTime']:5.1f}{diff('GPUTime')}   worst {c['FrameTime worst']:5.1f}", flush=True)


if __name__ == "__main__":
    start(6)
    do('p.set_editor_property("Safe", 600.0)')
    for group in sys.argv[1:] or ["a"]:
        record(1)
        base = record(3)
        line("as it is", base)
        for name, on, off in GROUPS[group]:
            act(on)
            time.sleep(1.2)
            line(name, record(2.5), base)
            act(off)
            time.sleep(.6)
        line("as it is, again", record(2.5), base)
    do("p.set_actor_location(G.get_actor_of_class(w, unreal.PlayerStart).get_actor_location(), False, True)")
