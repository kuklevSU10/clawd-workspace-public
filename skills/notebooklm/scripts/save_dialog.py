# -*- coding: utf-8 -*-
"""
Сохраняет диалог с NotebookLM в память тендера по разделу.

Структура файлов:
  skills/notebooklm/data/tender_contexts/{notebook_id}/{section}.md

Использование:
    from save_dialog import save_section_dialog
    save_section_dialog(
        notebook_id="nb-003",
        section="Монолит",
        results=[{"question": "...", "answer": "...", "ok": True}]
    )
"""

import json
from pathlib import Path
from datetime import datetime
from typing import List, Dict

CONTEXTS_DIR = Path(__file__).parent.parent / "data" / "tender_contexts"


def save_section_dialog(
    notebook_id: str,
    section: str,
    results: List[Dict],
    notebook_name: str = None,
    overwrite: bool = False,
) -> Path:
    """
    Сохраняет Q&A диалог по разделу в Markdown файл.

    Args:
        notebook_id: ID ноутбука (nb-003, ...)
        section: Название раздела (Монолит, Кладка, МОП, ...)
        results: Список {"question": ..., "answer": ..., "ok": bool}
        notebook_name: Название проекта (для заголовка)
        overwrite: Перезаписать файл если существует

    Returns:
        Path к сохранённому файлу
    """
    CONTEXTS_DIR.mkdir(parents=True, exist_ok=True)
    nb_dir = CONTEXTS_DIR / notebook_id
    nb_dir.mkdir(exist_ok=True)

    # Имя файла: section без пробелов
    safe_section = section.replace(" ", "_").replace("/", "-")
    filepath = nb_dir / f"{safe_section}.md"

    # Если файл существует — дополняем, не перезаписываем (если не overwrite)
    mode = "w" if (overwrite or not filepath.exists()) else "a"
    prefix = "" if mode == "w" else "\n\n---\n\n"

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    project = notebook_name or notebook_id

    lines = []
    if mode == "w":
        lines.append(f"# {project} — {section}")
        lines.append(f"*Обновлено: {timestamp}*")
        lines.append("")

    lines.append(f"{prefix}## Сессия {timestamp}")
    lines.append("")

    ok_count = sum(1 for r in results if r.get("ok"))
    lines.append(f"*Вопросов: {len(results)}, получено ответов: {ok_count}*")
    lines.append("")

    for i, r in enumerate(results, 1):
        lines.append(f"### Q{i}: {r['question']}")
        lines.append("")
        if r.get("answer"):
            # Убираем follow-up reminder если есть
            answer = r["answer"]
            cutoff = answer.find("EXTREMELY IMPORTANT")
            if cutoff > 0:
                answer = answer[:cutoff].strip()
            lines.append(answer)
        else:
            lines.append("*Ответ не получен*")
        lines.append("")

    content = "\n".join(lines)

    with open(filepath, mode, encoding="utf-8") as f:
        f.write(content)

    print(f"[Save] Saved {ok_count}/{len(results)} answers → {filepath}", flush=True)
    return filepath


def load_section_context(notebook_id: str, section: str) -> str:
    """
    Читает сохранённый контекст раздела.

    Returns:
        Текст файла или пустая строка если не найдено
    """
    safe_section = section.replace(" ", "_").replace("/", "-")
    filepath = CONTEXTS_DIR / notebook_id / f"{safe_section}.md"

    if filepath.exists():
        return filepath.read_text(encoding="utf-8")
    return ""


def list_saved_contexts(notebook_id: str) -> List[str]:
    """Возвращает список сохранённых разделов для ноутбука."""
    nb_dir = CONTEXTS_DIR / notebook_id
    if not nb_dir.exists():
        return []
    return [f.stem.replace("_", " ") for f in nb_dir.glob("*.md")]
