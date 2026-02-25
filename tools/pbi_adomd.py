"""
Подключение через ADOMD.NET (идёт в комплекте с Power BI Desktop)
"""
import sys, glob, os

PORT = 50170

# Ищем ADOMD.NET dll в Power BI Desktop
pbi_paths = [
    r"C:\Program Files\Microsoft Power BI Desktop\bin",
    r"C:\Program Files (x86)\Microsoft Power BI Desktop\bin",
    r"C:\Users\kuklev.d.s\AppData\Local\Microsoft\Power BI Desktop",
]
adomd_dll = None
for path in pbi_paths:
    found = glob.glob(os.path.join(path, "**", "*AdomdClient*"), recursive=True)
    if found:
        adomd_dll = found[0]
        print(f"Found ADOMD: {adomd_dll}")
        break

if not adomd_dll:
    # Широкий поиск
    found = glob.glob(r"C:\Program Files\**\*AdomdClient*.dll", recursive=True)
    found += glob.glob(r"C:\Users\**\*AdomdClient*.dll", recursive=True)
    if found:
        adomd_dll = found[0]
        print(f"Found: {adomd_dll}")

if not adomd_dll:
    print("ADOMD.NET not found, trying pythonnet approach...")

# Пробуем pythonnet
try:
    import pythonnet
    import clr
    print(f"pythonnet ok: {pythonnet.__version__}")

    if adomd_dll:
        clr.AddReference(adomd_dll.replace(".dll", ""))
    else:
        clr.AddReference("Microsoft.AnalysisServices.AdomdClient")

    from Microsoft.AnalysisServices.AdomdClient import AdomdConnection
    conn_str = f"Data Source=localhost:{PORT};Timeout=30;"
    conn = AdomdConnection(conn_str)
    conn.Open()
    print("Connected!")

    cmd = conn.CreateCommand()
    cmd.CommandText = "SELECT [TABLE_NAME] FROM $SYSTEM.DBSCHEMA_TABLES WHERE TABLE_TYPE = 'TABLE'"
    reader = cmd.ExecuteReader()
    tables = []
    while reader.Read():
        tables.append(reader.GetString(0))
    reader.Close()
    conn.Close()

    print(f"Tables ({len(tables)}):")
    for t in tables[:20]:
        print(f"  {t}")

except ImportError:
    print("pythonnet not installed, trying pip...")
    import subprocess
    r = subprocess.run([sys.executable, "-m", "pip", "install", "pythonnet", "pyadomd"], capture_output=True, text=True)
    print(r.stdout[-500:])
    print(r.stderr[-200:])
except Exception as e:
    print(f"Error: {e}")
