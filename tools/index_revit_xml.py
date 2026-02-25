"""
Parse RevitAPI.xml, RevitAPIUI.xml, RevitAPIIFC.xml
and index into cache/docs.db -> revit_api_members table
"""
import xml.etree.ElementTree as ET
import sqlite3
import os
import re
import sys

DB_PATH = r"C:\Users\kuklev.d.s\clawd\projects\revit-openclaw\revit-docs-mcp\cache\docs.db"
XML_FILES = [
    (r"C:\Program Files\Autodesk\Revit 2023\RevitAPI.xml",    "RevitAPI"),
    (r"C:\Program Files\Autodesk\Revit 2023\RevitAPIUI.xml",  "RevitAPIUI"),
    (r"C:\Program Files\Autodesk\Revit 2023\RevitAPIIFC.xml", "RevitAPIIFC"),
]
BASE_URL = "https://www.revitapidocs.com/2023/{slug}.htm"

def clean_text(t):
    if not t:
        return ""
    t = re.sub(r'\s+', ' ', t.strip())
    return t[:2000]

def slug_from_name(name):
    # M:Autodesk.Revit.DB.Wall.Width -> Autodesk-Revit-DB-Wall-Width
    name = re.sub(r'^[MTPFE]:', '', name)
    name = re.sub(r'\(.*\)', '', name)
    return name.replace('.', '-')

def parse_member_type(prefix):
    return {
        'M': 'Method',
        'T': 'Type',
        'P': 'Property',
        'F': 'Field',
        'E': 'Event',
    }.get(prefix, 'Other')

def extract_namespace(full_name):
    # Autodesk.Revit.DB.Wall -> Autodesk.Revit.DB
    parts = full_name.split('.')
    return '.'.join(parts[:-1]) if len(parts) > 1 else full_name

conn = sqlite3.connect(DB_PATH)

# Создаём таблицу
conn.execute("""
    CREATE TABLE IF NOT EXISTS revit_api_members (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        member_type TEXT,
        full_name   TEXT UNIQUE,
        short_name  TEXT,
        namespace   TEXT,
        summary     TEXT,
        params      TEXT,
        returns     TEXT,
        remarks     TEXT,
        source      TEXT,
        url         TEXT
    )
""")
conn.execute("CREATE INDEX IF NOT EXISTS idx_ram_name ON revit_api_members(short_name)")
conn.execute("CREATE INDEX IF NOT EXISTS idx_ram_ns ON revit_api_members(namespace)")
conn.execute("CREATE INDEX IF NOT EXISTS idx_ram_type ON revit_api_members(member_type)")
conn.commit()

total = 0
skipped = 0

for xml_path, source in XML_FILES:
    if not os.path.exists(xml_path):
        print(f"SKIP (not found): {xml_path}", flush=True)
        continue

    print(f"\nParsing {source} ({os.path.getsize(xml_path)//1024} KB)...", flush=True)
    tree = ET.parse(xml_path)
    root = tree.getroot()
    members = root.findall('.//member')
    print(f"  Found {len(members)} members", flush=True)

    batch = []
    for m in members:
        raw_name = m.get('name', '')
        if not raw_name:
            continue

        prefix = raw_name[0] if raw_name else ''
        full_name = re.sub(r'^[MTPFE]:', '', raw_name)
        full_name = re.sub(r'\(.*\)', '', full_name)  # remove params from signature

        parts = full_name.split('.')
        short_name = parts[-1] if parts else full_name
        namespace = '.'.join(parts[:-1]) if len(parts) > 1 else ''

        summary_el = m.find('summary')
        summary = clean_text(summary_el.text if summary_el is not None else '')
        # Also gather nested text
        if summary_el is not None:
            summary = clean_text(''.join(summary_el.itertext()))

        # Params
        params_parts = []
        for p in m.findall('param'):
            pname = p.get('name', '')
            ptext = clean_text(''.join(p.itertext()))
            if pname and ptext:
                params_parts.append(f"{pname}: {ptext}")
        params = '; '.join(params_parts)[:500]

        # Returns
        ret_el = m.find('returns')
        returns = clean_text(''.join(ret_el.itertext())) if ret_el is not None else ''

        # Remarks
        rem_el = m.find('remarks')
        remarks = clean_text(''.join(rem_el.itertext())) if rem_el is not None else ''

        url = BASE_URL.format(slug=slug_from_name(raw_name))
        member_type = parse_member_type(prefix)

        batch.append((member_type, full_name, short_name, namespace,
                      summary, params, returns, remarks, source, url))

    # Insert batch
    inserted = 0
    for row in batch:
        try:
            conn.execute("""
                INSERT OR IGNORE INTO revit_api_members
                (member_type, full_name, short_name, namespace, summary,
                 params, returns, remarks, source, url)
                VALUES (?,?,?,?,?,?,?,?,?,?)
            """, row)
            inserted += 1
        except Exception as e:
            skipped += 1

    conn.commit()
    total += inserted
    print(f"  Inserted: {inserted}", flush=True)

# Stats
print(f"\n{'='*50}", flush=True)
print(f"Total inserted: {total}", flush=True)
print(f"Skipped (duplicates/errors): {skipped}", flush=True)

# Breakdown
rows = conn.execute("""
    SELECT member_type, COUNT(*) as cnt 
    FROM revit_api_members 
    GROUP BY member_type 
    ORDER BY cnt DESC
""").fetchall()
print("\nBreakdown by type:", flush=True)
for r in rows:
    print(f"  {r[0]}: {r[1]}", flush=True)

# FTS5 для быстрого поиска
conn.execute("""
    CREATE VIRTUAL TABLE IF NOT EXISTS revit_api_fts
    USING fts5(
        short_name, namespace, summary, params, returns, remarks,
        content='revit_api_members', content_rowid='id'
    )
""")
print("\nBuilding FTS5 index...", flush=True)
conn.execute("INSERT INTO revit_api_fts(revit_api_fts) VALUES('rebuild')")
conn.commit()
print("FTS5 index built!", flush=True)

db_size = os.path.getsize(DB_PATH) / 1024 / 1024
print(f"\nFinal DB size: {db_size:.1f} MB", flush=True)
conn.close()
print("DONE!", flush=True)
