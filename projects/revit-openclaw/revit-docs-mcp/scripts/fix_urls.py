"""Fix double .html in URLs and fix URL format (BLOG_BASE/year/month/slug.html)."""
import sqlite3
import re
from pathlib import Path

DB = r'C:\Users\kuklev.d.s\clawd\projects\revit-openclaw\revit-docs-mcp\cache\docs.db'
BLOG_BASE = "https://thebuildingcoder.typepad.com/blog"

conn = sqlite3.connect(DB)
rows = conn.execute("SELECT id, post_num, url FROM tbc_posts").fetchall()

fixed = 0
for row_id, post_num, url in rows:
    new_url = url
    # Fix double .html
    new_url = re.sub(r'\.html\.html$', '.html', new_url)
    # Fix wrong order year/month (check if month > 12 in path)
    # Pattern: blog/YEAR/MONTH/slug.html - YEAR should be 4 digits, MONTH 2 digits
    m = re.match(r'(https://thebuildingcoder\.typepad\.com/blog/)(\d+)/(\d+)/(.+)', new_url)
    if m:
        prefix, part1, part2, rest = m.groups()
        # If part1 is 2-digit and part2 is 4-digit, swap
        if len(part1) == 2 and len(part2) == 4:
            new_url = prefix + part2 + "/" + part1 + "/" + rest
    if new_url != url:
        conn.execute("UPDATE tbc_posts SET url=? WHERE id=?", (new_url, row_id))
        fixed += 1

conn.commit()
print("Fixed {} URLs".format(fixed))

# Also show sample
sample = conn.execute("SELECT url FROM tbc_posts WHERE url LIKE '%html.html%' LIMIT 5").fetchall()
print("Remaining double .html:", sample)

# Check sample good URLs
good = conn.execute("SELECT url FROM tbc_posts ORDER BY post_num LIMIT 5").fetchall()
for r in good:
    print(" ", r[0])
conn.close()
