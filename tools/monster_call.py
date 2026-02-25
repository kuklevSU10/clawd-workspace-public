import urllib.request
import json
import sys

TOKEN = "515b4b51e7752840d58514dc5dbb3c55e940b8763199f55c"
URL = "http://100.105.16.68:18789/v1/chat/completions"

message = sys.stdin.read() if not sys.argv[1:] else " ".join(sys.argv[1:])

payload = json.dumps({
    "model": "clawdbot:main",
    "messages": [{"role": "user", "content": message}]
}).encode("utf-8")

req = urllib.request.Request(URL, data=payload, headers={
    "Authorization": f"Bearer {TOKEN}",
    "Content-Type": "application/json"
}, method="POST")

with urllib.request.urlopen(req, timeout=60) as r:
    result = json.loads(r.read())
    content = result["choices"][0]["message"]["content"]
    print(content, flush=True)
