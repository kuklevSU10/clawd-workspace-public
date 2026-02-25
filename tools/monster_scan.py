import socket
import json
import urllib.request

IP = "100.105.16.68"
TOKEN = "515b4b51e7752840d58514dc5dbb3c55e940b8763199f55c"

# Сканируем порты Clawdbot/OpenClaw диапазон
ports = [18789, 18790, 18791, 18792, 18800, 18809, 18810, 19789]

for port in ports:
    tcp = socket.socket()
    tcp.settimeout(1)
    result = tcp.connect_ex((IP, port))
    tcp.close()
    if result == 0:
        # Порт открыт, пробуем HTTP
        try:
            req = urllib.request.Request(
                f"http://{IP}:{port}/v1/chat/completions",
                data=json.dumps({"model":"clawdbot:main","messages":[{"role":"user","content":"ping"}]}).encode(),
                headers={"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"},
                method="POST"
            )
            with urllib.request.urlopen(req, timeout=5) as r:
                print(f"PORT {port}: HTTP OK {r.status}", flush=True)
        except urllib.error.HTTPError as e:
            print(f"PORT {port}: OPEN, HTTP {e.code}", flush=True)
        except Exception as e:
            print(f"PORT {port}: OPEN, ERR {str(e)[:50]}", flush=True)
    else:
        pass  # Closed, skip
