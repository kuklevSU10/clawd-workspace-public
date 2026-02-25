import json

with open(r"C:\Users\kuklev.d.s\clawd\tenders\muza_demorun\kladka\01_vor_raw_clean.json", 'r', encoding='utf-8') as f:
    data = json.load(f)

suspicious = [p for p in data["positions"] if p.get("num","").startswith("1.14") or p.get("num","").startswith("1.15")]

# Write to text file to avoid PowerShell encoding issues
with open(r"C:\Users\kuklev.d.s\clawd\tools\check_1_14_result.txt", 'w', encoding='utf-8') as f:
    for p in suspicious:
        f.write(f"NUM: {p['num']}\n")
        f.write(f"NAME: {p['name']}\n")
        f.write(f"vol: {p['volume']} unit: {p['unit']} mat: {p['material_type']}\n")
        f.write("-"*80 + "\n")

print("Done. Written to check_1_14_result.txt", flush=True)
