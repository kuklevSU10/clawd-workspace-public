"""
Генератор нового тендера.

Использование:
  python tools/new_tender.py "название_тендера"
  python tools/new_tender.py "zhk_aurora" --sections kladka,monolit,krovlya

Создаёт структуру папок со всеми шаблонами.
"""
import argparse
import sys
from pathlib import Path
from datetime import datetime

WORKSPACE = Path(r"C:\Users\kuklev.d.s\clawd")
TENDERS_DIR = WORKSPACE / "tenders"
SHARED_DIR = TENDERS_DIR / "_shared"

DEFAULT_SECTIONS = ["kladka", "monolit", "krovlya", "fasad", "ovik", "electro"]

SECTION_NAMES = {
    "kladka":  "Кладка",
    "monolit": "Монолит",
    "krovlya": "Кровля",
    "fasad":   "Фасад",
    "ovik":    "ОВиК",
    "electro": "Электрика",
}

SECTION_SKILLS = {
    "kladka":  "skills/kladka-expert",
    "monolit": "skills/monolit-expert",
    "krovlya": "skills/krovlya-expert",
    "fasad":   "skills/fasad-expert",
    "ovik":    "skills/ovik-expert",
    "electro": "skills/electro-expert",
}

BUILTIN_PLAN_TEMPLATE = """\
# PLAN — {tender_name}

## Объект
- Название: {tender_name}
- Заказчик:
- Адрес:
- Срок подачи:

## Разделы (приоритет)
{sections_list}

## Особенности объекта
- (что отличает этот тендер от стандартного)

## Риски
- (известные проблемы: неполная ПД, нестандартные материалы, etc.)

## Решения (заполняется по ходу)
| Дата | Решение | Причина |
|------|---------|---------|

## Создан
{date}
"""

STAGES = [
    "Э0: Парсинг ВОР",
    "Э1: Контекст из ПД (NotebookLM)",
    "Э2: Обогащение позиций",
    "Э3: Расценка (AVR + поставщики)",
    "Э4: Google Sheets",
    "Э5: Финальная проверка",
    "Э6: Сдача",
]


def make_plan(tender_name: str, sections: list[str], date: str) -> str:
    """Generate PLAN.md content."""
    plan_template_path = SHARED_DIR / "PLAN_TEMPLATE.md"

    if plan_template_path.exists():
        template = plan_template_path.read_text(encoding="utf-8")
        # Replace common placeholders
        content = template.replace("[Название тендера]", tender_name)
        content = content.replace("{tender_name}", tender_name)
        content = content.replace("{date}", date)
        # If the template has the sections placeholder, fill it
        if "{sections_list}" in content:
            lines = [f"{i+1}. [ ] {SECTION_NAMES.get(s, s)} — {SECTION_SKILLS.get(s, s)} — ожидание"
                     for i, s in enumerate(sections)]
            content = content.replace("{sections_list}", "\n".join(lines))
        return content
    else:
        sections_list = "\n".join(
            f"{i+1}. [ ] {SECTION_NAMES.get(s, s)} — {SECTION_SKILLS.get(s, s)} — ожидание"
            for i, s in enumerate(sections)
        )
        return BUILTIN_PLAN_TEMPLATE.format(
            tender_name=tender_name,
            sections_list=sections_list,
            date=date,
        )


def make_progress(tender_name: str, sections: list[str]) -> str:
    """Generate PROGRESS.md content."""
    lines = [f"# PROGRESS — {tender_name}", ""]
    for sec in sections:
        sec_name = SECTION_NAMES.get(sec, sec)
        lines.append(f"## {sec_name} ({sec})")
        for stage in STAGES:
            lines.append(f"- [ ] {stage}")
        lines.append("")
    return "\n".join(lines)


def make_meta(tender_name: str) -> str:
    """Generate META.md content."""
    return f"""\
# META — {tender_name}

## Объект
- Тип: 
- Заказчик: 
- Адрес: 
- Срок подачи: 

## Проектная документация
- NotebookLM ID: 
- Основные чертежи: 

## Особенности
- (заполнить после изучения ПД)

## Риски
- (заполнить после изучения ВОР)
"""


