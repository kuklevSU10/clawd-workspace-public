# -*- coding: utf-8 -*-
"""
Test NotebookLM with stdin (UTF-8 cyrillic)
"""
import subprocess
import sys

PYTHON = r"C:\Users\kuklev.d.s\clawd\skills\notebooklm\.venv\Scripts\python.exe"
SCRIPT = r"C:\Users\kuklev.d.s\clawd\skills\notebooklm\scripts\ask_question.py"

question = "Есть ли в проекте работа: устройство кладки стен?"
notebook_id = "nb-004"

print(f"Question: {question}", flush=True)
print(f"Notebook: {notebook_id}", flush=True)
print("-" * 50, flush=True)

proc = subprocess.Popen(
    [PYTHON, SCRIPT, "--stdin", "--notebook-id", notebook_id],
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
    env={"PYTHONIOENCODING": "utf-8"}
)

stdout, _ = proc.communicate(input=question.encode('utf-8'), timeout=120)
print(stdout.decode('utf-8', errors='replace'))
print("-" * 50, flush=True)
print(f"Exit code: {proc.returncode}", flush=True)
