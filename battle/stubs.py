"""The battle, step 3: all blueprints as empty shells with their variables and the heads of their events, because they call each other.
Runs from outside, after battle/bring.py: python battle/stubs.py heads (the first time; foes, princess and rules must
follow), python battle/stubs.py (later, adds only new variables)."""
import sys

from make import ANIM, HOME, inside, not_playing, write

FOE, HER, MODE = HOME + "/BP_Foe", HOME + "/BP_Princess", HOME + "/BP_BattleMode"
SHELLS = f'''
foe = blueprint("{FOE}", unreal.Character)
variables(foe, Health="real", Most="real", Hits="real", Firm="real", Flash="real", Busy="real", Pause="real", StrikeIn="real", Angle="real", Spread="real", Sight="real", Reach="real", Fast="real", Slow="real",
          Gone="real", TrailWait="real", TrailLong="real", TrailAt="real", Kind="int", Boss="bool", Awake="bool", Dead="bool", Half="bool", Side="real", Stride="real")
parts(foe, ("Trail", unreal.StaticMeshComponent, "Mesh"))
for name, mesh in (("ABP_Ghoul", "/Game/Monsters/Ghoul/ghoul_bones"), ("ABP_Boss", "/Game/Monsters/Undead/undead_bones")):
    variables(blueprint("{HOME}/" + name, unreal.AnimInstance, mesh), Speed="real", Dead="bool")
her = blueprint("{HER}", unreal.Character)
variables(her, Health="real", Busy="real", StrikeIn="real", Safe="real", Combo="int", Kind="int", Next="bool", Dead="bool", Shaking="real", StopUntil="real", TrailAt="real", TrailFrom="real", TrailLong="real",
          Bowing="bool", Loose="bool", Drawn="real", Dashing="real", Way="vector", Wait="real", Flash="real", Blade="real", Pace="real", Stride="real", BladeOut="bool", Aimed="vector", Locked=unreal.Actor)
parts(her, ("CameraBoom", unreal.SpringArmComponent, "CapsuleComponent"))
parts(her, ("FollowCamera", unreal.CameraComponent, "CameraBoom"), ("Sword", unreal.StaticMeshComponent, "Mesh"), ("Bow", unreal.StaticMeshComponent, "Mesh"), ("Crescent", unreal.StaticMeshComponent, "Mesh"),
      ("Trail", unreal.StaticMeshComponent, "Mesh"), ("StringA", unreal.StaticMeshComponent, "CapsuleComponent"), ("StringB", unreal.StaticMeshComponent, "CapsuleComponent"), ("Nocked", unreal.StaticMeshComponent, "Mesh"),
      ("Shine", unreal.PointLightComponent, "Mesh"), ("Embers", unreal.NiagaraComponent, "Mesh"))
variables(blueprint("{HOME}/ABP_War", unreal.AnimInstance, "{HOME}/War/warrior_bones"), Speed="real", Falling="bool", Dead="bool", Rise="real")
arrow = blueprint("{HOME}/BP_Arrow", unreal.Actor)
parts(arrow, ("Body", unreal.StaticMeshComponent, "DefaultSceneRoot"), ("Sparks", unreal.NiagaraComponent, "DefaultSceneRoot"), ("Shine", unreal.PointLightComponent, "DefaultSceneRoot"))
variables(arrow, Speed="vector", Age="real", Stuck="bool")
blade = blueprint("{HOME}/BP_Crescent", unreal.Actor)
parts(blade, ("Body", unreal.StaticMeshComponent, "DefaultSceneRoot"), ("Halo", unreal.StaticMeshComponent, "DefaultSceneRoot"), ("Sparks", unreal.NiagaraComponent, "DefaultSceneRoot"), ("Shine", unreal.PointLightComponent, "DefaultSceneRoot"))
variables(blade, Speed="vector", Age="real", Back="bool", Again="real")
ring = blueprint("{HOME}/BP_Ring", unreal.Actor)
parts(ring, ("Body", unreal.StaticMeshComponent, "DefaultSceneRoot"))
variables(ring, Age="real")
mode = blueprint("{MODE}", unreal.load_class(None, "/Game/ThirdPerson/Blueprints/BP_ThirdPersonGameMode.BP_ThirdPersonGameMode_C"))
variables(mode, Left="int", Ghouls="int", Won="bool", Seen="bool", Boss=unreal.Actor, Shown="real", Waves="int", Next="real")
hands = blueprint("{HOME}/BP_BattleHands", unreal.PlayerController)
variables(hands, Hud=unreal.UserWidget, Calm="real")
str(keep("{FOE}", "{HER}", "{MODE}", "{HOME}/ABP_Ghoul", "{HOME}/ABP_Boss", "{HOME}/ABP_War", "{HOME}/BP_Arrow", "{HOME}/BP_Crescent", "{HOME}/BP_Ring", "{HOME}/BP_BattleHands"))
'''
REAL, VECTOR = '"Float (double-precision)"', '"Vector Structure"'
HEADS = {
    FOE: f'''
(event `Hurt` (params (Amount :type {REAL}) (From :type {VECTOR}) (Push :type {REAL})) _)
(event `Think` (params (Her :type "{HER} Object Reference") (Step :type {REAL})) _)
(event `Face` (params (Way :type {VECTOR}) (Part :type {REAL})) _)
(event `WakeUp` _)
(event `Attack` (params (Far :type {REAL})) _)
(event `Strike` (params (Her :type "{HER} Object Reference")) _)
(event `Streak` (params (Wait :type {REAL}) (Long :type {REAL})) _)
(event `Ring` (params (Spot :type {VECTOR})) _)
(event `Rage` _)
(event `Die` _)
(event `Fade` (params (Step :type {REAL})) _)
(event `MoveTrail` (params (Step :type {REAL})) _)
''',
    HER: f'''
(event `Hurt` (params (Amount :type {REAL}) (From :type {VECTOR})) _)
(event `Shake` (params (Much :type {REAL})) _)
(event `Slash` _)
(event `Cut` _)
(event `Turn To Foe` (params (Range :type {REAL})) _)
(event `Shoot` _)
(event `Let Fly` _)
(event `Throw` _)
(event `Dash` _)
(event `Arms` (params (Step :type {REAL})) _)
(event `Trails` (params (Step :type {REAL})) _)
(event `String` _)
(event `Landed` (params (Place :type {VECTOR}) (Much :type {REAL})) _)
''',
    MODE: f'''
(event `Fallen` (params (Was Boss :type Boolean)) _)
(event `BossSeen` _)
(event `Call` (params (Many :type Integer) (Where :type {VECTOR})) _)
'''.replace("Was Boss", "`Was Boss`")}

if __name__ == "__main__":
    not_playing()
    inside(SHELLS)
    for path, text in HEADS.items() if "heads" in sys.argv else ():                 # only the first time: the empty heads replace finished logic
        write(path, text)
