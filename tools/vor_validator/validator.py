"""
VOR Validator - проверка позиций через NotebookLM
"""
import json
import re
from pathlib import Path
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, asdict
from datetime import datetime
from enum import Enum

from config import (
    NOTEBOOKLM_BATCH_SIZE, VOLUME_TOLERANCE_PERCENT,
    CACHE_DIR, REPORTS_DIR
)
from utils import setup_logger, NotebookLMClient
from vor_parser import VORPosition, load_from_json, group_by_section

logger = setup_logger("validator")

class ValidationStatus(Enum):
    GREEN = "green"    # Есть в документации, объёмы ±10%
    YELLOW = "yellow"  # Есть, но объёмы отличаются
    RED = "red"        # Нет в документации
    BLUE = "blue"      # Пропущено заказчиком (дополнить)

@dataclass
class ValidationResult:
    """Результат валидации позиции"""
    position: VORPosition
    status: ValidationStatus
    doc_exists: bool
    doc_volume: Optional[float]
    volume_diff_percent: Optional[float]
    doc_reference: str
    notes: str
    question_for_customer: Optional[str]

class VORValidator:
    """Валидатор ВОР через NotebookLM"""
    
    def __init__(self, notebook_id: str):
        self.notebook_id = notebook_id
        self.client = NotebookLMClient()
        self.results: List[ValidationResult] = []
        self.missing_works: List[Dict] = []  # Работы из документации, которых нет в ВОР
    
    def validate_batch(self, positions: List[VORPosition]) -> List[ValidationResult]:
        """Валидирует batch позиций одним запросом"""
        
        # Формируем вопрос
        positions_text = "\n".join([
            f"{i+1}. [{p.num}] {p.name} — {p.volume} {p.unit}"
            for i, p in enumerate(positions)
        ])
        
        # Упрощённый вопрос для надёжности
        if len(positions) == 1:
            p = positions[0]
            question = f"""Есть ли в документации проекта работа: "{p.name}"?
Единица: {p.unit}, Объём заказчика: {p.volume}

Ответь кратко:
- ЕСТЬ (объём в документации, где указано)
- НЕТ (такой работы нет)
- ПОХОЖЕ (есть похожая работа, какая именно)"""
        else:
            question = f"""Проверь позиции по документации:
{positions_text}

Для каждой кратко: ЕСТЬ/НЕТ/ПОХОЖЕ и объём если есть."""

        # Запрашиваем NotebookLM
        answer = self.client.ask(self.notebook_id, question)
        
        if not answer:
            logger.error("No answer from NotebookLM")
            return [self._create_error_result(p) for p in positions]
        
        # Парсим ответ
        return self._parse_batch_answer(positions, answer)
    
    def _parse_batch_answer(self, positions: List[VORPosition], answer: str) -> List[ValidationResult]:
        """Парсит ответ NotebookLM для batch запроса"""
        results = []
        lines = answer.split('\n')
        
        for i, pos in enumerate(positions):
            result = self._find_result_for_position(i + 1, lines, pos)
            results.append(result)
        
        return results
    
    def _find_result_for_position(self, num: int, lines: List[str], pos: VORPosition) -> ValidationResult:
        """Ищет результат для конкретной позиции в ответе"""
        
        for line in lines:
            line_stripped = line.strip()
            
            # Ищем строку начинающуюся с номера (batch > 1)
            if line_stripped.startswith(f"{num}."):
                return self._parse_result_line(line, pos)
            
            # Для batch=1: ищем строку с ЕСТЬ/НЕТ/ПОХОЖЕ без номера
            if num == 1 and (
                line_stripped.upper().startswith("ЕСТЬ") or
                line_stripped.upper().startswith("НЕТ") or
                line_stripped.upper().startswith("ПОХОЖЕ") or
                line_stripped.upper().startswith("ЧАСТИЧНО")
            ):
                return self._parse_result_line(line, pos)
        
        # Не нашли — возвращаем ошибку
        return self._create_error_result(pos)
    
    def _parse_result_line(self, line: str, pos: VORPosition) -> ValidationResult:
        """Парсит строку результата"""
        
        # Паттерн: "1. ЕСТЬ | 500 м² | Комментарий" или "ЕСТЬ | 500 м² | Комментарий"
        parts = line.split('|')
        
        if len(parts) >= 2:
            status_part = parts[0].strip().upper()
            # Убираем номер если есть (например "1. ЕСТЬ" -> "ЕСТЬ")
            status_part = re.sub(r'^\d+\.\s*', '', status_part)
            volume_part = parts[1].strip() if len(parts) > 1 else "-"
            comment = parts[2].strip() if len(parts) > 2 else ""
            
            # Определяем статус
            if "ЕСТЬ" in status_part:
                doc_exists = True
                doc_volume = self._parse_volume(volume_part)
                status = self._determine_status(pos.volume, doc_volume)
            elif "ЧАСТИЧНО" in status_part or "ПОХОЖЕ" in status_part:
                doc_exists = True
                doc_volume = self._parse_volume(volume_part)
                status = ValidationStatus.YELLOW
            elif "НЕТ" in status_part:
                doc_exists = False
                doc_volume = None
                status = ValidationStatus.RED
            else:
                doc_exists = False
                doc_volume = None
                status = ValidationStatus.YELLOW
            
            # Рассчитываем разницу объёмов
            volume_diff = None
            if doc_volume and pos.volume:
                volume_diff = ((pos.volume - doc_volume) / doc_volume) * 100
            
            # Формируем вопрос заказчику если нужно
            question = self._generate_customer_question(pos, status, doc_volume, volume_diff)
            
            return ValidationResult(
                position=pos,
                status=status,
                doc_exists=doc_exists,
                doc_volume=doc_volume,
                volume_diff_percent=volume_diff,
                doc_reference=comment,
                notes=comment,
                question_for_customer=question
            )
        
        return self._create_error_result(pos)
    
    def _parse_volume(self, text: str) -> Optional[float]:
        """Извлекает число из текста объёма"""
        match = re.search(r'[\d\s,\.]+', text)
        if match:
            try:
                return float(match.group().replace(",", ".").replace(" ", ""))
            except:
                pass
        return None
    
    def _determine_status(self, vor_volume: float, doc_volume: Optional[float]) -> ValidationStatus:
        """Определяет статус по разнице объёмов"""
        if doc_volume is None:
            return ValidationStatus.YELLOW
        
        if vor_volume == 0 or doc_volume == 0:
            return ValidationStatus.YELLOW
        
        diff_percent = abs((vor_volume - doc_volume) / doc_volume) * 100
        
        if diff_percent <= VOLUME_TOLERANCE_PERCENT:
            return ValidationStatus.GREEN
        else:
            return ValidationStatus.YELLOW
    
    def _generate_customer_question(
        self, pos: VORPosition, status: ValidationStatus,
        doc_volume: Optional[float], volume_diff: Optional[float]
    ) -> Optional[str]:
        """Генерирует вопрос заказчику"""
        
        if status == ValidationStatus.GREEN:
            return None
        
        if status == ValidationStatus.RED:
            return f"Позиция [{pos.num}] '{pos.name}' отсутствует в проектной документации. Уточните источник требования."
        
        if status == ValidationStatus.YELLOW and volume_diff:
            if volume_diff > 0:
                return f"Позиция [{pos.num}] '{pos.name}': в ВОР указано {pos.volume} {pos.unit}, в документации {doc_volume} {pos.unit} (разница +{volume_diff:.0f}%). Уточните объём."
            else:
                return f"Позиция [{pos.num}] '{pos.name}': в ВОР указано {pos.volume} {pos.unit}, в документации {doc_volume} {pos.unit} (разница {volume_diff:.0f}%). Уточните объём."
        
        return f"Позиция [{pos.num}] '{pos.name}' требует уточнения."
    
    def _create_error_result(self, pos: VORPosition) -> ValidationResult:
        """Создаёт результат при ошибке парсинга"""
        return ValidationResult(
            position=pos,
            status=ValidationStatus.YELLOW,
            doc_exists=False,
            doc_volume=None,
            volume_diff_percent=None,
            doc_reference="",
            notes="Не удалось проверить",
            question_for_customer=f"Проверьте позицию [{pos.num}] '{pos.name}' вручную."
        )
    
    def find_missing_works(self, section: str) -> List[Dict]:
        """Ищет работы в документации, которых нет в ВОР"""
        
        question = f"""Перечисли ВСЕ работы из документации проекта по разделу "{section}".

Формат ответа — список:
1. Название работы | Объём | Единица измерения | Где указано
2. ...

Перечисли только конкретные работы с объёмами, не общие описания."""

        answer = self.client.ask(self.notebook_id, question)
        
        if not answer:
            return []
        
        # Парсим список работ
        works = []
        for line in answer.split('\n'):
            if '|' in line and re.match(r'^\d+\.', line.strip()):
                parts = [p.strip() for p in line.split('|')]
                if len(parts) >= 3:
                    works.append({
                        "name": parts[0].split('.', 1)[-1].strip(),
                        "volume": parts[1] if len(parts) > 1 else "",
                        "unit": parts[2] if len(parts) > 2 else "",
                        "reference": parts[3] if len(parts) > 3 else ""
                    })
        
        return works
    
    def validate_all(self, positions: List[VORPosition]) -> List[ValidationResult]:
        """Валидирует все позиции с batch обработкой"""
        
        all_results = []
        total = len(positions)
        
        for i in range(0, total, NOTEBOOKLM_BATCH_SIZE):
            batch = positions[i:i + NOTEBOOKLM_BATCH_SIZE]
            logger.info(f"Processing batch {i//NOTEBOOKLM_BATCH_SIZE + 1}/{(total + NOTEBOOKLM_BATCH_SIZE - 1)//NOTEBOOKLM_BATCH_SIZE}")
            
            results = self.validate_batch(batch)
            all_results.extend(results)
        
        self.results = all_results
        return all_results
    
    def get_statistics(self) -> Dict[str, Any]:
        """Возвращает статистику валидации"""
        if not self.results:
            return {}
        
        stats = {
            "total": len(self.results),
            "green": sum(1 for r in self.results if r.status == ValidationStatus.GREEN),
            "yellow": sum(1 for r in self.results if r.status == ValidationStatus.YELLOW),
            "red": sum(1 for r in self.results if r.status == ValidationStatus.RED),
            "blue": sum(1 for r in self.results if r.status == ValidationStatus.BLUE),
        }
        
        stats["green_pct"] = stats["green"] / stats["total"] * 100
        stats["yellow_pct"] = stats["yellow"] / stats["total"] * 100
        stats["red_pct"] = stats["red"] / stats["total"] * 100
        
        return stats
    
    def get_customer_questions(self) -> List[str]:
        """Возвращает список вопросов заказчику"""
        questions = []
        for r in self.results:
            if r.question_for_customer:
                questions.append(r.question_for_customer)
        return questions
    
    def save_report(self, filename: str = None) -> Path:
        """Сохраняет отчёт в JSON"""
        if not filename:
            filename = f"validation_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        output_path = REPORTS_DIR / filename
        
        report = {
            "generated_at": datetime.now().isoformat(),
            "notebook_id": self.notebook_id,
            "statistics": self.get_statistics(),
            "customer_questions": self.get_customer_questions(),
            "results": [
                {
                    "position": asdict(r.position),
                    "status": r.status.value,
                    "doc_exists": r.doc_exists,
                    "doc_volume": r.doc_volume,
                    "volume_diff_percent": r.volume_diff_percent,
                    "doc_reference": r.doc_reference,
                    "notes": r.notes,
                    "question_for_customer": r.question_for_customer
                }
                for r in self.results
            ]
        }
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        
        logger.info(f"Report saved to {output_path}")
        return output_path


