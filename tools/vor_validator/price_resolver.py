# -*- coding: utf-8 -*-
"""
Price Resolver - единая точка получения цены
Приоритет источников:
1. NotebookLM (документация проекта, договор)
2. База АВР (embeddings + Gemini)
3. Расчёт по нормам расхода
4. Запрос агенту раздела
"""
import json
from pathlib import Path
from typing import Optional, Dict, Any, List
from dataclasses import dataclass
from enum import Enum

from utils import setup_logger, NotebookLMClient
from avr_matcher import AVRMatcher
from config import AVR_MIN_CONFIDENCE

logger = setup_logger("price_resolver")


class PriceSource(Enum):
    """Источник цены"""
    NOTEBOOKLM = "notebooklm"      # Из документации проекта
    AVR_DATABASE = "avr"           # База АВР (embeddings)
    NORMS = "norms"                # Расчёт по нормам
    AGENT = "agent"                # Запрос агенту
    MANUAL = "manual"              # Ручной ввод
    NOT_FOUND = "not_found"        # Не найдено


@dataclass
class PriceResult:
    """Результат поиска цены"""
    found: bool
    price: Optional[float]
    unit: str
    source: PriceSource
    confidence: float  # 0.0 - 1.0
    reference: str     # Откуда взята цена
    notes: str         # Комментарии


class PriceResolver:
    """
    Единая точка получения цены для позиции ВОР.
    Пробует источники по приоритету, возвращает первый успешный.
    """
    
    def __init__(self, notebook_id: str = None, avr_db_path: str = None):
        self.notebook_id = notebook_id
        self.avr_db_path = avr_db_path
        self.notebooklm_client = NotebookLMClient() if notebook_id else None
        self.avr_matcher = AVRMatcher()
        self.cache: Dict[str, PriceResult] = {}
    
    def resolve(
        self,
        work_name: str,
        unit: str,
        section: str = None,
        skip_sources: List[PriceSource] = None
    ) -> PriceResult:
        """
        Найти цену для работы.
        
        Args:
            work_name: Название работы
            unit: Единица измерения
            section: Раздел (монолит, кладка, отделка...)
            skip_sources: Источники которые пропустить
        
        Returns:
            PriceResult с найденной ценой или NOT_FOUND
        """
        skip = skip_sources or []
        cache_key = f"{work_name}|{unit}|{section}"
        
        # Проверяем кэш
        if cache_key in self.cache:
            logger.debug(f"Cache hit: {work_name[:30]}")
            return self.cache[cache_key]
        
        # Пробуем источники по приоритету
        result = None
        
        # 1. NotebookLM — ОТКЛЮЧЕНО для индивидуальных позиций
        # Контекст раздела собирается батчем через SectionAgent._load_nb_context
        # Здесь NotebookLM слишком медленный (subprocess на каждую позицию)
        
        # 2. База АВР
        if PriceSource.AVR_DATABASE not in skip:
            result = self._try_avr_database(work_name, unit, section)
            if result and result.found:
                self.cache[cache_key] = result
                return result
        
        # 3. Нормы расхода
        if PriceSource.NORMS not in skip:
            result = self._try_norms(work_name, unit, section)
            if result and result.found:
                self.cache[cache_key] = result
                return result
        
        # 4. Не найдено
        result = PriceResult(
            found=False,
            price=None,
            unit=unit,
            source=PriceSource.NOT_FOUND,
            confidence=0.0,
            reference="",
            notes=f"Цена не найдена для: {work_name}"
        )
        self.cache[cache_key] = result
        return result
    
    def _try_notebooklm(self, work_name: str, unit: str, section: str) -> Optional[PriceResult]:
        """Поиск цены в NotebookLM"""
        if not self.notebooklm_client:
            return None
        
        question = f"""Какая цена за единицу для работы "{work_name}" ({unit})?
Ищи в договоре, спецификациях, сметах проекта.
Ответь кратко: ЦЕНА | ИСТОЧНИК или НЕТ если не найдено."""
        
        try:
            answer = self.notebooklm_client.ask(self.notebook_id, question)
            if answer and "НЕТ" not in answer.upper():
                # Парсим цену
                price = self._parse_price(answer)
                if price:
                    return PriceResult(
                        found=True,
                        price=price,
                        unit=unit,
                        source=PriceSource.NOTEBOOKLM,
                        confidence=0.9,
                        reference=answer[:100],
                        notes="Из документации проекта"
                    )
        except Exception as e:
            logger.warning(f"NotebookLM error: {e}")
        
        return None
    
    def _try_avr_database(self, work_name: str, unit: str, section: str) -> Optional[PriceResult]:
        """Поиск цены в базе АВР через embeddings + cosine similarity"""
        try:
            match = self.avr_matcher.get_best_match(work_name, unit)
            if match and match.avr_price > 0:
                logger.debug(f"AVR match: {work_name[:30]} -> {match.avr_name[:30]} (conf={match.confidence:.2f})")
                return PriceResult(
                    found=True,
                    price=match.avr_price,
                    unit=match.avr_unit or unit,
                    source=PriceSource.AVR_DATABASE,
                    confidence=match.confidence,
                    reference=f"{match.avr_name[:60]} | {match.source_object[:40]}",
                    notes=f"Из базы АВР (confidence={match.confidence:.0%})"
                )
        except Exception as e:
            logger.warning(f"AVR search error: {e}")
        return None
    
    def _try_norms(self, work_name: str, unit: str, section: str) -> Optional[PriceResult]:
        """Расчёт цены по нормам расхода"""
        # TODO: Интеграция с нормами расхода
        # Пока заглушка
        logger.debug(f"Norms calculation: {work_name[:30]} (not implemented)")
        return None
    
    def _parse_price(self, text: str) -> Optional[float]:
        """Извлекает цену из текста"""
        import re
        # Ищем числа с разделителями
        patterns = [
            r'(\d[\d\s]*[\.,]?\d*)\s*(?:руб|р\.|₽)',  # 1500 руб, 1 500.00 р.
            r'(\d[\d\s]*[\.,]?\d*)',  # Просто число
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                price_str = match.group(1)
                # Очищаем
                price_str = price_str.replace(' ', '').replace(',', '.')
                try:
                    return float(price_str)
                except:
                    continue
        
        return None
    
    def get_stats(self) -> Dict[str, int]:
        """Статистика по источникам"""
        stats = {source.value: 0 for source in PriceSource}
        for result in self.cache.values():
            stats[result.source.value] += 1
        return stats


# Тест
if __name__ == "__main__":
    resolver = PriceResolver(notebook_id="nb-004")
    
    # Тестовый запрос
    result = resolver.resolve(
        work_name="Устройство кладки стен из кирпича",
        unit="м3",
        section="Кладочные работы"
    )
    
    print(f"Found: {result.found}")
    print(f"Price: {result.price}")
    print(f"Source: {result.source.value}")
    print(f"Confidence: {result.confidence}")
    print(f"Reference: {result.reference}")
