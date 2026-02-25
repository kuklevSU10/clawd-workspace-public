# -*- coding: utf-8 -*-
import json, sys
sec_id = sys.argv[1] if len(sys.argv) > 1 else "32"
path = r"C:\Users\kuklev.d.s\clawd\projects\bim-vor\vor_sections\section_{}.json".format(sec_id)
d = json.load(open(path, encoding="utf-8"))
out = r"C:\Users\kuklev.d.s\clawd\projects\bim-vor\vor_sections\check_out.txt"
with open(out, "w", encoding="utf-8") as f:
    f.write(json.dumps(d, ensure_ascii=False, indent=2))
print("Written to", out, flush=True)
