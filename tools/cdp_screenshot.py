"""Take screenshot via Chrome CDP (no playwright needed)."""
import json, base64, time, requests
from pathlib import Path

CDP = "http://localhost:18800"
URL = "https://docs.google.com/spreadsheets/d/12KPn73IuE0SE6S_jHvH6InTDbILfkn0EhjVpLrUHg-U/edit#gid=902986173"
OUT = r"C:\Users\kuklev.d.s\clawd\tools\rascenka_screenshot.png"

# Get all targets
tabs = requests.get(f"{CDP}/json").json()
print(f"Found {len(tabs)} tabs:", flush=True)
for t in tabs:
    print(f"  {t.get('type','?')} | {t.get('url','')[:80]}", flush=True)

# Find sheets tab or pick first page tab
target = None
for t in tabs:
    if "docs.google.com/spreadsheets" in t.get("url", ""):
        target = t
        break
if target is None:
    # Use first page tab
    target = next((t for t in tabs if t.get("type") == "page"), tabs[0])

ws_url = target["webSocketDebuggerUrl"]
print(f"\nUsing: {target.get('url','')[:80]}", flush=True)

import websocket
import threading

result = {}
lock = threading.Event()

def on_message(ws, message):
    msg = json.loads(message)
    if "result" in msg and "data" in msg.get("result", {}):
        result["data"] = msg["result"]["data"]
        lock.set()
    elif "result" in msg:
        result["nav"] = msg.get("id")
        lock.set()

def on_open(ws):
    # Navigate
    ws.send(json.dumps({"id": 1, "method": "Page.navigate", "params": {"url": URL}}))

ws_app = websocket.WebSocketApp(ws_url, on_message=on_message, on_open=on_open)

t = threading.Thread(target=ws_app.run_forever)
t.daemon = True
t.start()

# Wait for navigation
lock.wait(timeout=15)
lock.clear()
print("Navigated. Waiting for render...", flush=True)
time.sleep(5)

# Take screenshot
result.clear()
lock.clear()

def take_screenshot(ws):
    ws.send(json.dumps({
        "id": 2,
        "method": "Page.captureScreenshot",
        "params": {"format": "png", "quality": 90}
    }))

# Re-trigger
ws_app.on_message = on_message
import websocket as ws2
ws_conn = ws2.create_connection(ws_url)
ws_conn.send(json.dumps({"id": 1, "method": "Page.navigate", "params": {"url": URL}}))
time.sleep(6)
ws_conn.send(json.dumps({"id": 2, "method": "Page.captureScreenshot", "params": {"format": "png"}}))

while True:
    raw = ws_conn.recv()
    msg = json.loads(raw)
    if msg.get("id") == 2 and "result" in msg:
        data = msg["result"].get("data", "")
        Path(OUT).write_bytes(base64.b64decode(data))
        print(f"Screenshot saved: {OUT} ({len(data)} chars b64)", flush=True)
        break
    elif msg.get("id") == 2:
        print(f"No screenshot data: {msg}", flush=True)
        break

ws_conn.close()
