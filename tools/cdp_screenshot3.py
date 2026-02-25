"""Take screenshot via Chrome CDP - use 127.0.0.1 explicitly."""
import json, base64, time, requests
from pathlib import Path
import websocket

URL_SHEET = "https://docs.google.com/spreadsheets/d/12KPn73IuE0SE6S_jHvH6InTDbILfkn0EhjVpLrUHg-U/edit#gid=902986173"
OUT = r"C:\Users\kuklev.d.s\clawd\tools\rascenka_screenshot.png"

# Find sheets tab
tabs = requests.get("http://127.0.0.1:18800/json").json()
sheets_tab = next(
    (t for t in tabs if "docs.google.com/spreadsheets" in t.get("url","") and t.get("type")=="page"),
    None
)
if not sheets_tab:
    sheets_tab = next((t for t in tabs if t.get("type")=="page"), None)

if not sheets_tab:
    print("ERROR: No page tab found")
    exit(1)

# Replace localhost with 127.0.0.1 in WS URL to avoid IPv6 issues
ws_url = sheets_tab["webSocketDebuggerUrl"].replace("localhost", "127.0.0.1")
print(f"Tab: {sheets_tab['url'][:70]}", flush=True)
print(f"WS: {ws_url}", flush=True)

ws = websocket.create_connection(ws_url, timeout=15)
print("Connected!", flush=True)

# Navigate to correct tab
ws.send(json.dumps({"id": 1, "method": "Page.navigate", "params": {"url": URL_SHEET}}))
time.sleep(5)
print("Page loaded. Taking screenshot...", flush=True)

# Take screenshot (clip to viewport)
ws.send(json.dumps({
    "id": 2,
    "method": "Page.captureScreenshot",
    "params": {"format": "png", "captureBeyondViewport": False}
}))

while True:
    raw = ws.recv()
    msg = json.loads(raw)
    if msg.get("id") == 2:
        data = msg.get("result", {}).get("data", "")
        if data:
            Path(OUT).write_bytes(base64.b64decode(data))
            print(f"Screenshot saved: {OUT} ({len(data)} chars b64)", flush=True)
        else:
            print(f"No data in response: {msg}", flush=True)
        break

ws.close()
