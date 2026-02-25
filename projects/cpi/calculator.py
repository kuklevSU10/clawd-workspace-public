# -*- coding: utf-8 -*-
"""PriceCalculator - сборка цены снизу вверх из компонентов.

Каскад методов расчёта:
1. full_calc - нашли все: материал + нормы + работа (confidence HIGH)
2. labour_plus_estimate - нашли работу, материал оценён по нормам (MEDIUM)
3. historical_only - берём историческую цену из avr (LOW)
"""

import statistics
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class MaterialDetail:
    """Детализация одного материала в расчёте."""
    name: str = ""
    unit_price: float = 0.0      # цена за единицу материала
    norm: float = 0.0            # норма расхода на единицу работы
    cost: float = 0.0            # unit_price * norm
    source: str = ""             # "materials.db" | "m29.db" | "estimated"
    is_main: bool = False


@dataclass
class PriceBreakdown:
    """Полная разбивка цены за единицу работы."""
    total_price: float = 0.0
    labour_cost: float = 0.0
    main_material_cost: float = 0.0
    secondary_materials_cost: float = 0.0
    materials_detail: list = field(default_factory=list)  # list[MaterialDetail]
    unit: str = ""
    confidence: float = 0.0
    method: str = ""             # full_calc | labour_plus_estimate | historical_only
    warnings: list = field(default_factory=list)
    search_levels: dict = field(default_factory=dict)  # material_level, norm_level, labour_level


