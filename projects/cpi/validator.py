# -*- coding: utf-8 -*-
"""HistoricalValidator - валидация расчётной цены по историческим данным avr.db.

Цветовая кодировка:
- GREEN: confidence >85%, отклонение <15%
- YELLOW: confidence 60-85%, отклонение 15-30%
- RED: confidence <60%, отклонение >30% или красный флаг
- BLUE: нет исторических данных
"""

import statistics
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class ValidationResult:
    """Результат валидации цены."""
    is_valid: bool = False
    confidence: float = 0.0
    calculated_price: float = 0.0
    historical_median: float = 0.0
    historical_range: tuple = (0.0, 0.0)  # (P25, P75)
    historical_count: int = 0
    deviation_pct: float = 0.0
    flags: list = field(default_factory=list)
    color: str = "blue"  # green/yellow/red/blue

    def __str__(self):
        flag_str = ", ".join(self.flags) if self.flags else "-"
        return (
            f"[{self.color.upper()}] conf={self.confidence:.2f} "
            f"calc={self.calculated_price:.0f} "
            f"hist={self.historical_median:.0f} "
            f"dev={self.deviation_pct:+.1f}% "
            f"n={self.historical_count} "
            f"flags=[{flag_str}]"
        )


class HistoricalValidator:
    """Валидация расчётной цены по историческим данным."""

    # Confidence base по методу расчёта калькулятора
    BASE_CONFIDENCE = {
        "full_calc": 0.90,
        "labour_plus_estimate": 0.70,
        "historical_only": 0.50,
    }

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

    @staticmethod
    def _match_factor(level: int) -> float:
        if level <= 1:
            return 1.0
        elif level == 2:
            return 0.85
        else:
            return 0.70

    def __init__(self, labour_search):
        self.labour_search = labour_search

    def validate(self, breakdown, decomposition: dict) -> ValidationResult:
        """
        Валидация:
        1. Найти исторические цены (labour_search.find_historical)
        2. Рассчитать P25, P50, P75
        3. Сравнить calculated vs historical
        4. Определить confidence и флаги
        """
        result = ValidationResult()
        result.calculated_price = breakdown.total_price

        search_hints = decomposition.get("search_hints", {})
        avr_terms = search_hints.get("avr_terms", [])
        unit = decomposition.get("unit", "")

        # Step 1: find historical prices
        historical = self.labour_search.find_historical(avr_terms, unit=unit)

        if not historical:
            return self._no_historical(result, breakdown)

        # Step 2: extract prices and compute percentiles
        # Prefer price_with_coeff (total contract price) for comparison
        # as our calculated price includes labour + materials
        prices_with = [
            h.price_with_coeff for h in historical
            if h.price_with_coeff and h.price_with_coeff > 0
        ]
        prices_base = [h.price for h in historical if h.price and h.price > 0]
        # Use price_with_coeff if available, else fall back to base
        prices = prices_with if prices_with else prices_base

        if not prices:
            return self._no_historical(result, breakdown)

        # Trim outliers: remove <P5 and >P95
        prices = self._trim_outliers(prices)
        if not prices:
            return self._no_historical(result, breakdown)

        result.historical_count = len(prices)
        sorted_p = sorted(prices)
        p25 = self._percentile(sorted_p, 0.25)
        p50 = self._percentile(sorted_p, 0.50)
        p75 = self._percentile(sorted_p, 0.75)
        result.historical_median = p50
        result.historical_range = (p25, p75)

        # Step 3: deviation
        if p50 > 0:
            result.deviation_pct = (
                (result.calculated_price - p50) / p50
            ) * 100.0
        else:
            result.deviation_pct = 0.0

        # Step 4: flags
        self._check_flags(result, breakdown)

        # Step 5: compute confidence
        result.confidence = self._compute_confidence(breakdown, result)

        # Step 6: assign color
        result.color = self._assign_color(result)
        result.is_valid = result.color in ("green", "yellow")

        return result

    def _no_historical(self, result, breakdown):
        """Handle case with no historical data."""
        result.color = "blue"
        result.is_valid = False
        result.flags.append("NO_HISTORICAL_DATA")
        result.confidence = max(breakdown.confidence * 0.5, 0.1)
        return result

    def _check_flags(self, result, breakdown):
        """Check for red flags."""
        # PRICE_BELOW_MATERIAL: work price < material cost
        if (breakdown.labour_cost > 0
                and breakdown.main_material_cost > 0
                and breakdown.labour_cost < breakdown.main_material_cost * 0.1):
            result.flags.append("PRICE_BELOW_MATERIAL")

        # EXTREME_DEVIATION: >50% from historical
        if abs(result.deviation_pct) > 50:
            result.flags.append("EXTREME_DEVIATION")

        # ZERO_PRICE
        if breakdown.total_price <= 0:
            result.flags.append("ZERO_PRICE")
        if breakdown.labour_cost <= 0 and breakdown.method != "historical_only":
            result.flags.append("ZERO_LABOUR")

        # UNIT_MISMATCH from breakdown warnings
        for w in breakdown.warnings:
            if "UNIT" in w or "MISMATCH" in w:
                result.flags.append("UNIT_MISMATCH")
                break

        # WIDE_PRICE_RANGE from breakdown
        if "WIDE_PRICE_RANGE" in breakdown.warnings:
            result.flags.append("WIDE_PRICE_RANGE")

    def _compute_confidence(self, breakdown, result):
        """Compute final confidence score."""
        base = self.BASE_CONFIDENCE.get(breakdown.method, 0.50)

        # Data factor from historical count
        df = self._data_factor(result.historical_count)

        # Match factor from search levels
        levels = breakdown.search_levels
        if levels:
            max_level = max(levels.values()) if levels.values() else 3
        else:
            max_level = 3
        mf = self._match_factor(max_level)

        conf = base * df * mf

        # Penalty for deviation
        dev_abs = abs(result.deviation_pct)
        if dev_abs > 50:
            conf *= 0.5
        elif dev_abs > 30:
            conf *= 0.7
        elif dev_abs > 15:
            conf *= 0.85

        # Penalty for red flags
        critical_flags = {"EXTREME_DEVIATION", "ZERO_PRICE", "PRICE_BELOW_MATERIAL"}
        n_critical = len(set(result.flags) & critical_flags)
        conf *= max(0.3, 1.0 - n_critical * 0.2)

        return round(min(conf, 1.0), 3)

    def _assign_color(self, result):
        """Assign color based on confidence and deviation."""
        dev_abs = abs(result.deviation_pct)

        # Check for critical red flags
        critical_flags = {"EXTREME_DEVIATION", "ZERO_PRICE", "PRICE_BELOW_MATERIAL"}
        has_critical = bool(set(result.flags) & critical_flags)

        if has_critical:
            return "red"
        if result.confidence > 0.85 and dev_abs < 15:
            return "green"
        if result.confidence >= 0.60 and dev_abs < 30:
            return "yellow"
        if dev_abs >= 30 or result.confidence < 0.60:
            return "red"
        return "yellow"

    @staticmethod
    def _trim_outliers(prices):
        """Remove <P5 and >P95."""
        if len(prices) < 5:
            return prices
        sorted_p = sorted(prices)
        n = len(sorted_p)
        lo = int(n * 0.05)
        hi = int(n * 0.95)
        return sorted_p[lo:hi] if hi > lo else sorted_p

    @staticmethod
    def _percentile(sorted_list, pct):
        """Compute percentile from a sorted list."""
        if not sorted_list:
            return 0.0
        n = len(sorted_list)
        idx = pct * (n - 1)
        lo = int(idx)
        hi = min(lo + 1, n - 1)
        frac = idx - lo
        return sorted_list[lo] * (1 - frac) + sorted_list[hi] * frac
