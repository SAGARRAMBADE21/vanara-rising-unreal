#!/bin/sh
# Starts the editor with this project, or restarts it, and loads the whole valley. Unsaved changes stop the restart.
# With a level, for example  sh unreal/start.sh /Game/Battle/Arena , it opens only that one and needs half the memory.
cd "$(dirname "$0")/.." || exit 1
if tasklist | grep -q UnrealEditor.exe; then
  python unreal/call.py EditorToolset.EditorAppToolset/ExitEditor '{"bDiscardUnsavedChanges": false}' || exit 1
  for i in $(seq 1 30); do tasklist | grep -q UnrealEditor.exe || break; sleep 1; done
fi
MSYS_NO_PATHCONV=1 "/c/Program Files/Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor.exe" "$(cygpath -m "$PWD")/VanaraRising.uproject" ${1:+"$1"} >/dev/null 2>&1 &
for i in $(seq 1 90); do sleep 1; netstat -ano | grep -q "127.0.0.1:8000 .*LISTENING" && break; done
for i in $(seq 1 30); do                       # busy at first: asks again until the valley is loaded
  sleep 4
  if [ -n "$1" ]; then python unreal/call.py check/state.py 2>&1 | grep "$1" && break; continue; fi
  python unreal/call.py unreal/load.py 2>&1 | grep returnValue && break
done
for flag in Splines BillboardSprites SelectionOutline Grid; do      # the editor's own lines and icons, back at every start
  python unreal/call.py EditorToolset.EditorAppToolset/SetShowFlag "{\"flagName\": \"$flag\", \"bEnabled\": false}" >/dev/null
done
