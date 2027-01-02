@echo off
rem Double-click: starts the battle (beta) alone, without the editor, in full screen. Leave it with Alt+F4. The valley is not touched.
rem Close the editor first: both together do not fit into the memory of this computer. Plug in the charger: on battery the graphics chip is slow.
start "" "C:\Program Files\Epic Games\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe" "%~dp0VanaraRising.uproject" /Game/Battle/Arena -game -fullscreen -ResX=1920 -ResY=1080 -ExecCmds="r.ScreenPercentage 100"
