"""
Phase 2 - NotebookLM enrichment for kladka positions.
Uses venv Python that has patchright installed.
"""
import subprocess
import json
import time
from pathlib import Path

VENV_PYTHON = r"C:\Users\kuklev.d.s\clawd\skills\notebooklm\.venv\Scripts\python.exe"
NB_SCRIPT = r"C:\Users\kuklev.d.s\clawd\skills\notebooklm\scripts\ask_question.py"
NB_ID = "nb-004"
VOR_FILE = r"C:\Users\kuklev.d.s\clawd\tenders\muza_demorun\kladka\01_vor_final.json"
OUT_FILE = r"C:\Users\kuklev.d.s\clawd\tenders\muza_demorun\kladka\03_nb_answers.json"
TMP_Q = r"C:\Users\kuklev.d.s\clawd\tools\nb_question_tmp.txt"

# Load positions
data = json.loads(Path(VOR_FILE).read_text(encoding="utf-8"))
positions = data["positions"]
print(f"[INFO] Loaded {len(positions)} positions", flush=True)

# Build questions
questions = []
for p in positions:
    num = p.get("num", "")
    mat = p.get("material_type", "")
    t = p.get("thickness_mm", 0)
    vol = p.get("volume", 0)
    name_short = p.get("name", "")[:150]
    surcharges = p.get("surcharges", [])

    # Special hints per position
    hint = ""
    if num == "1.1.3.1":
        hint = " Уточни: требования огнестойкости EI30, это межквартирные стены?"
    elif num == "1.1.15":
        hint = " Уточни: тип шахт (вентиляционные или лифтовые?), особые требования к кладке."
    elif num == "1.1.1.2":
        hint = " Уточни: что такое полнотелый влагостойкий блок 80мм (ПГП? силикатный?), где применяется."

    q = (
        f"V ZhK Muza (Mangaeya), poziciya {num}: {name_short} "
        f"(material: {mat}, tolshchina: {t}mm, ob'em: {vol} m2, surcharges: {surcharges}). "
        f"Kakaya zona primeneniya (MOP, kvartiry, shahty, tehnicheskie pomeshcheniya), "
        f"tip kladki (naruzhnaya/vnutrennyaya/peregorodka), "
        f"i est li osobye trebovaniya v PD?{hint}"
    )
    questions.append({"num": num, "question": q})

print(f"[INFO] Prepared {len(questions)} questions", flush=True)

# Ask each question
results = []
for i, item in enumerate(questions):
    print(f"\n[{i+1}/{len(questions)}] Asking for {item['num']}...", flush=True)

    # Write question to temp file
    Path(TMP_Q).write_text(item["question"], encoding="utf-8")

    try:
        env = dict(__import__("os").environ)
        env["PYTHONIOENCODING"] = "utf-8"
        proc = subprocess.run(
            [VENV_PYTHON, NB_SCRIPT,
             "--notebook-id", NB_ID,
             "--question-file", TMP_Q],
            capture_output=True,
            timeout=300,
            cwd=r"C:\Users\kuklev.d.s\clawd\skills\notebooklm\scripts",
            env=env
        )
        stdout = proc.stdout.decode("utf-8", errors="replace").strip()
        stderr = proc.stderr.decode("utf-8", errors="replace").strip()

        # Extract answer from stdout (after ===== block)
        answer = ""
        lines = stdout.split("\n")
        in_answer = False
        answer_lines = []
        for line in lines:
            if line.startswith("====="):
                in_answer = not in_answer
                continue
            if in_answer:
                answer_lines.append(line)
        if answer_lines:
            answer = "\n".join(answer_lines).strip()
        else:
            # fallback: full stdout minus debug lines
            clean = [l for l in lines if not l.startswith("[") and not l.startswith("DEBUG") and not l.startswith("Question:")]
            answer = "\n".join(clean).strip()

        print(f"  [OK] answer length: {len(answer)} chars", flush=True)
        if stderr:
            print(f"  [STDERR] {stderr[:400]}", flush=True)
        if not answer:
            print(f"  [STDOUT_RAW] {stdout[:400]}", flush=True)

    except subprocess.TimeoutExpired:
        answer = ""
        print(f"  [TIMEOUT] position {item['num']}", flush=True)
    except Exception as e:
        answer = ""
        print(f"  [ERROR] {e}", flush=True)

    results.append({
        "num": item["num"],
        "question": item["question"],
        "answer": answer
    })

    # Save incrementally after each question
    Path(OUT_FILE).write_text(
        json.dumps(results, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )
    print(f"  [SAVED] {len(results)} results so far", flush=True)

    if i < len(questions) - 1:
        print(f"  [WAIT] sleeping 8s...", flush=True)
        time.sleep(8)

print(f"\n[DONE] Saved {len(results)} answers to {OUT_FILE}", flush=True)
