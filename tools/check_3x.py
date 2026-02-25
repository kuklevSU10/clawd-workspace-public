import json

with open(r"C:\Users\kuklev.d.s\clawd\tenders\muza_demorun\kladka\01_vor_raw_clean.json", 'r', encoding='utf-8') as f:
    data = json.load(f)

suspicious = [p for p in data["positions"] if p.get("num","").startswith("3.") or p.get("num","").startswith("4.") or p.get("num","").startswith("5.")]

with open(r"C:\Users\kuklev.d.s\clawd\tools\check_3x_result.txt", 'w', encoding='utf-8') as f:
    for p in suspicious:
        f.write(f"NUM: {p['num']}\n")
        f.write(f"NAME: {p['name']}\n")
        f.write(f"vol: {p['volume']} unit: {p['unit']} mat: {p['material_type']} t={p.get('thickness_mm')}mm\n")
        f.write("-"*80 + "\n")

print("Done", flush=True)
