"""Talks to the running Unreal editor over its own agent connection (this computer only).
python unreal/call.py list_toolsets                        a tool of the server itself
python unreal/call.py <toolset>/<tool> '<json arguments>'  a tool of a toolset
python unreal/call.py script.py                            runs a script inside the editor"""
import base64
import json
import sys
import urllib.request

URL = "http://127.0.0.1:8000/mcp"                       # not "localhost": that tries another way first and loses two seconds with every call
PYTHON = "editor_toolset.toolsets.python_scripting.PythonScriptingTools/execute_python"
session = None


def send(method, params=None, number=None, wait=600):
    global session
    body = {"jsonrpc": "2.0", "method": method, "params": params or {}}
    if number is not None:
        body["id"] = number
    head = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
    if session:
        head["Mcp-Session-Id"] = session
    with urllib.request.urlopen(urllib.request.Request(URL, json.dumps(body).encode(), head), timeout=wait) as r:
        session = r.headers.get("Mcp-Session-Id") or session
        text = r.read().decode("utf8")
    if number is None or not text.strip():
        return None
    for line in ([l[5:] for l in text.splitlines() if l.startswith("data:")] or [text]):
        d = json.loads(line)
        if d.get("id") == number:
            if "error" in d:
                raise SystemExit("error: " + json.dumps(d["error"])[:3000])
            return d["result"]


def use(tool, **given):
    """Runs a tool; returns its text and its pictures (bytes)."""
    if session is None:
        send("initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "game-build", "version": "1"}}, 1, 30)
        send("notifications/initialized")
    if "/" in tool:
        group, name = tool.split("/")
        tool, given = "call_tool", {"toolset_name": group, "tool_name": name, "arguments": given}
    result = send("tools/call", {"name": tool, "arguments": given}, 2)
    parts = result.get("content", [])
    text = "\n".join(p["text"] for p in parts if p.get("type") == "text")
    if result.get("isError"):
        raise SystemExit("error: " + text)
    return text, [base64.b64decode(p["data"]) for p in parts if p.get("type") == "image"]


def script(source):
    return use(PYTHON, script={"content": source, "language": "Python"})[0]


def not_playing():
    """Stops a script that changes the figure while someone plays: the figure would start anew in the running game and leave the picture black."""
    if '"[true' in script("import unreal\n[unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor()]").lower():
        raise SystemExit("the game is running: nothing was changed. Try again when it has ended")


if __name__ == "__main__":
    if sys.argv[1].endswith(".py"):
        print(script(open(sys.argv[1], encoding="utf8").read()))
    else:
        print(use(sys.argv[1], **(json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}))[0])
