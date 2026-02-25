import sys
with open(r'C:\Users\kuklev.d.s\clawd\projects\revit-openclaw\mcp-server-for-revit-python\custom_tools\bim_query.py', 'rb') as f:
    raw = f.read()

# Find mappings = [ 
idx = raw.find(b'mappings = [')
print("Raw bytes around mappings:")
sample = raw[idx:idx+200]
print(repr(sample))
print()
# Find first non-ASCII character after mappings
for i, b in enumerate(sample):
    if b > 127:
        print(f"Non-ASCII at offset {i}: byte={b:02x} ({b})")
        print(f"  Context: {repr(sample[max(0,i-5):i+5])}")
        break
