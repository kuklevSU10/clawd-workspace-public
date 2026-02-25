import json
import urllib.request
import sys

code = open(sys.argv[1], encoding='utf-8').read()
payload = json.dumps({"code": code}).encode('utf-8')

req = urllib.request.Request(
    "http://localhost:48884/revit_mcp/execute_code/",
    data=payload,
    headers={"Content-Type": "application/json; charset=utf-8"},
    method="POST"
)
out_file = sys.argv[2] if len(sys.argv) > 2 else None

try:
    with urllib.request.urlopen(req, timeout=30) as resp:
        result = json.loads(resp.read().decode('utf-8'))
        output = result.get("output", result.get("result", str(result)))
        if out_file:
            with open(out_file, 'w', encoding='utf-8') as f:
                f.write(output)
        else:
            sys.stdout.buffer.write(output.encode('utf-8'))
except urllib.error.HTTPError as e:
    body = e.read().decode('utf-8')
    err = "HTTP Error {}: {}".format(e.code, body[:2000])
    if out_file:
        open(out_file, 'w', encoding='utf-8').write(err)
    else:
        print(err)
