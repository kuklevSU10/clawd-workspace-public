# -*- coding: utf-8 -*-
"""CPIOrchestrator - unified entry point for VOR pricing.

Combines all CPI components:
  WorkDecomposer -> MaterialSearch + NormSearch + LabourSearch
  -> PriceCalculator -> HistoricalValidator -> Reporter
"""

import json
import os
import time
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv

# Load environment
BASE_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BASE_DIR / ".env")

# Default DB paths
DEFAULT_PATHS = {
    "avr_db": str(BASE_DIR / "data" / "avr.db"),
    "materials_db": str(BASE_DIR / "data" / "materials.db"),
    "m29_db": str(BASE_DIR / "data" / "m29.db"),
    "cache_db": str(BASE_DIR / "data" / "cpi_cache.db"),
}


@dataclass
class PositionResult:
    """Result of pricing a single VOR position."""
    index: int = 0
    name: str = ""
    unit: str = ""
    quantity: float = 0.0
    # Decomposition
    decomposition: dict = field(default_factory=dict)
    # Price breakdown
    total_price: float = 0.0
    labour_cost: float = 0.0
    main_material_cost: float = 0.0
    secondary_materials_cost: float = 0.0
    materials_detail: list = field(default_factory=list)
    method: str = ""
    # Validation
    confidence: float = 0.0
    color: str = "blue"
    deviation_pct: float = 0.0
    historical_median: float = 0.0
    historical_range: tuple = (0.0, 0.0)
    historical_count: int = 0
    flags: list = field(default_factory=list)
    warnings: list = field(default_factory=list)
    # Search metadata
    search_levels: dict = field(default_factory=dict)
    # Line total
    line_total: float = 0.0
    # Timing
    elapsed_ms: float = 0.0
    error: str = ""


@dataclass
class VORResult:
    """Result of pricing a full VOR."""
    name: str = ""
    total_positions: int = 0
    priced_positions: int = 0
    coverage_pct: float = 0.0
    avg_confidence: float = 0.0
    grand_total: float = 0.0
    color_distribution: dict = field(default_factory=dict)
    positions: list = field(default_factory=list)  # list[PositionResult]
    elapsed_seconds: float = 0.0
    decomposer_stats: dict = field(default_factory=dict)


