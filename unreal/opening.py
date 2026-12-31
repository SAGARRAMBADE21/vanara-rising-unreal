"""The first seconds of the game: the picture stays black until the grass around the figure has grown, then it fades in.
The unicorn appears near her while it is still black. Runs from outside, after swim.py and ride.py: python unreal/opening.py"""
import json

from call import not_playing, script, use

FIGURE = "/Game/ThirdPerson/Blueprints/BP_ThirdPersonCharacter"
DARK = 4.0                                            # seconds; Unreal needs them to set the grass, even with the faster setting used meanwhile
OPENING = """
(event `self.ReceiveBeginPlay`
  (bind eyes (`GameplayStatics.GetPlayerCameraManager` 0))
  (`PlayerCameraManager.SetManualCameraFade` :`self` eyes :`InFadeAmount` 1.0 :`Color` (struct :`A` 1.0) :`bInFadeAudio` false)
  (`self.DisableInput` (`GameplayStatics.GetPlayerController` 0))
  (`KismetSystemLibrary.ExecuteConsoleCommand` "grass.MaxCreatePerFrame 64")
  (`KismetSystemLibrary.ExecuteConsoleCommand` "grass.TickInterval 1")
  (`KismetSystemLibrary.Delay` %s)
  (`KismetSystemLibrary.ExecuteConsoleCommand` "grass.MaxCreatePerFrame 4")
  (`self.Call`)
  (`self.EnableInput` (`GameplayStatics.GetPlayerController` 0))
  (`PlayerCameraManager.StartCameraFade` :`self` eyes :`FromAlpha` 1.0 :`ToAlpha` 0.0 :`Duration` 1.5 :`Color` (struct :`A` 1.0) :`bShouldFadeAudio` false :`bHoldWhenFinished` false))
""" % DARK
not_playing()
print(json.loads(use("BlueprintToolsets.BlueprintDslToolset/Write", assetPath=FIGURE, dsl=OPENING)[0])["returnValue"]["revision"])
print(script(f'import unreal\nunreal.BlueprintEditorLibrary.compile_blueprint(unreal.load_asset("{FIGURE}"))\nunreal.EditorAssetLibrary.save_asset("{FIGURE}", only_if_is_dirty=False)'))
