"""
Исследует структуру PBIX файла (ZIP) без загрузки данных
"""
import zipfile, os, json

PBIX = r"C:\Users\kuklev.d.s\Downloads\Telegram Desktop\база Power BI от 06.11.2025.pbix"

if not os.path.exists(PBIX):
    # Пробуем найти файл
    import glob
    files = glob.glob(r"C:\Users\kuklev.d.s\Downloads\**\*.pbix", recursive=True)
    print("Found PBIX files:")
    for f in files: print(f"  {f}")
    PBIX = files[0] if files else None

if not PBIX:
    print("No PBIX found"); exit()

print(f"File: {PBIX}")
print(f"Size: {os.path.getsize(PBIX)/1024/1024:.1f} MB")

with zipfile.ZipFile(PBIX, 'r') as z:
    entries = z.infolist()
    print(f"\nZIP entries ({len(entries)}):")
    for e in sorted(entries, key=lambda x: -x.file_size)[:30]:
        print(f"  {e.file_size/1024/1024:6.1f}MB  {e.filename}")
    
    # Читаем только маленькие JSON файлы (метаданные)
    print("\n--- Metadata files ---")
    for e in entries:
        if e.file_size < 50000 and e.filename.endswith('.json'):
            print(f"\n== {e.filename} ({e.file_size} bytes) ==")
            with z.open(e) as f:
                content = f.read().decode('utf-8-sig', errors='replace')
                try:
                    data = json.loads(content)
                    print(json.dumps(data, ensure_ascii=False, indent=2)[:1000])
                except:
                    print(content[:500])
