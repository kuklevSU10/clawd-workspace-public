"""
Подключение к PBI Desktop через XMLA/HTTP протокол
"""
import requests, socket

PORT = 50170

# Тест 1: HTTP запрос к Analysis Services
print("Test 1: HTTP XMLA...")
try:
    r = requests.get(f"http://localhost:{PORT}/", timeout=5)
    print(f"  HTTP GET: {r.status_code} {r.text[:200]}")
except Exception as e:
    print(f"  HTTP error: {e}")

# Тест 2: XMLA DISCOVER запрос (список таблиц)
print("\nTest 2: XMLA DISCOVER...")
xmla_discover = """<?xml version="1.0" encoding="utf-8"?>
<Envelope xmlns="http://schemas.xmlsoap.org/soap/envelope/">
  <Body>
    <Discover xmlns="urn:schemas-microsoft-com:xml-analysis">
      <RequestType>DBSCHEMA_TABLES</RequestType>
      <Restrictions><RestrictionList /></Restrictions>
      <Properties><PropertyList>
        <DataSourceInfo>Data Source=localhost:{port}</DataSourceInfo>
        <Catalog>$</Catalog>
        <Format>Tabular</Format>
      </PropertyList></Properties>
    </Discover>
  </Body>
</Envelope>""".format(port=PORT)

try:
    r = requests.post(
        f"http://localhost:{PORT}/xmla",
        data=xmla_discover.encode("utf-8"),
        headers={"Content-Type": "text/xml; charset=utf-8", "SOAPAction": "urn:schemas-microsoft-com:xml-analysis:Discover"},
        timeout=10
    )
    print(f"  XMLA response: {r.status_code}")
    print(f"  Body: {r.text[:500]}")
except Exception as e:
    print(f"  XMLA error: {e}")

# Тест 3: TCP raw сокет
print("\nTest 3: TCP socket...")
try:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(3)
    result = s.connect_ex(("127.0.0.1", PORT))
    print(f"  Connect result: {result} (0=success)")
    if result == 0:
        # Отправим пустой запрос
        s.send(b"\x00\x00\x00\x04")
        data = s.recv(1024)
        print(f"  Response: {data[:50]}")
    s.close()
except Exception as e:
    print(f"  TCP error: {e}")

# Тест 4: Установка pyodbc и ADOMD
print("\nTest 4: pip install...")
import subprocess
r = subprocess.run(["pip", "show", "pyodbc"], capture_output=True, text=True)
print(f"  pyodbc: {r.stdout[:100] or 'not installed'}")
