import shutil
import os

src = r"C:\Users\kuklev.d.s\clawd\tools\calc_db.json"
dst = r"C:\Users\kuklev.d.s\clawd\tools\calc_db_backup.json"

shutil.copy(src, dst)

src_size = os.path.getsize(src)
dst_size = os.path.getsize(dst)

print(f"Backup created: {dst}", flush=True)
print(f"Source size: {src_size} bytes", flush=True)
print(f"Backup size: {dst_size} bytes", flush=True)
print("OK" if src_size == dst_size else "ERROR: sizes differ!", flush=True)