class PriceCalculator:
    """Расчёт цены позиции ВОР снизу вверх."""

    # Confidence base по методу расчёта
    BASE_CONFIDENCE = {
        "full_calc": 0.90,
        "labour_plus_estimate": 0.70,
        "historical_only": 0.50,
    }

    # data_factor по количеству прецедентов
    @staticmethod
    def _data_factor(count: int) -> float:
        if count > 10:
            return 1.0
        elif count >= 5:
            return 0.9
        elif count >= 2:
            return 0.8
        elif count >= 1:
            return 0.6
        return 0.3

    # match_factor по уровню каскада
    @staticmethod
    def _match_factor(level: int) -> float:
        if level <= 1:
            return 1.0
        elif level == 2:
            return 0.85
        else:
            return 0.70

    def __init__(self, material_search, norm_search, labour_search):
        self.material_search = material_search
        self.norm_search = norm_search
        self.labour_search = labour_search

    def calculate(self, decomposition: dict) -> PriceBreakdown:
        """
        Сборка цены снизу вверх:
        1. Найти цену основного материала (MaterialSearch)
        2. Найти нормы расхода вторичных материалов (NormSearch)
        3. Рассчитать: материал * норма для каждого
        4. Найти цену работы (LabourSearch)
        5. Итого = sum(материалы) + работа
        """
        result = PriceBreakdown()
        result.unit = decomposition.get("unit", "")
        search_hints = decomposition.get("search_hints", {})
        main_mat = decomposition.get("main_material", {})
        secondary = decomposition.get("secondary_materials", [])

        # --- Step 1: Search main material ---
        mat_result = self._find_main_material(main_mat, result.unit)

        # --- Step 2: Search norms (secondary materials from m29) ---
        norm_result = self._find_norms(search_hints)

        # --- Step 3: Search labour price ---
        labour_result = self._find_labour(search_hints, result.unit)

        # --- Step 4: Build price ---
        result.search_levels = {
            "material_level": mat_result.cascade_level if mat_result.found else 0,
            "norm_level": norm_result.cascade_level if norm_result.found else 0,
            "labour_level": labour_result.cascade_level if labour_result.found else 0,
        }

        # Determine method and build breakdown
        has_material = mat_result.found and mat_result.median_price > 0
        has_norms = norm_result.found and len(norm_result.items) > 0
        has_labour = labour_result.found and labour_result.recommended_price > 0

        if has_material and has_norms and has_labour:
            self._build_full_calc(
                result, decomposition, mat_result, norm_result, labour_result
            )
        elif has_labour and (has_norms or has_material):
            self._build_labour_plus_estimate(
                result, decomposition, mat_result, norm_result, labour_result
            )
        elif has_labour:
            self._build_historical_only(result, labour_result)
        else:
            # Nothing found at all
            result.method = "historical_only"
            result.confidence = 0.1
            result.warnings.append("NO_DATA_FOUND")

        return result

    def _find_main_material(self, main_mat, unit):
        """Search main material via MaterialSearch."""
        if isinstance(main_mat, dict):
            terms = main_mat.get("search_terms", [])
        else:
            terms = []
        return self.material_search.find(terms, unit=None)

    def _find_norms(self, search_hints):
        """Search norms via NormSearch."""
        m29_terms = search_hints.get("m29_terms", [])
        return self.norm_search.find(m29_terms)

    def _find_labour(self, search_hints, unit):
        """Search labour price via LabourSearch."""
        avr_terms = search_hints.get("avr_terms", [])
        return self.labour_search.find(avr_terms, unit=unit)

    def _build_full_calc(self, result, decomp, mat_result, norm_result, labour_result):
        """Full calculation: material + norms + labour."""
        result.method = "full_calc"

        # Labour cost: use median (not upper third) since we add materials separately
        result.labour_cost = labour_result.median_price

        # Main material cost
        main_mat_detail = self._calc_main_material(
            decomp, mat_result, norm_result
        )
        if main_mat_detail:
            result.main_material_cost = main_mat_detail.cost
            result.materials_detail.append(main_mat_detail)

        # Secondary materials from norms (top-5 by cost)
        sec_details = self._calc_secondary_materials(norm_result, decomp)
        sec_total = 0.0
        for sd in sec_details:
            sec_total += sd.cost
            result.materials_detail.append(sd)
        result.secondary_materials_cost = sec_total

        # Sanity check: cap secondary materials
        # If secondaries > labour_cost, likely noise from unrelated work types
        if result.labour_cost > 0 and result.secondary_materials_cost > result.labour_cost:
            capped = result.labour_cost * 0.3  # typical secondary ~30% of labour
            result.warnings.append(
                f"SECONDARY_CAPPED:{result.secondary_materials_cost:.0f}->{capped:.0f}"
            )
            result.secondary_materials_cost = capped

        # Total
        result.total_price = (
            result.labour_cost
            + result.main_material_cost
            + result.secondary_materials_cost
        )

        # Confidence
        min_level = min(
            mat_result.cascade_level,
            norm_result.cascade_level,
            labour_result.cascade_level,
        )
        min_count = min(mat_result.count, labour_result.count)
        result.confidence = (
            self.BASE_CONFIDENCE["full_calc"]
            * self._data_factor(min_count)
            * self._match_factor(min_level)
        )

        # Warnings
        if result.labour_cost > 0 and result.main_material_cost > result.labour_cost * 5:
            result.warnings.append("MATERIAL_DOMINATES")
        if mat_result.max_price > mat_result.min_price * 10:
            result.warnings.append("WIDE_PRICE_RANGE")

    def _build_labour_plus_estimate(
        self, result, decomp, mat_result, norm_result, labour_result
    ):
        """Labour found + partial material data."""
        result.method = "labour_plus_estimate"
        result.labour_cost = labour_result.median_price

        # Try main material if available
        if mat_result.found:
            main_detail = self._calc_main_material(decomp, mat_result, norm_result)
            if main_detail:
                result.main_material_cost = main_detail.cost
                result.materials_detail.append(main_detail)

        # Try secondary from norms
        if norm_result.found:
            sec_details = self._calc_secondary_materials(norm_result, decomp)
            sec_total = sum(sd.cost for sd in sec_details)
            result.secondary_materials_cost = sec_total
            result.materials_detail.extend(sec_details)

        # Sanity check: cap secondary materials
        if result.labour_cost > 0 and result.secondary_materials_cost > result.labour_cost:
            capped = result.labour_cost * 0.3
            result.warnings.append(
                f"SECONDARY_CAPPED:{result.secondary_materials_cost:.0f}->{capped:.0f}"
            )
            result.secondary_materials_cost = capped

        result.total_price = (
            result.labour_cost
            + result.main_material_cost
            + result.secondary_materials_cost
        )

        min_level = max(
            labour_result.cascade_level,
            mat_result.cascade_level if mat_result.found else 3,
        )
        result.confidence = (
            self.BASE_CONFIDENCE["labour_plus_estimate"]
            * self._data_factor(labour_result.count)
            * self._match_factor(min_level)
        )
        result.warnings.append("PARTIAL_MATERIAL_DATA")

    def _build_historical_only(self, result, labour_result):
        """Only historical labour price available."""
        result.method = "historical_only"
        result.labour_cost = labour_result.recommended_price
        result.total_price = labour_result.recommended_price
        result.confidence = (
            self.BASE_CONFIDENCE["historical_only"]
            * self._data_factor(labour_result.count)
            * self._match_factor(labour_result.cascade_level)
        )
        result.warnings.append("NO_MATERIAL_DATA")

    def _calc_main_material(self, decomp, mat_result, norm_result):
        """Calculate main material cost with unit conversion.

        Strategy:
        1. Try to find cost_per_work_unit from m29 (most reliable)
        2. Fallback to materials.db price * norm from m29
        3. Final fallback: materials.db price * default norm
        """
        if not mat_result.found:
            return None

        detail = MaterialDetail()
        main_mat = decomp.get("main_material", {})
        detail.name = main_mat.get("name", "") if isinstance(main_mat, dict) else str(main_mat)
        detail.is_main = True

        # Get robust price (median, trimmed)
        price = self._robust_price(mat_result.all_prices)
        detail.unit_price = price

        work_unit = decomp.get("unit", "")
        mat_unit = mat_result.unit

        # --- Thickness correction factor ---
        # If work unit is m2 and we know wall thickness, norms from m29
        # are typically per m3 of masonry. We must multiply by thickness_m.
        thickness_m = 0
        params = decomp.get("parameters", {})
        if isinstance(params, dict):
            t_mm = params.get("thickness_mm", 0)
            if t_mm and t_mm > 0:
                thickness_m = t_mm / 1000.0

        # Strategy 1: use cpwu from m29 if available
        cpwu = self._find_main_material_cpwu(detail.name, norm_result)
        if cpwu > 0:
            # If cpwu is per m3 but work is in m2, apply thickness
            if work_unit in ("м2", "m2") and thickness_m > 0 and cpwu > 500:
                cpwu_adjusted = cpwu * thickness_m
                detail.cost = cpwu_adjusted
                detail.norm = cpwu_adjusted / price if price > 0 else 0
                detail.source = "m29.db+materials.db (thickness adjusted)"
            else:
                detail.cost = cpwu
                detail.norm = cpwu / price if price > 0 else 0
                detail.source = "m29.db+materials.db"
            return detail

        # Strategy 2: materials.db price * norm from m29
        norm = self._find_main_material_norm(
            detail.name, norm_result, mat_unit, work_unit
        )
        # Apply thickness correction: if norm > 0.5 m3/m2 and we have thickness
        if work_unit in ("м2", "m2") and thickness_m > 0 and norm > 0.5:
            norm = norm * thickness_m
        detail.norm = norm
        detail.cost = price * norm
        detail.source = "materials.db"

        return detail

    def _find_main_material_cpwu(self, mat_name, norm_result):
        """Find cost_per_work_unit for main material from norm results."""
        if not norm_result.found:
            return 0.0

        mat_lower = mat_name.lower()
        words = [w for w in mat_lower.split() if len(w) > 3]

        best_match = None
        best_score = 0

        for item in norm_result.items:
            if item.cost_per_work_unit <= 0:
                continue
            name_lower = item.material_name.lower()
            matches = sum(1 for w in words if w in name_lower)
            if matches > best_score:
                best_score = matches
                best_match = item

        if best_match and best_score >= 1:
            return best_match.cost_per_work_unit
        return 0.0

    def _find_main_material_norm(self, mat_name, norm_result, mat_unit, work_unit):
        """Find norm for main material, handling unit conversion."""
        # If units match (both m3, both m2, etc.), norm = 1.0
        if mat_unit == work_unit:
            return 1.0

        # Search in norm_result items for matching material
        if norm_result.found:
            for item in norm_result.items:
                name_lower = item.material_name.lower()
                mat_lower = mat_name.lower()
                # Check if material names overlap
                words = [w for w in mat_lower.split() if len(w) > 3]
                matches = sum(1 for w in words if w in name_lower)
                if matches >= 1 and item.norm_median > 0:
                    return item.norm_median

        # Default norms for common unit conversions
        if mat_unit == "шт" and work_unit == "м3":
            return 400.0  # ~400 bricks per m3 (common for masonry)
        if mat_unit == "шт" and work_unit == "м2":
            return 1.0
        if mat_unit == "кг" and work_unit == "м2":
            return 10.0  # typical plaster ~10 kg/m2
        if mat_unit == "кг" and work_unit == "м3":
            return 300.0

        return 1.0  # fallback

    def _calc_secondary_materials(self, norm_result, decomposition=None):
        """Calculate secondary materials from norms. Uses cost_per_work_unit.

        Strategy:
        1. Use cost_per_work_unit from m29 (= Стоимость / Объем_работ)
        2. Apply thickness correction if work unit is m2
        3. Filter by relevance to decomposition's secondary_materials
        4. Take top-5 by frequency (count), not cost
        5. Cap total at reasonable level
        """
        if not norm_result.found:
            return []

        # --- Thickness correction for secondary materials ---
        thickness_m = 0
        work_unit = ""
        if decomposition:
            work_unit = decomposition.get("unit", "")
            params = decomposition.get("parameters", {})
            if isinstance(params, dict):
                t_mm = params.get("thickness_mm", 0)
                if t_mm and t_mm > 0:
                    thickness_m = t_mm / 1000.0

        # Get secondary material names from decomposition for relevance filter
        sec_names = set()
        if decomposition:
            for sm in decomposition.get("secondary_materials", []):
                name = sm.get("name", "") if isinstance(sm, dict) else str(sm)
                for word in name.lower().split():
                    if len(word) >= 3:
                        sec_names.add(word)

        details = []
        for item in norm_result.items:
            if item.cost_per_work_unit <= 0:
                continue

            # Skip items with suspiciously high cost (structural steel in masonry)
            # These are likely different work sub-types
            if item.cost_per_work_unit > 50000:
                continue

            detail = MaterialDetail()
            detail.name = item.material_name
            detail.unit_price = item.price_median
            detail.norm = item.norm_median

            # Apply thickness correction: if secondary material looks like
            # a bulk material (blocks, concrete, bricks) with high cpwu,
            # it's likely priced per m3 of masonry, not per m2 of wall.
            # Only adjust if: unit is m3/т AND cpwu > 1000 (bulk material threshold)
            cpwu = item.cost_per_work_unit
            mat_unit_lower = (item.material_unit or "").lower() if hasattr(item, 'material_unit') else ""
            is_bulk = mat_unit_lower in ("м3", "m3", "т", "t") or cpwu > 3000
            if work_unit in ("м2", "m2") and thickness_m > 0 and is_bulk and cpwu > 1000:
                cpwu = cpwu * thickness_m
                detail.source = "m29.db (thickness adjusted)"
            else:
                detail.source = "m29.db"

            detail.cost = cpwu
            detail.is_main = False

            # Boost relevance score if matches decomposition
            relevance = item.count  # base = frequency
            if sec_names:
                name_lower = item.material_name.lower()
                matches = sum(1 for w in sec_names if w in name_lower)
                if matches > 0:
                    relevance += matches * 100  # strongly prefer matching

            detail._relevance = relevance
            details.append(detail)

        # Sort by relevance desc, take top-5
        details.sort(key=lambda d: d._relevance, reverse=True)
        top = details[:5]

        # Clean up temp attribute
        for d in top:
            if hasattr(d, '_relevance'):
                del d._relevance

        # If there are remaining, add as "misc" with average cost
        if len(details) > 5:
            remaining = details[5:]
            for d in remaining:
                if hasattr(d, '_relevance'):
                    del d._relevance
            # Only add misc if its total is significant
            misc_costs = [d.cost for d in remaining if d.cost > 0]
            if misc_costs:
                # Use median of remaining, not sum (they're alternatives, not additive)
                misc_median = statistics.median(misc_costs)
                misc = MaterialDetail()
                misc.name = f"Прочие ({len(remaining)} поз.)"
                misc.cost = misc_median
                misc.source = "m29.db"
                top.append(misc)

        return top

    @staticmethod
    def _robust_price(prices: list) -> float:
        """Robust median: trim <P5 and >P95, then take median."""
        if not prices:
            return 0.0
        if len(prices) < 5:
            return statistics.median(prices)

        sorted_p = sorted(prices)
        n = len(sorted_p)
        lo = int(n * 0.05)
        hi = int(n * 0.95)
        trimmed = sorted_p[lo:hi] if hi > lo else sorted_p
        return statistics.median(trimmed) if trimmed else 0.0
