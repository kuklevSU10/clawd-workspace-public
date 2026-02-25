# -*- coding: utf-8 -*-
"""LabourSearch - поиск цен работ в avr.db.

Каскад: FTS5 + unit + section -> FTS5 + unit -> FTS5 only -> LIKE.
Агрегация: верхняя треть (P67-P100) от Цена_работ_num.
Исключение нулей и аномально высоких (>P99).
"""

import sqlite3
import statistics
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class HistoricalPrice:
    """Одна историческая цена работы."""
    price: float = 0.0
    price_with_coeff: float = 0.0
    unit: str = ""
    object_name: str = ""
    period: str = ""
    section: str = ""
    work_name: str = ""


@dataclass
class LabourResult:
    """Результат поиска цены работы."""
    found: bool = False
    query_used: str = ""
    cascade_level: int = 0
    recommended_price: float = 0.0  # верхняя треть диапазона
    median_price: float = 0.0
    min_price: float = 0.0
    max_price: float = 0.0
    p67: float = 0.0
    count: int = 0
    unit: str = ""
    section_sample: str = ""
    work_sample: str = ""
    date_range: str = ""
    all_prices: list = field(default_factory=list)

    def __str__(self):
        if not self.found:
            return "NOT FOUND"
        return (
            f"{self.recommended_price:.2f} {self.unit} "
            f"(median={self.median_price:.2f}, "
            f"range={self.min_price:.2f}-{self.max_price:.2f}, "
            f"n={self.count}, level={self.cascade_level})"
        )


class LabourSearch:
    """Поиск цен работ по avr.db с FTS5 каскадом."""

    def __init__(self, db_path: str):
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row

    def close(self):
        self.conn.close()

    def _cascade_search(self, queries):
        """Выполнить запросы по порядку, вернуть первый непустой результат."""
        cur = self.conn.cursor()
        for level, (sql, params, label) in enumerate(queries, 1):
            try:
                rows = cur.execute(sql, params).fetchall()
                if rows:
                    return rows, level, label
            except Exception:
                continue
        return [], 0, ""

    def _aggregate(self, rows, level, label, unit_filter=None):
        """Агрегировать результаты в LabourResult."""
        result = LabourResult()
        result.cascade_level = level
        result.query_used = label

        # Filter by unit if specified
        if unit_filter:
            filtered = [r for r in rows if r["Ед_изм_работ"] == unit_filter]
            if filtered:
                rows = filtered

        # Collect non-zero prices
        prices = []
        dates = []

        for r in rows:
            price = r["Цена_работ_num"]
            if price and price > 0:
                prices.append(price)
                period = r["Период"]
                if period:
                    dates.append(period[:10])

        if not prices:
            return result

        # Remove anomalies: >P99
        if len(prices) >= 10:
            p99 = sorted(prices)[int(len(prices) * 0.99)]
            prices = [p for p in prices if p <= p99]

        if not prices:
            return result

        result.found = True
        prices_sorted = sorted(prices)
        result.all_prices = prices_sorted
        result.count = len(prices)
        result.median_price = statistics.median(prices)
        result.min_price = min(prices)
        result.max_price = max(prices)

        # Upper third (P67-P100)
        p67_idx = int(len(prices_sorted) * 0.67)
        upper_third = prices_sorted[p67_idx:]
        result.p67 = prices_sorted[p67_idx]
        result.recommended_price = statistics.median(upper_third)

        # Unit from first matching row
        for r in rows:
            if r["Ед_изм_работ"]:
                result.unit = r["Ед_изм_работ"]
                break

        # Sample data
        result.work_sample = rows[0]["Вид_работ"][:100] if rows else ""
        for r in rows:
            if r["Раздел_сметы"]:
                result.section_sample = r["Раздел_сметы"][:100]
                break

        if dates:
            result.date_range = f"{min(dates)} .. {max(dates)}"

        return result

    def find(self, work_terms, unit=None, section=None):
        """
        Поиск цены работы.

        Args:
            work_terms: list[str] - термины из search_hints.avr_terms
            unit: str - единица измерения работ
            section: str - раздел сметы

        Returns:
            LabourResult
        """
        if not work_terms:
            return LabourResult()

        queries = []

        # Base FTS query
        sql_fts_base = (
            'SELECT * FROM avr WHERE id IN '
            '(SELECT rowid FROM avr_fts WHERE avr_fts MATCH ?) '
            'AND "Цена_работ_num" > 0 '
        )

        # Level 1: FTS + unit filter (built into SQL for efficiency)
        if unit:
            sql_with_unit = sql_fts_base + 'AND "Ед_изм_работ" = ? ORDER BY "Период" DESC LIMIT 500'
            for term in work_terms:
                queries.append((sql_with_unit, (term, unit), f"FTS+unit: {term} [{unit}]"))

        # Level 2: FTS only (no unit filter)
        sql_fts_only = sql_fts_base + 'ORDER BY "Период" DESC LIMIT 500'
        for term in work_terms:
            queries.append((sql_fts_only, (term,), f"FTS only: {term}"))

        # Level 3: LIKE fallback
        like_words = self._extract_like_words(work_terms)
        for word in like_words[:3]:
            sql_like = (
                'SELECT * FROM avr '
                'WHERE "Вид_работ" LIKE ? '
                'AND "Цена_работ_num" > 0 '
                'ORDER BY "Период" DESC LIMIT 500'
            )
            queries.append((sql_like, (f"%{word}%",), f"LIKE: {word}"))

        rows, level, label = self._cascade_search(queries)
        return self._aggregate(rows, level, label, unit)

    def find_historical(self, work_terms, unit=None):
        """
        Все исторические цены для валидатора (Этап 3).

        Returns:
            list[HistoricalPrice]
        """
        if not work_terms:
            return []

        cur = self.conn.cursor()
        sql_fts = (
            'SELECT * FROM avr WHERE id IN '
            '(SELECT rowid FROM avr_fts WHERE avr_fts MATCH ?) '
            'AND "Цена_работ_num" > 0 '
            'ORDER BY "Период" DESC LIMIT 1000'
        )

        rows = []
        for term in work_terms:
            try:
                found = cur.execute(sql_fts, (term,)).fetchall()
                if found:
                    rows = found
                    break
            except Exception:
                continue

        if not rows:
            return []

        # Filter by unit if specified
        if unit:
            unit_rows = [r for r in rows if r["Ед_изм_работ"] == unit]
            if unit_rows:
                rows = unit_rows

        result = []
        for r in rows:
            hp = HistoricalPrice()
            hp.price = r["Цена_работ_num"] or 0.0
            hp.price_with_coeff = r["Цена_работ_с_коэффициентом_num"] or 0.0
            hp.unit = r["Ед_изм_работ"] or ""
            hp.object_name = (r["Объект"] or "")[:100]
            hp.period = (r["Период"] or "")[:10]
            hp.section = (r["Раздел_сметы"] or "")[:100]
            hp.work_name = (r["Вид_работ"] or "")[:100]
            result.append(hp)

        return result

    @staticmethod
    def _extract_like_words(terms):
        """Извлечь ключевые слова из FTS-термов для LIKE fallback."""
        words = set()
        for term in terms:
            for part in term.split():
                clean = part.rstrip("*").strip('"')
                if len(clean) >= 4:
                    words.add(clean)
        return sorted(words, key=len, reverse=True)
