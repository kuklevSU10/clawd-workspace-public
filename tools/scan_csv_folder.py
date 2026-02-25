"""
Сканирует папку с CSV — только метаданные (размер, первая строка)
Никаких данных в память не грузит
"""
import sys, os, glob, csv

def main():
    folder = sys.argv[1] if len(sys.argv) > 1 else input("Путь к папке: ").strip()
    
    if not os.path.exists(folder):
        print(f"Папка не найдена: {folder}")
        return

    csv_files = sorted(glob.glob(os.path.join(folder, "*.csv")))
    if not csv_files:
        csv_files = sorted(glob.glob(os.path.join(folder, "**", "*.csv"), recursive=True))

    total_size = sum(os.path.getsize(f) for f in csv_files)
    print(f"Найдено: {len(csv_files)} файлов, суммарно {total_size/1024/1024/1024:.2f} GB\n")

    print(f"{'Размер MB':>10}  {'Строк (оц.)':>12}  Файл / Колонки")
    print("-" * 100)

    for f in csv_files:
        size_mb = os.path.getsize(f) / 1024 / 1024
        name = os.path.basename(f)

        # Читаем только первую строку (заголовки)
        try:
            with open(f, encoding="utf-8-sig", errors="replace") as fh:
                reader = csv.reader(fh)
                headers = next(reader, [])
            # Оцениваем кол-во строк по размеру файла и первой строке
            first_line_size = len(",".join(headers)) + 10
            est_rows = int(os.path.getsize(f) / max(first_line_size, 1)) if first_line_size > 0 else "?"
            cols_str = " | ".join(headers[:8])
            if len(headers) > 8: cols_str += f" ... +{len(headers)-8} cols"
            print(f"{size_mb:>10.1f}  {str(est_rows):>12}  {name}")
            print(f"{'':>10}  {'':>12}  Колонки ({len(headers)}): {cols_str}")
            print()
        except Exception as e:
            print(f"{size_mb:>10.1f}  {'?':>12}  {name} [ERROR: {e}]")

    print(f"\nИтого: {total_size/1024/1024/1024:.2f} GB в {len(csv_files)} файлах")

if __name__ == "__main__":
    main()