def make_chain_memory(section: str, tender_name: str, date: str) -> str:
    """Generate CHAIN_MEMORY.md for a section."""
    sec_name = SECTION_NAMES.get(section, section)
    return f"""\
# Chain Memory — {sec_name} / {tender_name}

Начало работы: {date}
Текущий этап: 0

## Статус этапов
- [ ] Э0: Парсинг ВОР
- [ ] Э1: Контекст из ПД (NotebookLM)
- [ ] Э2: Обогащение позиций
- [ ] Э3: Расценка (AVR + поставщики)
- [ ] Э4: Google Sheets
- [ ] Э5: Финальная проверка
- [ ] Э6: Сдача

## История
(пусто)
"""


def make_decisions_log(section: str, tender_name: str) -> str:
    """Generate DECISIONS_LOG.md for a section."""
    sec_name = SECTION_NAMES.get(section, section)
    return f"""\
# Решения — {sec_name} / {tender_name}

| Дата | Решение | Причина |
|------|---------|---------|
"""


def make_work_log(section: str, tender_name: str, date: str) -> str:
    """Generate WORK_LOG.md for a section."""
    sec_name = SECTION_NAMES.get(section, section)
    return f"""\
# WORK LOG — {sec_name} / {tender_name}

Создан: {date}

## Лог работы
(пусто)
"""


def create_tender(tender_name: str, sections: list[str]) -> None:
    tender_dir = TENDERS_DIR / tender_name

    # 1. Check tender doesn't exist
    if tender_dir.exists():
        print(f"[ERROR] Тендер уже существует: {tender_dir}")
        sys.exit(1)

    date = datetime.now().strftime("%Y-%m-%d")
    files_created: list[str] = []

    # 2. Create root directory
    tender_dir.mkdir(parents=True)

    # 3. PLAN.md
    plan_path = tender_dir / "PLAN.md"
    plan_path.write_text(make_plan(tender_name, sections, date), encoding="utf-8")
    files_created.append(str(plan_path.relative_to(WORKSPACE)))

    # 4. PROGRESS.md
    progress_path = tender_dir / "PROGRESS.md"
    progress_path.write_text(make_progress(tender_name, sections), encoding="utf-8")
    files_created.append(str(progress_path.relative_to(WORKSPACE)))

    # 5. META.md
    meta_path = tender_dir / "META.md"
    meta_path.write_text(make_meta(tender_name), encoding="utf-8")
    files_created.append(str(meta_path.relative_to(WORKSPACE)))

    # 6. Section folders
    for sec in sections:
        sec_dir = tender_dir / sec
        sec_dir.mkdir()

        chain_path = sec_dir / "CHAIN_MEMORY.md"
        chain_path.write_text(make_chain_memory(sec, tender_name, date), encoding="utf-8")
        files_created.append(str(chain_path.relative_to(WORKSPACE)))

        decisions_path = sec_dir / "DECISIONS_LOG.md"
        decisions_path.write_text(make_decisions_log(sec, tender_name), encoding="utf-8")
        files_created.append(str(decisions_path.relative_to(WORKSPACE)))

        work_path = sec_dir / "WORK_LOG.md"
        work_path.write_text(make_work_log(sec, tender_name, date), encoding="utf-8")
        files_created.append(str(work_path.relative_to(WORKSPACE)))

    # 7. Summary
    print(f"\n[OK] Тендер '{tender_name}' создан!")
    print(f"  Путь: {tender_dir}")
    print(f"  Разделы: {', '.join(sections)}")
    print(f"  Файлов создано: {len(files_created)}")
    print("\nСтруктура:")
    for f in files_created:
        print(f"  {f}")


def main():
    parser = argparse.ArgumentParser(
        description="Генератор нового тендера — создаёт структуру папок со всеми шаблонами."
    )
    parser.add_argument("name", help="Имя тендера (используется как имя папки)")
    parser.add_argument(
        "--sections",
        default=None,
        help="Разделы через запятую (по умолчанию: все 6). Пример: kladka,monolit,krovlya",
    )
    args = parser.parse_args()

    tender_name = args.name.strip()
    if not tender_name:
        print("[ERROR] Имя тендера не может быть пустым.")
        sys.exit(1)

    if args.sections:
        sections = [s.strip() for s in args.sections.split(",") if s.strip()]
        unknown = [s for s in sections if s not in SECTION_NAMES]
        if unknown:
            print(f"[WARN] Неизвестные разделы: {unknown}. Они будут добавлены без имени.")
    else:
        sections = DEFAULT_SECTIONS

    create_tender(tender_name, sections)


if __name__ == "__main__":
    main()
