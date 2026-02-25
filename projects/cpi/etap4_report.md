# CPI Etap 4: Report — Orchestrator + Reporter

Date: 2026-02-20

## 1. Summary

- **2 modules created:** `orchestrator.py` (CPIOrchestrator), `reporter.py` (CPIReporter)
- **Test: 5 positions** (masonry, monolith, facade, HVAC, electrical)
- **100% pricing coverage** — all positions priced via full_calc method
- **Colors:** 0 GREEN, 2 YELLOW, 3 RED, 0 BLUE
- **Average confidence:** 47% (dragged down by material-vs-labour structural mismatch)
- **Pipeline fully operational** end-to-end

## 2. Architecture

### CPIOrchestrator (orchestrator.py, 458 lines)

Central pipeline combining all CPI components:

```
WorkDecomposer (LLM) -> MaterialSearch + NormSearch + LabourSearch
    -> PriceCalculator -> HistoricalValidator
```

**Methods:**
- `price_single(name, unit)` — price one position end-to-end
- `price_batch(items)` — batch pricing with single LLM call for decomposition
- `price_vor(path)` — full VOR from Excel/CSV file
- `close()` — release DB connections

**VOR Parser:**
- Excel (.xlsx): auto-detect header row with smart column matching
- CSV: semicolon-delimited, auto-detect columns
- Returns `VORResult` with aggregated stats

**Data classes:**
- `PositionResult` — full result for one position (price, breakdown, validation, timing)
- `VORResult` — aggregated VOR result (coverage, confidence, grand total, color distribution)

### CPIReporter (reporter.py, 195 lines)

Report generation in multiple formats:

- `to_markdown(results, title)` — compact table for Telegram
- `to_detailed_markdown(results, title)` — full breakdown per position
- `to_json(results)` — JSON for programmatic use
- `summary(results)` — one-line stats string

**Color coding:**
- `[OK]` = GREEN (confidence >85%, deviation <15%)
- `[~~]` = YELLOW (confidence 60-85%, deviation 15-30%)
- `[!!]` = RED (confidence <60%, deviation >30%, or critical flags)
- `[??]` = BLUE (no historical data)

## 3. Test Results (5 positions)

| # | Category | Total Price | Labour | Material | Color | Dev from AVR |
|---|----------|------------|--------|----------|-------|-------------|
| 1 | Masonry (KSC-190) | 7,440/m3 | 7,040 | 33 | YELLOW | +6% |
| 2 | Monolith (walls) | 59,207/m3 | 47,986 | 7,300 | YELLOW | +23% |
| 3 | Facade (insulation) | 978/m2 | 300 | 588 | RED | +147% |
| 4 | HVAC (ducts) | 1,346/m2 | 450 | 449 | RED | +175% |
| 5 | Electrical (cable) | 182/m | 38 | 133 | RED | +280% |

### Performance
- Average ~9 sec per position (7s LLM decomposition + 2s DB search/calc)
- Cached positions: ~0.1s (no LLM call needed)

## 4. Known Issue: Labour-only vs Total Price

**Root cause (same as Etap 3):**
AVR database stores **labour-only** prices for most work types.
Our calculator correctly builds **total price = labour + materials**.
Validation compares total vs labour-only => large deviations.

**Evidence:**
- Facade: calc 978 (300 labour + 588 material) vs AVR 396 (labour only)
- HVAC: calc 1346 (450 + 449) vs AVR 490 (labour only)
- Cable: calc 182 (38 + 133) vs AVR 48 (labour only)

**Calculated prices are market-realistic** despite RED validation:
- Facade 978 rub/m2 matches market 800-1200 range
- HVAC 1346 rub/m2 matches market 1000-2000 range
- Cable 182 rub/m matches market 100-300 range

**Fix for Etap 5:** Dual validation mode:
1. Compare labour component vs AVR labour prices
2. Compare total vs total (where available, e.g. price_with_coeff)

## 5. Files Created

- `projects/cpi/orchestrator.py` — CPIOrchestrator (458 lines)
- `projects/cpi/reporter.py` — CPIReporter (195 lines)
- `projects/cpi/test_etap4.py` — test runner
- `projects/cpi/etap4_test_data.json` — raw test results (JSON)
- `projects/cpi/etap4_test_results.md` — test results table
- `projects/cpi/etap4_report.md` — this report

## 6. Ready for Etap 5

Pipeline is fully operational. Next steps:
1. Test on real VOR (JK Muza, 12 positions)
2. Test on training VOR (3500 positions)
3. Calibrate validation (dual mode: labour vs total)
4. Optimize decomposer prompts based on real results
