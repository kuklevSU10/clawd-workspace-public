# -*- coding: utf-8 -*-
"""
VOR Validator Commands - CLI команды для работы с тендерами
"""
import argparse
import json
from pathlib import Path
from datetime import datetime
from typing import Optional

from utils import setup_logger
from config import CACHE_DIR, REPORTS_DIR
from vor_parser import parse_vor_positions, save_to_json, load_from_json
from validator import VORValidator
from section_agent import AgentCoordinator
from report_generator import save_markdown_report

logger = setup_logger("commands")


def cmd_new_tender(args):
    """
    Команда: Новый тендер
    1. Получить ссылку на ВОР
    2. Определить/создать блокнот NotebookLM
    3. Запустить валидацию
    4. Сформировать вопросы заказчику
    """
    print(f"=" * 60)
    print(f"НОВЫЙ ТЕНДЕР: {args.name}")
    print(f"=" * 60)
    
    tender_id = args.name.lower().replace(" ", "-")
    tender_dir = CACHE_DIR / tender_id
    tender_dir.mkdir(exist_ok=True)
    
    # 1. Загрузка ВОР
    print(f"\n[1/4] Загрузка ВОР...")
    if args.vor_url:
        # TODO: Парсинг из URL
        print(f"  URL: {args.vor_url}")
        positions = []
    elif args.cached:
        positions = load_from_json()
        print(f"  Из кэша: {len(positions)} позиций")
    else:
        positions = parse_vor_positions()
        save_to_json(positions, tender_dir / "vor_positions.json")
        print(f"  Загружено: {len(positions)} позиций")
    
    if not positions:
        print("  ОШИБКА: Нет позиций!")
        return 1
    
    # 2. NotebookLM
    print(f"\n[2/4] NotebookLM блокнот...")
    notebook_id = args.notebook or "nb-004"
    print(f"  Блокнот: {notebook_id}")
    
    # 3. Валидация
    print(f"\n[3/4] Валидация позиций...")
    validator = VORValidator(notebook_id=notebook_id)
    
    if args.limit:
        positions = positions[:args.limit]
    
    results = validator.validate_all(positions)
    stats = validator.get_statistics()
    
    print(f"  Всего: {stats['total']}")
    print(f"  Подтверждено: {stats['green']} ({stats['green_pct']:.1f}%)")
    print(f"  Требует уточнения: {stats['yellow']} ({stats['yellow_pct']:.1f}%)")
    print(f"  Нет в документации: {stats['red']} ({stats['red_pct']:.1f}%)")
    
    # 4. Отчёт
    print(f"\n[4/4] Формирование отчёта...")
    questions = validator.get_customer_questions()
    
    # Сохраняем отчёт
    report_path = REPORTS_DIR / f"{tender_id}_report_{datetime.now().strftime('%Y%m%d')}.md"
    save_markdown_report(results, stats, questions, args.name, report_path)
    print(f"  Отчёт: {report_path}")
    
    # Сохраняем состояние тендера
    tender_state = {
        "tender_id": tender_id,
        "name": args.name,
        "notebook_id": notebook_id,
        "created_at": datetime.now().isoformat(),
        "status": "validated",
        "stats": stats,
        "questions_count": len(questions)
    }
    
    with open(tender_dir / "state.json", 'w', encoding='utf-8') as f:
        json.dump(tender_state, f, ensure_ascii=False, indent=2)
    
    print(f"\n{'=' * 60}")
    print(f"ТЕНДЕР СОЗДАН: {tender_id}")
    print(f"Вопросов заказчику: {len(questions)}")
    print(f"{'=' * 60}")
    
    return 0


def cmd_price_tender(args):
    """
    Команда: Расценить тендер
    Использует агентов разделов для расценки
    """
    tender_id = args.tender_id
    tender_dir = CACHE_DIR / tender_id
    
    if not tender_dir.exists():
        print(f"Тендер не найден: {tender_id}")
        return 1
    
    print(f"=" * 60)
    print(f"РАСЦЕНКА ТЕНДЕРА: {tender_id}")
    print(f"=" * 60)
    
    # Загружаем позиции
    vor_file = tender_dir / "vor_positions.json"
    if vor_file.exists():
        positions = load_from_json(vor_file)
    else:
        positions = load_from_json()
    
    # Загружаем состояние
    state_file = tender_dir / "state.json"
    if state_file.exists():
        with open(state_file, 'r', encoding='utf-8') as f:
            state = json.load(f)
        notebook_id = state.get("notebook_id", "nb-004")
    else:
        notebook_id = "nb-004"
    
    # Создаём координатора
    coordinator = AgentCoordinator(tender_id, notebook_id)
    
    if args.limit:
        positions = positions[:args.limit]
    
    # Обрабатываем
    results = coordinator.process_all(positions)
    
    # Сохраняем результаты
    results_file = tender_dir / f"pricing_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(results_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2, default=str)
    
    print(f"\nРезультаты: {results_file}")
    print(f"Сумма: {results['total_sum']:.2f}")
    print(f"Вопросов: {len(results['total_questions'])}")
    
    return 0


def cmd_list_tenders(args):
    """Список тендеров"""
    print("ТЕНДЕРЫ:")
    print("-" * 40)
    
    for tender_dir in CACHE_DIR.iterdir():
        if tender_dir.is_dir():
            state_file = tender_dir / "state.json"
            if state_file.exists():
                with open(state_file, 'r', encoding='utf-8') as f:
                    state = json.load(f)
                print(f"  {state['tender_id']}: {state['name']} [{state['status']}]")
            else:
                print(f"  {tender_dir.name}: (без состояния)")
    
    return 0


def main():
    parser = argparse.ArgumentParser(description="VOR Validator Commands")
    subparsers = parser.add_subparsers(dest="command", help="Команды")
    
    # new-tender
    new_parser = subparsers.add_parser("new-tender", help="Создать новый тендер")
    new_parser.add_argument("--name", "-n", required=True, help="Название тендера")
    new_parser.add_argument("--vor-url", help="URL таблицы ВОР")
    new_parser.add_argument("--notebook", help="ID блокнота NotebookLM")
    new_parser.add_argument("--limit", "-l", type=int, help="Лимит позиций")
    new_parser.add_argument("--cached", "-c", action="store_true", help="Использовать кэш")
    new_parser.set_defaults(func=cmd_new_tender)
    
    # price-tender
    price_parser = subparsers.add_parser("price-tender", help="Расценить тендер")
    price_parser.add_argument("tender_id", help="ID тендера")
    price_parser.add_argument("--limit", "-l", type=int, help="Лимит позиций")
    price_parser.set_defaults(func=cmd_price_tender)
    
    # list
    list_parser = subparsers.add_parser("list", help="Список тендеров")
    list_parser.set_defaults(func=cmd_list_tenders)
    
    args = parser.parse_args()
    
    if args.command:
        return args.func(args)
    else:
        parser.print_help()
        return 0


if __name__ == "__main__":
    exit(main())
