with open(r'C:\Users\kuklev.d.s\clawd\projects\revit-openclaw\mcp-server-for-revit-python\custom_tools\bim_query.py', encoding='utf-8') as f:
    content = f.read()

# Find the mappings array
idx = content.find("mappings = [")
print("Mappings section (utf-8):")
print(content[idx:idx+500])
print()
# Check if keywords are proper unicode
idx2 = content.find("'стен")
if idx2 > 0:
    print("Found 'стен' at index", idx2)
    print("Context:", content[idx2:idx2+50])
else:
    print("'стен' NOT found - checking raw bytes around mappings...")
    raw = content[content.find("mappings = ["):content.find("mappings = [")+200]
    print("Raw:", raw[:200])
    for c in raw[raw.find("'"):raw.find("'")+20]:
        print(f"  U+{ord(c):04X} ({c!r})")
