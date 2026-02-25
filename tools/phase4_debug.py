# -*- coding: utf-8 -*-
"""Debug: show sub_rows for matched entries"""
import json

DB_PATH = r'C:\Users\kuklev.d.s\clawd\tools\calc_db.json'

with open(DB_PATH, encoding='utf-8') as f:
    db = json.load(f)

# Find the entries we matched
targets = [
    "Комплекс работ по устройству стен из бетонных блоков КСР",
    "Кладка наружных стен из газобетонных блоков Ytong",
    "Комплекс работ по устройству стен в МОП из ячеистобетонных",
    "Комплекс работ по устройству перегородок из кирпича",
]

for entry in db:
    name = entry.get('name', '')
    for t in targets:
        if t.lower() in name.lower():
            print("=" * 60, flush=True)
            print("NAME:", name, flush=True)
            print("UNIT:", entry.get('unit',''), flush=True)
            print("SOURCE:", entry.get('source',''), flush=True)
            print("QTY:", entry.get('qty', ''), flush=True)
            print("SUB_ROWS:", flush=True)
            for sub in entry.get('sub_rows', [])[:8]:
                mt = sub.get('mat_type','')
                price = sub.get('price', 0)
                coeff = sub.get('coeff', 1.0)
                unit = sub.get('unit','')
                sname = sub.get('name','')
                row_type = sub.get('row_type','')
                print(f"  [{row_type}|{mt}] {sname} | price={price} | coeff={coeff} | unit={unit}", flush=True)
            print(flush=True)
            break
