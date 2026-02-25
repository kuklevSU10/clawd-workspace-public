import requests, json
tabs = requests.get("http://localhost:18800/json").json()
for t in tabs:
    if t.get("type") == "page":
        print(f"URL: {t.get('url','')[:70]}")
        print(f"WS:  {t.get('webSocketDebuggerUrl','')}")
        print()
