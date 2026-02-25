"""Open sheet in browser, wait, take screenshot with Pillow."""
import subprocess, time
from PIL import ImageGrab
from pathlib import Path

URL = "https://docs.google.com/spreadsheets/d/12KPn73IuE0SE6S_jHvH6InTDbILfkn0EhjVpLrUHg-U/edit#gid=902986173"
OUT = r"C:\Users\kuklev.d.s\clawd\tools\rascenka_screenshot.png"

# Open URL in the running browser via CDP navigate (using HTTP API)
import requests, json

tabs = requests.get("http://localhost:18800/json").json()
sheets_tab = next((t for t in tabs if "docs.google.com/spreadsheets" in t.get("url","") and t.get("type")=="page"), None)

if sheets_tab:
    tid = sheets_tab["id"]
    # Activate this tab
    requests.get(f"http://localhost:18800/json/activate/{tid}")
    print(f"Activated tab: {sheets_tab['url'][:60]}", flush=True)
else:
    # Open new tab
    r = requests.put("http://localhost:18800/json/new?" + URL)
    print(f"Opened new tab: {r.text[:100]}", flush=True)

time.sleep(4)

# Take screenshot of entire screen
img = ImageGrab.grab()
img.save(OUT)
print(f"Screenshot saved: {OUT} ({img.size[0]}x{img.size[1]})", flush=True)
