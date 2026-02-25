"""Take screenshot via Chrome CDP."""
import json, base64, time, requests
from pathlib import Path
import websocket

CDP = "http://localhost:18800"
URL = "https://docs.google.com/spreadsheets/d/12KPn73IuE0SE6S_jHvH6InTDbILfkn0EhjVpLrUHg-U/edit#gid=902986173"
OUT = r"C:\Users\kuklev.d.s\clawd\tools\rascenka_screenshot.png"

# Get tabs
tabs = requests.get(f"{CDP}/json").json()

# Find existing sheets tab
target = None
for t in tabs:
    if "docs.google.com/spreadsheets" in t.get("url", "") and t.get("type") == "page":
        target = t
        break
if target is None:
    target = next((t for t in tabs if t.get("type") == "page"), None)

if target is None:
    print("No page tab found!")
    exit(1)

print(f"Using tab: {target.get('url','')[:80]}", flush=True)
ws_url = target["webSocketDebuggerUrl"]
print(f"WS URL: {ws_url}", flush=True)

ws = websocket.create_connection(ws_url, timeout=15)

# Navigate to the correct sheet
ws.send(json.dumps({"id": 1, "method": "Page.navigate", "params": {"url": URL}}))
time.sleep(6)

# Take screenshot
ws.send(json.dumps({
    "id": 2,
    "method": "Page.captureScreenshot",
    "params": {"format": "png", "clip": {"x": 0, "y": 0, "width": 1400, "height": 900, "scale": 1}}
}))

while True:
    raw = ws.recv()
    msg = json.loads(raw)
    mid = msg.get("id")
    if mid == 2:
        data = msg.get("result", {}).get("data", "")
        if data:
            Path(OUT).write_bytes(base64.b64decode(data))
            print(f"Saved: {OUT}", flush=True)
        else:
            print(f"Error: {msg}", flush=True)
        break

ws.close()
