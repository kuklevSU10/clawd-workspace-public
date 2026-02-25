"""
VOR Validator - Main Entry Point
Запуск полной валидации ВОР через NotebookLM
"""
import sys
import argparse
from datetime import datetime

from config import NOTEBOOKLM_BATCH_SIZE
from utils import setup_logger
from vor_parser import parse_vor_positions, save_to_json, load_from_json, group_by_section
from validator import VORValidator
from report_generator import save_markdown_report, generate_customer_letter

logger = setup_logger("run_validation")

def main():
    parser = argparse.ArgumentParser(description="VOR Validator - проверка ВОР через NotebookLM")
    
    parser.add_argument("--notebook", "-n", required=True, help="ID блокнота NotebookLM (nb-001, nb-002, ...)")
    parser.add_argument("--project", "-p", default="Проект", help="Название проекта для отчёта")
    parser.add_argument("--sheet", "-s", default=None, help="Название листа Google Sheets (по умолчанию из config)")
    parser.add_argument("--limit", "-l", type=int, default=None, help="Ограничить количество позиций (для теста)")
    parser.add_argument("--cached", "-c", action="store_true", help="Использовать закэшированные позиции")
    parser.add_argument("--section", default=None, help="Проверить только конкретный раздел")
    parser.add_argument("--find-missing", "-m", action="store_true", help="Искать пропущенные работы (🔵 СИНИЙ)")
    
    args = parser.parse_args()
    
    print("=" * 60)
    print("VOR VALIDATOR")
    print(f"Проект: {args.project}")
    print(f"Блокнот: {args.notebook}")
    print(f"Время: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)
    
    # 1. Загружаем позиции ВОР
    print("\n[1/4] Загрузка позиций ВОР...")
    
    if args.cached:
        try:
            positions = load_from_json()
            print(f"  Загружено из кэша: {len(positions)} позиций")
        except:
            print("  Кэш не найден, читаем из Google Sheets...")
            positions = parse_vor_positions(sheet_name=args.sheet)
            save_to_json(positions)
    else:
        positions = parse_vor_positions(sheet_name=args.sheet)
        save_to_json(positions)
        print(f"  Загружено: {len(positions)} позиций")
    
    # Фильтруем по разделу если указан
    if args.section:
        sections = group_by_section(positions)
        if args.section in sections:
            positions = sections[args.section]
            print(f"  Фильтр по разделу '{args.section}': {len(positions)} позиций")
        else:
            print(f"  Раздел '{args.section}' не найден!")
            print(f"  Доступные разделы: {list(sections.keys())}")
            return
    
    # Ограничиваем для теста
    if args.limit:
        positions = positions[:args.limit]
        print(f"  Ограничено до: {len(positions)} позиций")
    
    # Проверка на пустые данные
    if not positions:
        print("\n❌ ОШИБКА: Нет позиций для валидации!")
        print("   Проверьте:")
        print("   - Правильность SPREADSHEET_ID в config.py")
        print("   - Название листа (--sheet)")
        print("   - Структуру таблицы (колонка F должна содержать 'Заказчик')")
        return
    
    # 2. Валидация через NotebookLM
    print(f"\n[2/4] Валидация через NotebookLM...")
    print(f"  Batch size: {NOTEBOOKLM_BATCH_SIZE}")
    print(f"  Всего batches: {(len(positions) + NOTEBOOKLM_BATCH_SIZE - 1) // NOTEBOOKLM_BATCH_SIZE}")
    
    validator = VORValidator(notebook_id=args.notebook)
    results = validator.validate_all(positions)
    
    # 2.5. Поиск пропущенных работ (🔵 СИНИЙ) - опционально
    if args.find_missing:
        print(f"\n[2.5/4] Поиск пропущенных работ...")
        sections = group_by_section(positions)
        all_missing = []
        
        for section_name in list(sections.keys())[:3]:  # Лимит 3 раздела
            print(f"  Проверяю раздел: {section_name[:40]}...")
            missing = validator.find_missing_works(section_name)
            
            # Проверяем есть ли в ВОР
            vor_names = {p.name.lower() for p in positions}
            for work in missing:
                if work['name'].lower() not in vor_names:
                    work['status'] = 'blue'
                    work['section'] = section_name
                    all_missing.append(work)
        
        validator.missing_works = all_missing
        if all_missing:
            print(f"  🔵 Найдено пропущенных работ: {len(all_missing)}")
    
    # 3. Статистика
    print(f"\n[3/4] Результаты валидации...")
    stats = validator.get_statistics()
    
    blue_count = len(validator.missing_works) if hasattr(validator, 'missing_works') else 0
    
    print(f"""
  STATISTIKA:
  -----------------------------
  Vsego pozicij:        {stats['total']}
  [GREEN] Podtverzhdeno:       {stats['green']} ({stats['green_pct']:.1f}%)
  [YELLOW] Trebuet utochnenija:  {stats['yellow']} ({stats['yellow_pct']:.1f}%)
  [RED] Net v dokumentacii: {stats['red']} ({stats['red_pct']:.1f}%)
  [BLUE] Propushcheno:       {blue_count}
""")
    
    # 4. Генерация отчётов
    print(f"\n[4/4] Генерация отчётов...")
    
    questions = validator.get_customer_questions()
    
    # JSON отчёт
    json_path = validator.save_report()
    print(f"  JSON: {json_path}")
    
    # Markdown отчёт
    md_path = save_markdown_report(results, stats, questions, args.project)
    print(f"  Markdown: {md_path}")
    
    # Вопросы заказчику
    if questions:
        print(f"\n  ❓ ВОПРОСЫ ЗАКАЗЧИКУ ({len(questions)}):")
        for i, q in enumerate(questions[:5], 1):
            print(f"     {i}. {q[:70]}...")
        if len(questions) > 5:
            print(f"     ... и ещё {len(questions) - 5} вопросов")
    
    print("\n" + "=" * 60)
    print("ВАЛИДАЦИЯ ЗАВЕРШЕНА")
    print("=" * 60)

if __name__ == "__main__":
    main()
