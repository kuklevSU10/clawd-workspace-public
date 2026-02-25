import sys, os
sys.path.insert(0, r"C:\Users\kuklev.d.s\clawd\skills\notebooklm\scripts")
sys.stdout.reconfigure(encoding='utf-8')

from notebooklm_session import NotebookLMSession

print("[1] Открываю сессию...", flush=True)
try:
    s = NotebookLMSession(headless=False, pause_sec=10)
    print("[2] Открываю nb-004 (ЖК Муза)...", flush=True)
    s.open("nb-004")
    print("[3] Задаю тестовый вопрос...", flush=True)
    answer = s.ask("Какие разделы кладки есть в тендере? Кратко, 2-3 строки.")
    print(f"[4] ОТВЕТ: {answer[:300]}", flush=True)
    s.close()
    print("[OK] Тест завершён", flush=True)
except Exception as e:
    print(f"[ERROR] {e}", flush=True)
    import traceback; traceback.print_exc()