class CPIOrchestrator:
    """Unified entry point for CPI pricing pipeline."""

    def __init__(self, config: dict = None):
        """
        Initialize all CPI components.

        config keys: avr_db, materials_db, m29_db, cache_db (paths),
        model (LLM model), use_cache (bool).
        """
        cfg = {**DEFAULT_PATHS, **(config or {})}

        print("[ORCHESTRATOR] Initializing components...", flush=True)

        # Import components (relative imports within projects/cpi/)
        from decomposer import WorkDecomposer
        from material_search import MaterialSearch
        from norm_search import NormSearch
        from labour_search import LabourSearch
        from calculator import PriceCalculator
        from validator import HistoricalValidator

        # Init decomposer (LLM)
        self.decomposer = WorkDecomposer(
            model=cfg.get("model", "anthropic/claude-sonnet-4-6"),
            use_cache=cfg.get("use_cache", True),
        )

        # Init searchers (SQLite)
        self.material_search = MaterialSearch(cfg["materials_db"])
        self.norm_search = NormSearch(cfg["m29_db"])
        self.labour_search = LabourSearch(cfg["avr_db"])

        # Init calculator and validator
        self.calculator = PriceCalculator(
            self.material_search, self.norm_search, self.labour_search
        )
        self.validator = HistoricalValidator(self.labour_search)

        print("[ORCHESTRATOR] All components ready.", flush=True)

    def close(self):
        """Close all DB connections."""
        self.material_search.close()
        self.norm_search.close()
        self.labour_search.close()

    def price_single(self, work_name: str, unit: str = "") -> PositionResult:
        """
        Price a single VOR position end-to-end.

        Steps:
          1. Decompose via LLM (or cache)
          2. Search materials, norms, labour
          3. Calculate price
          4. Validate against historical data
        """
        t0 = time.time()
        result = PositionResult(name=work_name, unit=unit)

        try:
            # Step 1: Decompose
            decompositions = self.decomposer.decompose([work_name])
            decomp = decompositions[0] if decompositions else {}
            if unit and decomp:
                decomp["unit"] = unit
            result.decomposition = decomp

            # Step 2+3: Calculate (internally searches all 3 DBs)
            breakdown = self.calculator.calculate(decomp)

            # Step 4: Validate
            validation = self.validator.validate(breakdown, decomp)

            # Fill result from breakdown
            result.total_price = breakdown.total_price
            result.labour_cost = breakdown.labour_cost
            result.main_material_cost = breakdown.main_material_cost
            result.secondary_materials_cost = breakdown.secondary_materials_cost
            result.method = breakdown.method
            result.warnings = breakdown.warnings
            result.search_levels = breakdown.search_levels
            result.materials_detail = [
                {
                    "name": md.name,
                    "unit_price": md.unit_price,
                    "norm": md.norm,
                    "cost": md.cost,
                    "source": md.source,
                    "is_main": md.is_main,
                }
                for md in breakdown.materials_detail
            ]

            # Fill result from validation
            result.confidence = validation.confidence
            result.color = validation.color
            result.deviation_pct = validation.deviation_pct
            result.historical_median = validation.historical_median
            result.historical_range = validation.historical_range
            result.historical_count = validation.historical_count
            result.flags = validation.flags

        except Exception as e:
            result.error = str(e)
            result.color = "red"
            result.confidence = 0.0
            print(f"[ORCHESTRATOR] Error pricing '{work_name}': {e}", flush=True)

        result.elapsed_ms = (time.time() - t0) * 1000
        return result

    def price_batch(self, items: list) -> list:
        """
        Price a batch of VOR positions.

        Args:
            items: list of dicts with keys: name, unit, quantity (optional)

        Returns:
            list of PositionResult
        """
        t0 = time.time()
        n = len(items)
        print(f"[ORCHESTRATOR] Pricing batch of {n} positions...", flush=True)

        # Step 1: Batch decompose all at once (efficient LLM usage)
        names = [item.get("name", "") for item in items]
        decompositions = self.decomposer.decompose(names)

        # Step 2-4: Price each position
        results = []
        for i, (item, decomp) in enumerate(zip(items, decompositions)):
            name = item.get("name", "")
            unit = item.get("unit", "")
            qty = item.get("quantity", 0.0)

            if unit and decomp:
                decomp["unit"] = unit

            pr = PositionResult(index=i + 1, name=name, unit=unit, quantity=qty)
            pr.decomposition = decomp

            try:
                breakdown = self.calculator.calculate(decomp)
                validation = self.validator.validate(breakdown, decomp)

                pr.total_price = breakdown.total_price
                pr.labour_cost = breakdown.labour_cost
                pr.main_material_cost = breakdown.main_material_cost
                pr.secondary_materials_cost = breakdown.secondary_materials_cost
                pr.method = breakdown.method
                pr.warnings = breakdown.warnings
                pr.search_levels = breakdown.search_levels
                pr.materials_detail = [
                    {
                        "name": md.name,
                        "unit_price": md.unit_price,
                        "norm": md.norm,
                        "cost": md.cost,
                        "source": md.source,
                        "is_main": md.is_main,
                    }
                    for md in breakdown.materials_detail
                ]
                pr.confidence = validation.confidence
                pr.color = validation.color
                pr.deviation_pct = validation.deviation_pct
                pr.historical_median = validation.historical_median
                pr.historical_range = validation.historical_range
                pr.historical_count = validation.historical_count
                pr.flags = validation.flags
                pr.line_total = pr.total_price * qty if qty else 0.0

            except Exception as e:
                pr.error = str(e)
                pr.color = "red"
                print(f"[ORCHESTRATOR] Error on #{i+1} '{name}': {e}", flush=True)

            results.append(pr)
            if (i + 1) % 10 == 0:
                print(f"[ORCHESTRATOR] Priced {i+1}/{n}...", flush=True)

        elapsed = time.time() - t0
        print(f"[ORCHESTRATOR] Batch done: {n} positions in {elapsed:.1f}s", flush=True)
        return results

    def price_vor(self, vor_path: str) -> VORResult:
        """
        Price a full VOR from Excel/CSV file.

        Steps:
          1. Parse file into positions
          2. Batch decompose via LLM
          3. Price each position
          4. Aggregate results
        """
        t0 = time.time()
        vor_path = Path(vor_path)
        result = VORResult(name=vor_path.stem)

        print(f"[ORCHESTRATOR] Loading VOR: {vor_path}", flush=True)

        # Parse VOR file
        items = self._parse_vor_file(vor_path)
        result.total_positions = len(items)
        print(f"[ORCHESTRATOR] Found {len(items)} positions", flush=True)

        if not items:
            result.elapsed_seconds = time.time() - t0
            return result

        # Price all positions
        positions = self.price_batch(items)
        result.positions = positions

        # Aggregate
        priced = [p for p in positions if p.total_price > 0]
        result.priced_positions = len(priced)
        result.coverage_pct = (
            len(priced) / len(positions) * 100 if positions else 0
        )

        confidences = [p.confidence for p in positions if p.confidence > 0]
        result.avg_confidence = (
            sum(confidences) / len(confidences) if confidences else 0
        )

        result.grand_total = sum(p.line_total for p in positions)

        # Color distribution
        colors = {"green": 0, "yellow": 0, "red": 0, "blue": 0}
        for p in positions:
            c = p.color if p.color in colors else "blue"
            colors[c] += 1
        result.color_distribution = colors

        result.elapsed_seconds = time.time() - t0
        result.decomposer_stats = self.decomposer.stats

        print(
            f"[ORCHESTRATOR] VOR done: {result.priced_positions}/{result.total_positions} "
            f"priced, coverage={result.coverage_pct:.0f}%, "
            f"avg_conf={result.avg_confidence:.0f}%, "
            f"total={result.grand_total:,.0f} rub, "
            f"elapsed={result.elapsed_seconds:.1f}s",
            flush=True,
        )
        return result

    def _parse_vor_file(self, path: Path) -> list:
        """Parse Excel or CSV VOR file into items list."""
        suffix = path.suffix.lower()
        items = []

        if suffix in (".xlsx", ".xls"):
            items = self._parse_excel(path)
        elif suffix == ".csv":
            items = self._parse_csv(path)
        else:
            print(f"[ORCHESTRATOR] Unsupported format: {suffix}", flush=True)

        return items

    def _parse_excel(self, path: Path) -> list:
        """Parse Excel VOR. Expects columns: name/position, unit, quantity."""
        try:
            import openpyxl
        except ImportError:
            print("[ORCHESTRATOR] openpyxl not installed", flush=True)
            return []

        wb = openpyxl.load_workbook(str(path), data_only=True)
        ws = wb.active
        items = []

        # Find header row (look for common column names)
        header_row = None
        name_col = unit_col = qty_col = None
        name_keywords = ["наименование", "позиция", "работа", "вид работ", "name"]
        unit_keywords = ["ед", "единица", "unit"]
        qty_keywords = ["кол", "объем", "количество", "qty"]

        for row_idx in range(1, min(20, ws.max_row + 1)):
            for col_idx in range(1, min(20, ws.max_column + 1)):
                val = ws.cell(row_idx, col_idx).value
                if val is None:
                    continue
                val_lower = str(val).lower().strip()
                for kw in name_keywords:
                    if kw in val_lower:
                        header_row = row_idx
                        name_col = col_idx
                        break
                for kw in unit_keywords:
                    if kw in val_lower and unit_col is None:
                        unit_col = col_idx
                for kw in qty_keywords:
                    if kw in val_lower and qty_col is None:
                        qty_col = col_idx
            if header_row:
                break

        if not header_row or not name_col:
            # Fallback: assume col A=name, B=unit, C=qty, row 2+
            header_row = 1
            name_col = 1
            unit_col = 2
            qty_col = 3

        for row_idx in range(header_row + 1, ws.max_row + 1):
            name_val = ws.cell(row_idx, name_col).value
            if not name_val or not str(name_val).strip():
                continue
            name_str = str(name_val).strip()
            # Skip headers, totals, empty
            if len(name_str) < 5:
                continue

            unit_val = ""
            if unit_col:
                uv = ws.cell(row_idx, unit_col).value
                unit_val = str(uv).strip() if uv else ""

            qty_val = 0.0
            if qty_col:
                qv = ws.cell(row_idx, qty_col).value
                try:
                    qty_val = float(str(qv).replace(",", ".").replace(" ", ""))
                except (ValueError, TypeError, AttributeError):
                    qty_val = 0.0

            items.append({"name": name_str, "unit": unit_val, "quantity": qty_val})

        wb.close()
        return items

    def _parse_csv(self, path: Path) -> list:
        """Parse CSV VOR."""
        import csv
        items = []
        with open(path, "r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f, delimiter=";")
            for row in reader:
                name = row.get("name", row.get("Наименование", "")).strip()
                unit = row.get("unit", row.get("Ед", "")).strip()
                qty_str = row.get("quantity", row.get("Количество", "0"))
                try:
                    qty = float(str(qty_str).replace(",", ".").replace(" ", ""))
                except (ValueError, TypeError):
                    qty = 0.0
                if name and len(name) >= 5:
                    items.append({"name": name, "unit": unit, "quantity": qty})
        return items


# ---- CLI entry point ----
if __name__ == "__main__":
    import sys

    print("[ORCHESTRATOR] Starting CLI...", flush=True)
    orch = CPIOrchestrator()

    if len(sys.argv) > 1:
        # price_vor mode
        vor_path = sys.argv[1]
        result = orch.price_vor(vor_path)
        print(json.dumps(asdict(result), ensure_ascii=False, indent=2, default=str),
              flush=True)
    else:
        # Quick test: price_single
        test = orch.price_single(
            "Кладка стен толщиной 510мм из КСЦ-190", "м3"
        )
        print(json.dumps(asdict(test), ensure_ascii=False, indent=2, default=str),
              flush=True)

    orch.close()
    print("[ORCHESTRATOR] Done.", flush=True)
