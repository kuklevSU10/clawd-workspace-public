# -*- coding: utf-8 -*-
import re

filepath = r'C:\Users\kuklev.d.s\clawd\skills\notebooklm\scripts\ask_question.py'

with open(filepath, 'r', encoding='utf-8') as f:
    content = f.read()

# Replace common emojis with text equivalents
replacements = {
    '\u23f3': '[WAIT]',  # hourglass
    '\u26a0': '[WARN]',  # warning
    '\u2705': '[OK]',    # check mark
    '\u274c': '[X]',     # cross
    '\u2139': '[INFO]',  # info
}

for emoji, text in replacements.items():
    if emoji in content:
        print(f"Found emoji -> replacing with {text}")
        content = content.replace(emoji, text)

# Also replace any remaining high Unicode chars in print statements
def replace_emoji_in_line(match):
    line = match.group(0)
    # Remove emoji characters (above U+2000)
    cleaned = ''.join(c if ord(c) < 0x2000 or c in '\n\r\t' else '?' for c in line)
    return cleaned

# Write back
with open(filepath, 'w', encoding='utf-8') as f:
    f.write(content)

print("Done!")