# ============== MAIN ==============

if __name__ == "__main__":
    # Тест валидатора на небольшом наборе
    print("=== VOR Validator Test ===")
    
    # Загружаем позиции
    try:
        positions = load_from_json()
        print(f"Loaded {len(positions)} positions")
    except:
        print("No cached positions. Run vor_parser.py first.")
        exit(1)
    
    # Берём первые 5 для теста
    test_positions = positions[:5]
    
    # Создаём валидатор (используем ЖК Сокольники)
    validator = VORValidator(notebook_id="nb-003")
    
    # Валидируем
    results = validator.validate_all(test_positions)
    
    # Выводим результаты
    print("\n=== Results ===")
    for r in results:
        status_emoji = {"green": "🟢", "yellow": "🟡", "red": "🔴", "blue": "🔵"}
        print(f"{status_emoji.get(r.status.value, '⚪')} [{r.position.num}] {r.position.name[:40]}...")
        if r.question_for_customer:
            print(f"   ❓ {r.question_for_customer[:60]}...")
    
    # Статистика
    stats = validator.get_statistics()
    print(f"\n=== Statistics ===")
    print(f"Total: {stats['total']}")
    print(f"🟢 Green: {stats['green']} ({stats['green_pct']:.1f}%)")
    print(f"🟡 Yellow: {stats['yellow']} ({stats['yellow_pct']:.1f}%)")
    print(f"🔴 Red: {stats['red']} ({stats['red_pct']:.1f}%)")
    
    # Сохраняем отчёт
    validator.save_report()
