"""
Report Generator - генерация отчётов валидации
"""
import json
from pathlib import Path
from typing import List, Dict
from datetime import datetime

from config import REPORTS_DIR, STATUS_COLORS
from validator import ValidationResult, ValidationStatus
from utils import setup_logger

logger = setup_logger("report_generator")

def generate_markdown_report(
    results: List[ValidationResult],
    statistics: Dict,
    customer_questions: List[str],
    project_name: str = "Проект"
) -> str:
    """Генерирует отчёт в формате Markdown"""
    
    report = f"""# ОТЧЁТ ПРОВЕРКИ ВОР
## {project_name}
**Дата:** {datetime.now().strftime('%Y-%m-%d %H:%M')}

---

## 📊 СТАТИСТИКА

| Показатель | Количество | % |
|------------|------------|---|
| Всего позиций | {statistics['total']} | 100% |
| 🟢 Подтверждено | {statistics['green']} | {statistics['green_pct']:.1f}% |
| 🟡 Требует уточнения | {statistics['yellow']} | {statistics['yellow_pct']:.1f}% |
| 🔴 Нет в документации | {statistics['red']} | {statistics['red_pct']:.1f}% |

---

## ❓ ВОПРОСЫ ЗАКАЗЧИКУ ({len(customer_questions)})

"""
    
    if customer_questions:
        for i, q in enumerate(customer_questions, 1):
            report += f"{i}. {q}\n\n"
    else:
        report += "*Вопросов нет — все позиции соответствуют документации.*\n\n"
    
    report += """---

## 📋 ДЕТАЛЬНЫЕ РЕЗУЛЬТАТЫ

"""
    
    # Группируем по статусу
    by_status = {
        ValidationStatus.RED: [],
        ValidationStatus.YELLOW: [],
        ValidationStatus.GREEN: [],
    }
    
    for r in results:
        if r.status in by_status:
            by_status[r.status].append(r)
    
    # Сначала красные (проблемные)
    if by_status[ValidationStatus.RED]:
        report += "### 🔴 НЕТ В ДОКУМЕНТАЦИИ\n\n"
        for r in by_status[ValidationStatus.RED]:
            report += f"- **[{r.position.num}]** {r.position.name}\n"
            report += f"  - Объём в ВОР: {r.position.volume} {r.position.unit}\n"
            if r.notes:
                report += f"  - Примечание: {r.notes}\n"
            report += "\n"
    
    # Жёлтые (требуют уточнения)
    if by_status[ValidationStatus.YELLOW]:
        report += "### 🟡 ТРЕБУЕТ УТОЧНЕНИЯ\n\n"
        for r in by_status[ValidationStatus.YELLOW]:
            report += f"- **[{r.position.num}]** {r.position.name}\n"
            report += f"  - Объём в ВОР: {r.position.volume} {r.position.unit}\n"
            if r.doc_volume:
                report += f"  - Объём в документации: {r.doc_volume}\n"
            if r.volume_diff_percent:
                report += f"  - Разница: {r.volume_diff_percent:+.1f}%\n"
            if r.notes:
                report += f"  - Примечание: {r.notes}\n"
            report += "\n"
    
    # Зелёные (всё ок)
    if by_status[ValidationStatus.GREEN]:
        report += f"### 🟢 ПОДТВЕРЖДЕНО ({len(by_status[ValidationStatus.GREEN])} позиций)\n\n"
        report += "<details><summary>Показать все</summary>\n\n"
        for r in by_status[ValidationStatus.GREEN]:
            report += f"- [{r.position.num}] {r.position.name[:60]}...\n"
        report += "\n</details>\n"
    
    return report

def save_markdown_report(
    results: List[ValidationResult],
    statistics: Dict,
    customer_questions: List[str],
    project_name: str = "Проект",
    filename: str = None
) -> Path:
    """Сохраняет отчёт в Markdown файл"""
    
    if not filename:
        filename = f"validation_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
    
    output_path = REPORTS_DIR / filename
    
    report = generate_markdown_report(results, statistics, customer_questions, project_name)
    
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(report)
    
    logger.info(f"Markdown report saved to {output_path}")
    return output_path

def generate_customer_letter(
    questions: List[str],
    project_name: str = "Проект"
) -> str:
    """Генерирует письмо заказчику с вопросами"""
    
    letter = f"""Уважаемые коллеги,

При проверке Ведомости объёмов работ по проекту "{project_name}" выявлены позиции, требующие уточнения.

Просим предоставить разъяснения по следующим вопросам:

"""
    
    for i, q in enumerate(questions, 1):
        letter += f"{i}. {q}\n\n"
    
    letter += """---

Просим направить ответы в письменной форме.

С уважением,
Тендерный отдел СУ-10
"""
    
    return letter

# ============== MAIN ==============

if __name__ == "__main__":
    # Тест генератора отчётов
    print("=== Report Generator Test ===")
    
    # Загружаем последний отчёт
    reports = list(REPORTS_DIR.glob("validation_report_*.json"))
    
    if not reports:
        print("No reports found. Run validator.py first.")
        exit(1)
    
    latest_report = max(reports, key=lambda p: p.stat().st_mtime)
    print(f"Loading: {latest_report.name}")
    
    with open(latest_report, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    # Генерируем Markdown
    from validator import ValidationResult, ValidationStatus
    from vor_parser import VORPosition
    
    results = []
    for r in data["results"]:
        pos = VORPosition(**r["position"])
        results.append(ValidationResult(
            position=pos,
            status=ValidationStatus(r["status"]),
            doc_exists=r["doc_exists"],
            doc_volume=r["doc_volume"],
            volume_diff_percent=r["volume_diff_percent"],
            doc_reference=r["doc_reference"],
            notes=r["notes"],
            question_for_customer=r["question_for_customer"]
        ))
    
    md_path = save_markdown_report(
        results,
        data["statistics"],
        data["customer_questions"],
        project_name="Тестовый проект"
    )
    
    print(f"Markdown report: {md_path}")
    
    # Генерируем письмо
    if data["customer_questions"]:
        letter = generate_customer_letter(data["customer_questions"], "Тестовый проект")
        print("\n=== Customer Letter ===")
        print(letter[:500] + "...")
