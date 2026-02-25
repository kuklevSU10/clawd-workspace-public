# -*- coding: utf-8 -*-
"""MaterialSearch - поиск материалов и их цен в materials.db.

Каскадный поиск: FTS5 точный (AND) -> FTS5 расширенный (OR) -> LIKE широкий.
Агрегация: медиана Цена_num, мин/макс, кол-во поставщиков, период.
"""

import sqlite3
import statistics
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class MaterialResult:
    """Результат поиска материала."""
    found: bool = False
    query_used: str = ""
    cascade_level: int = 0  # 1=exact, 2=partial, 3=like
    median_price: float = 0.0
    min_price: float = 0.0
    max_price: float = 0.0
    count: int = 0
    suppliers: int = 0
    unit: str = ""
    name_sample: str = ""
    group: str = ""
    date_range: str = ""
    all_prices: list = field(default_factory=list)

    def __str__(self):
        if not self.found:
            return "NOT FOUND"
        return (
            f"{self.median_price:.2f} {self.unit} "
            f"(min={self.min_price:.2f}, max={self.max_price:.2f}, "
            f"n={self.count}, suppliers={self.suppliers}, "
            f"level={self.cascade_level})"
        )


class MaterialSearch:
    """Поиск материалов по materials.db с FTS5 каскадом."""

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
            except Exception as e:
                # FTS query might fail on bad syntax - skip to next
                continue
        return [], 0, ""

    def _aggregate(self, rows, level, label, unit_filter=None):
        """Агрегировать результаты в MaterialResult."""
        result = MaterialResult()
        result.cascade_level = level
        result.query_used = label

        # Filter by unit if specified
        if unit_filter:
            filtered = [r for r in rows if r["Ед_изм_"] == unit_filter]
            if filtered:
                rows = filtered

        # Collect non-zero prices
        prices = []
        suppliers_set = set()
        dates = []
        units = {}
        groups = {}

        for r in rows:
            price = r["Цена_num"]
            if price and price > 0:
                prices.append(price)
                if r["Контрагент"]:
                    suppliers_set.add(r["Контрагент"])
                if r["Дата"]:
                    dates.append(r["Дата"][:10])
                u = r["Ед_изм_"] or ""
                units[u] = units.get(u, 0) + 1
                g = r["Группа_материалов"] or ""
                if g:
                    groups[g] = groups.get(g, 0) + 1

        if not prices:
            return result

        result.found = True
        result.median_price = statistics.median(prices)
        result.min_price = min(prices)
        result.max_price = max(prices)
        result.count = len(prices)
        result.suppliers = len(suppliers_set)
        result.all_prices = sorted(prices)
        result.name_sample = rows[0]["Номенклатура"][:100] if rows else ""

        # Most common unit
        if units:
            result.unit = max(units, key=units.get)

        # Most common group
        if groups:
            result.group = max(groups, key=groups.get)

        # Date range
        if dates:
            result.date_range = f"{min(dates)} .. {max(dates)}"

        return result

    def find(self, search_terms, unit=None):
        """
        Поиск материала по терминам из search_hints.material_terms.

        Args:
            search_terms: list[str] - термины из decomposition.search_hints.material_terms
                          Каждый терм уже содержит '*' для prefix-поиска.
            unit: str - единица измерения для фильтрации (опционально)

        Returns:
            MaterialResult
        """
        if not search_terms:
            return MaterialResult()

        queries = []

        # Level 1: FTS5 exact - все термы через AND (первый терм)
        fts_exact = search_terms[0]
        sql_fts = (
            'SELECT * FROM materials WHERE id IN '
            '(SELECT rowid FROM materials_fts WHERE materials_fts MATCH ?) '
            'AND "Цена_num" > 0 '
            'ORDER BY "Дата" DESC LIMIT 500'
        )
        queries.append((sql_fts, (fts_exact,), f"FTS exact: {fts_exact}"))

        # Level 2: FTS5 - каждый терм по очереди (OR логика)
        for term in search_terms[1:]:
            queries.append((sql_fts, (term,), f"FTS partial: {term}"))

        # Level 3: LIKE fallback - берем ключевые слова из термов
        like_words = self._extract_like_words(search_terms)
        for word in like_words[:3]:
            sql_like = (
                'SELECT * FROM materials '
                'WHERE "Номенклатура" LIKE ? '
                'AND "Цена_num" > 0 '
                'ORDER BY "Дата" DESC LIMIT 500'
            )
            pattern = f"%{word}%"
            queries.append((sql_like, (pattern,), f"LIKE: {pattern}"))

        rows, level, label = self._cascade_search(queries)
        return self._aggregate(rows, level, label, unit)

    def find_by_group(self, group_keywords):
        """Поиск по Группа_материалов."""
        if not group_keywords:
            return []

        results = []
        cur = self.conn.cursor()

        for kw in group_keywords:
            sql = (
                'SELECT * FROM materials '
                'WHERE "Группа_материалов" LIKE ? '
                'AND "Цена_num" > 0 '
                'ORDER BY "Дата" DESC LIMIT 200'
            )
            rows = cur.execute(sql, (f"%{kw}%",)).fetchall()
            if rows:
                r = self._aggregate(rows, 1, f"group: {kw}")
                if r.found:
                    results.append(r)

        return results

    @staticmethod
    def _extract_like_words(search_terms):
        """Извлечь ключевые слова из FTS-термов для LIKE fallback."""
        words = set()
        for term in search_terms:
            for part in term.split():
                # Remove FTS prefix operator
                clean = part.rstrip("*").strip('"')
                if len(clean) >= 3:
                    words.add(clean)
        # Sort by length desc (longer = more specific)
        return sorted(words, key=len, reverse=True)
