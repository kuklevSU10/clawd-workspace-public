# -*- coding: utf-8 -*-
"""NormSearch - поиск норм расхода материалов в m29.db.

m29 хранит ВТОРИЧНЫЕ материалы (раствор, крепеж, мембраны), не основной материал.
Основной поиск по work_terms (Вид_работ), material_terms опциональны.
Каскад: FTS5 + материал -> FTS5 без материала -> LIKE.
"""

import sqlite3
import statistics
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class NormItem:
    """Один расходный материал с нормой."""
    material_name: str = ""
    norm_median: float = 0.0
    norm_min: float = 0.0
    norm_max: float = 0.0
    price_median: float = 0.0
    cost_per_work_unit: float = 0.0  # Стоимость / Объем_работ (руб/ед.работы)
    count: int = 0
    work_unit: str = ""


@dataclass
class NormResult:
    """Результат поиска норм расхода."""
    found: bool = False
    query_used: str = ""
    cascade_level: int = 0
    items: list = field(default_factory=list)  # list[NormItem]
    work_unit: str = ""
    total_records: int = 0

    def __str__(self):
        if not self.found:
            return "NOT FOUND"
        items_str = ", ".join(
            f"{it.material_name[:30]}={it.norm_median:.3f}"
            for it in self.items[:3]
        )
        return (
            f"{len(self.items)} materials, "
            f"n={self.total_records}, level={self.cascade_level}: "
            f"{items_str}"
        )


class NormSearch:
    """Поиск норм расхода по m29.db с FTS5 каскадом."""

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

    def _aggregate(self, rows, level, label):
        """Агрегировать результаты в NormResult с группировкой по материалу."""
        result = NormResult()
        result.cascade_level = level
        result.query_used = label
        result.total_records = len(rows)

        # Group by material name
        by_material = {}
        work_units = {}

        for r in rows:
            mat_name = (r["Наименование_материала"] or "").strip()
            if not mat_name:
                continue

            norm = r["Норма_расхода_num"]
            price = r["Цена_списанного_num"]
            cost_total = r["Стоимость_списанного_num"]
            vol = r["Объем_вида_работ_num"]
            wu = (r["Ед_изм__работ"] or "").strip()

            if wu:
                work_units[wu] = work_units.get(wu, 0) + 1

            if mat_name not in by_material:
                by_material[mat_name] = {"norms": [], "prices": [], "cpwu": []}

            if norm and norm > 0:
                by_material[mat_name]["norms"].append(norm)
            if price and price > 0:
                by_material[mat_name]["prices"].append(price)
            # cost per work unit = total_cost / volume_of_work
            if cost_total and cost_total > 0 and vol and vol > 0:
                by_material[mat_name]["cpwu"].append(cost_total / vol)

        if not by_material:
            return result

        result.found = True
        if work_units:
            result.work_unit = max(work_units, key=work_units.get)

        # Build NormItem for each material
        for mat_name, data in by_material.items():
            norms = data["norms"]
            prices = data["prices"]
            cpwu_list = data["cpwu"]
            if not norms:
                continue

            item = NormItem()
            item.material_name = mat_name
            item.norm_median = statistics.median(norms)
            item.norm_min = min(norms)
            item.norm_max = max(norms)
            item.count = len(norms)
            item.work_unit = result.work_unit
            if prices:
                item.price_median = statistics.median(prices)
            if cpwu_list:
                item.cost_per_work_unit = statistics.median(cpwu_list)
            result.items.append(item)

        # Sort by count desc (most common materials first)
        result.items.sort(key=lambda x: x.count, reverse=True)
        return result

    def find(self, work_terms, material_terms=None):
        """
        Поиск нормы расхода.

        Args:
            work_terms: list[str] - термины из search_hints.m29_terms
            material_terms: list[str] - опционально, термины материалов

        Returns:
            NormResult
        """
        if not work_terms:
            return NormResult()

        queries = []
        sql_fts = (
            'SELECT * FROM m29 WHERE id IN '
            '(SELECT rowid FROM m29_fts WHERE m29_fts MATCH ?) '
            'AND "Норма_расхода_num" > 0 '
            'LIMIT 1000'
        )

        # Level 1: FTS5 by work_terms (each term is already a FTS expression)
        for term in work_terms:
            queries.append((sql_fts, (term,), f"FTS work: {term}"))

        # Level 2: If material_terms provided, try them too
        if material_terms:
            for term in material_terms:
                queries.append((sql_fts, (term,), f"FTS material: {term}"))

        # Level 3: LIKE fallback
        like_words = self._extract_like_words(work_terms)
        for word in like_words[:3]:
            sql_like = (
                'SELECT * FROM m29 '
                'WHERE "Вид_работ" LIKE ? '
                'AND "Норма_расхода_num" > 0 '
                'LIMIT 1000'
            )
            queries.append((sql_like, (f"%{word}%",), f"LIKE work: {word}"))

        rows, level, label = self._cascade_search(queries)
        return self._aggregate(rows, level, label)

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
