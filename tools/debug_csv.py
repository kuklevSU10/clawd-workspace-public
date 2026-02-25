import csv
csv.field_size_limit(10 * 1024 * 1024)

path = r"C:\Users\kuklev.d.s\Downloads\Лосев\АВР.csv"
with open(path, "r", encoding="utf-8-sig") as f:
    reader = csv.reader(f, delimiter=";")
    header = next(reader)
    print(f"Header count: {len(header)}", flush=True)
    for i, h in enumerate(header):
        print(f"  [{i}] {repr(h)}", flush=True)
    
    for j, row in enumerate(reader):
        if j >= 3:
            break
        print(f"\nRow {j} ({len(row)} cols):", flush=True)
        print(f"  [4] = {repr(row[4][:80])}", flush=True)
        # Check if any field starts with 2025
        for i, v in enumerate(row):
            if "2025" in v[:10]:
                print(f"  FOUND 2025 at [{i}]: {repr(v[:60])}", flush=True)

# Now scan for first 2025 row
print("\n--- Scanning for first 2025 row ---", flush=True)
with open(path, "r", encoding="utf-8-sig") as f:
    reader = csv.reader(f, delimiter=";")
    header = next(reader)
    for j, row in enumerate(reader):
        if j > 2_900_000:
            print("Gave up at 2.9M", flush=True)
            break
        if len(row) > 4 and row[4].strip().startswith("2025"):
            print(f"Found at row {j}: col[4]={repr(row[4][:60])}", flush=True)
            break
        if j % 500000 == 0 and j > 0:
            print(f"  Scanned {j} rows, col[4] sample: {repr(row[4][:40])}", flush=True)
