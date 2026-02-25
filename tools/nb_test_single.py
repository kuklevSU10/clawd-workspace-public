"""
Test single NB question - captures all output for debug.
"""
import subprocess
import sys
from pathlib import Path

VENV_PYTHON = r"C:\Users\kuklev.d.s\clawd\skills\notebooklm\.venv\Scripts\python.exe"
NB_SCRIPT = r"C:\Users\kuklev.d.s\clawd\skills\notebooklm\scripts\ask_question.py"
NB_ID = "nb-004"
TMP_Q = r"C:\Users\kuklev.d.s\clawd\tools\nb_question_tmp.txt"

question = (
    "V ZhK Muza (Mangaeya), poziciya 1.1.1.1: Peregorodki iz kirpicha tolsch 120mm "
    "(material: kirpich, tolshchina: 120mm, obem: 427 m2). "
    "Kakaya zona primeneniya (MOP, kvartiry), tip kladki (peregorodka), "
    "est li osobye trebovaniya v PD?"
)

Path(TMP_Q).write_text(question, encoding="utf-8")

print("[TEST] Running NB script...", flush=True)
proc = subprocess.run(
    [VENV_PYTHON, NB_SCRIPT,
     "--notebook-id", NB_ID,
     "--question-file", TMP_Q,
     "--show-browser"],
    capture_output=False,  # Stream output directly
    timeout=300,
    cwd=r"C:\Users\kuklev.d.s\clawd\skills\notebooklm\scripts"
)
print(f"[TEST] Return code: {proc.returncode}", flush=True)
