# -*- coding: utf-8 -*-
"""
VOR Validator Metrics - метрики качества
"""
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List
from dataclasses import dataclass, asdict

from utils import setup_logger
from config import CACHE_DIR, REPORTS_DIR

logger = setup_logger("metrics")

METRICS_FILE = CACHE_DIR / "metrics.json"


@dataclass
class TenderMetrics:
    """Метрики одного тендера"""
    tender_id: str
    timestamp: str
    
    # Валидация
    total_positions: int
    green_count: int
    yellow_count: int
    red_count: int
    blue_count: int
    
    # Расценка
    priced_count: int
    not_found_count: int
    total_sum: float
    
    # Качество
    match_rate: float           # % успешных матчей
    customer_questions: int     # Количество вопросов заказчику
    processing_time_sec: float  # Время обработки
    
    # После проверки (заполняется позже)
    accuracy: float = 0.0       # Точность после ручной проверки
    corrections: int = 0        # Количество исправлений


class MetricsCollector:
    """Сборщик и хранитель метрик"""
    
    def __init__(self):
        self.data: Dict[str, List[TenderMetrics]] = {}
        self._load()
    
    def _load(self):
        """Загружает метрики из файла"""
        if METRICS_FILE.exists():
            try:
                with open(METRICS_FILE, 'r', encoding='utf-8') as f:
                    raw = json.load(f)
                    for tender_id, metrics_list in raw.items():
                        self.data[tender_id] = [
                            TenderMetrics(**m) for m in metrics_list
                        ]
            except Exception as e:
                logger.error(f"Failed to load metrics: {e}")
                self.data = {}
    
    def _save(self):
        """Сохраняет метрики в файл"""
        raw = {}
        for tender_id, metrics_list in self.data.items():
            raw[tender_id] = [asdict(m) for m in metrics_list]
        
        with open(METRICS_FILE, 'w', encoding='utf-8') as f:
            json.dump(raw, f, ensure_ascii=False, indent=2)
    
    def record(self, metrics: TenderMetrics):
        """Записывает метрики тендера"""
        if metrics.tender_id not in self.data:
            self.data[metrics.tender_id] = []
        
        self.data[metrics.tender_id].append(metrics)
        self._save()
        
        logger.info(f"Recorded metrics for {metrics.tender_id}")
    
    def get_latest(self, tender_id: str) -> TenderMetrics:
        """Получает последние метрики тендера"""
        if tender_id in self.data and self.data[tender_id]:
            return self.data[tender_id][-1]
        return None
    
    def get_summary(self) -> Dict[str, Any]:
        """Общая статистика по всем тендерам"""
        if not self.data:
            return {"error": "No data"}
        
        all_metrics = []
        for metrics_list in self.data.values():
            all_metrics.extend(metrics_list)
        
        if not all_metrics:
            return {"error": "No metrics"}
        
        total_positions = sum(m.total_positions for m in all_metrics)
        total_priced = sum(m.priced_count for m in all_metrics)
        total_questions = sum(m.customer_questions for m in all_metrics)
        total_time = sum(m.processing_time_sec for m in all_metrics)
        
        avg_match_rate = sum(m.match_rate for m in all_metrics) / len(all_metrics)
        avg_accuracy = sum(m.accuracy for m in all_metrics) / len(all_metrics)
        
        return {
            "tenders_count": len(self.data),
            "total_runs": len(all_metrics),
            "total_positions": total_positions,
            "total_priced": total_priced,
            "total_questions": total_questions,
            "total_processing_time_sec": total_time,
            "avg_match_rate": round(avg_match_rate, 2),
            "avg_accuracy": round(avg_accuracy, 2),
            "avg_time_per_position": round(total_time / total_positions, 2) if total_positions else 0
        }
    
    def print_dashboard(self):
        """Выводит dashboard метрик"""
        summary = self.get_summary()
        
        print("=" * 50)
        print("VOR VALIDATOR METRICS DASHBOARD")
        print("=" * 50)
        
        if "error" in summary:
            print(f"  {summary['error']}")
            return
        
        print(f"""
  Тендеров:           {summary['tenders_count']}
  Прогонов:           {summary['total_runs']}
  Всего позиций:      {summary['total_positions']}
  Расценено:          {summary['total_priced']}
  Вопросов заказчику: {summary['total_questions']}
  
  Средний % матчей:   {summary['avg_match_rate']}%
  Средняя точность:   {summary['avg_accuracy']}%
  Время на позицию:   {summary['avg_time_per_position']}с
        """)
        
        print("=" * 50)


def create_metrics_from_results(
    tender_id: str,
    validation_stats: Dict,
    pricing_results: Dict = None,
    processing_time: float = 0
) -> TenderMetrics:
    """Создаёт метрики из результатов валидации и расценки"""
    
    priced = 0
    not_found = 0
    total_sum = 0
    
    if pricing_results:
        for section_data in pricing_results.get("sections", {}).values():
            summary = section_data.get("summary", {})
            stats = summary.get("stats", {})
            priced += stats.get("priced", 0)
            not_found += stats.get("not_found", 0)
            total_sum += summary.get("total_sum", 0)
    
    total = validation_stats.get("total", 0)
    
    return TenderMetrics(
        tender_id=tender_id,
        timestamp=datetime.now().isoformat(),
        total_positions=total,
        green_count=validation_stats.get("green", 0),
        yellow_count=validation_stats.get("yellow", 0),
        red_count=validation_stats.get("red", 0),
        blue_count=validation_stats.get("blue", 0),
        priced_count=priced,
        not_found_count=not_found,
        total_sum=total_sum,
        match_rate=round((priced / total * 100) if total else 0, 1),
        customer_questions=validation_stats.get("yellow", 0) + validation_stats.get("red", 0),
        processing_time_sec=processing_time
    )


# CLI
if __name__ == "__main__":
    collector = MetricsCollector()
    collector.print_dashboard()
