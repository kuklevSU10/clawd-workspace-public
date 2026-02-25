"""
Подключение к Power BI Desktop Analysis Services
Только метаданные — список таблиц и колонок
"""
import subprocess, sys

PORT = 50170

# Пробуем через pyodbc + MSOLAP
try:
    import pyodbc
    print("pyodbc available")
    # Ищем MSOLAP драйвер
    drivers = [d for d in pyodbc.drivers() if "MSOLAP" in d or "Analysis" in d]
    print(f"MSOLAP drivers: {drivers}")
except ImportError:
    print("pyodbc not available, trying alternative...")

# Альтернатива через pyadomd
try:
    import pyadomd
    print("pyadomd available")
except ImportError:
    print("pyadomd not available")

# Альтернатива: ADO через COM (Windows)
try:
    import win32com.client
    print("win32com available")
    conn_str = f"Provider=MSOLAP;Data Source=localhost:{PORT};Integrated Security=SSPI"
    conn = win32com.client.Dispatch("ADODB.Connection")
    conn.Open(conn_str)
    print("Connected via ADODB!")

    # Получаем список таблиц
    rs = conn.Execute("SELECT [TABLE_NAME] FROM $SYSTEM.DBSCHEMA_TABLES WHERE TABLE_TYPE = 'TABLE'")[0]
    tables = []
    while not rs.EOF:
        tables.append(rs.Fields("TABLE_NAME").Value)
        rs.MoveNext()
    print(f"\nТаблицы ({len(tables)}):")
    for t in tables[:20]:
        print(f"  {t}")
    conn.Close()
except Exception as e:
    print(f"win32com error: {e}")
