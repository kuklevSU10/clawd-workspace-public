# CPI Etap 2: Report

Date: 2026-02-19

## 1. Summary

- **3 search modules** created: MaterialSearch, NormSearch, LabourSearch
- **Total test time:** 0.47s for 20 positions
- **Material search:** 20/20 found (100%)
- **Norm search:** 20/20 found (100%)
- **Labour search:** 20/20 found (100%)

## 2. Architecture

Each searcher implements a cascade of 3 levels:
1. **FTS5 exact** - primary search term (AND match)
2. **FTS5 partial** - fallback search terms (OR match)
3. **LIKE fallback** - keyword substring search

### 2.1 MaterialSearch (material_search.py)
- DB: materials.db (82K rows)
- FTS: materials_fts (Nomenklatura, Supplier, Group)
- Aggregation: median of non-zero prices
- Unit filter: optional, filters after search
- Returns: MaterialResult (median, min, max, count, suppliers)

### 2.2 NormSearch (norm_search.py)
- DB: m29.db (93K rows)
- FTS: m29_fts (Vid_rabot, Naimenovanie_materiala)
- Groups results by material name
- Returns: NormResult with list of NormItem (material + norm)

### 2.3 LabourSearch (labour_search.py)
- DB: avr.db (147K rows)
- FTS: avr_fts (Vid_rabot, Material, Razdel_smety)
- Aggregation: upper third (P67-P100) of non-zero prices
- Excludes anomalies (>P99)
- Returns: LabourResult (recommended, median, min, max)

## 3. Cascade Level Distribution

| Searcher | Level 1 (exact) | Level 2 (partial) | Level 3+ (LIKE) |
|---|---|---|---|
| Material | 19 | 0 | 1 |
| Norm | 20 | 0 | 0 |
| Labour | 18 | 1 | 1 |

## 4. Key Observations

### Strengths:
- 100% hit rate across all 3 searchers
- Average query time ~23ms per position (all 3 searches)
- FTS5 prefix search works well with Cyrillic terms
- Cascade rarely needed (most hits at Level 1)

### Issues to address in Etap 3:
- Material unit mismatch: search returns "sht" but position needs "m3" (need norm conversion)
- Some material prices have very wide ranges (need outlier filtering)
- Norm search returns many secondary materials (need relevance ranking)
- Labour P67 may be too aggressive for some work types

## 5. Files Created

- `projects/cpi/material_search.py` - MaterialSearch class
- `projects/cpi/norm_search.py` - NormSearch class
- `projects/cpi/labour_search.py` - LabourSearch class
- `projects/cpi/etap2_test_results.md` - detailed test results
- `projects/cpi/etap2_test_data.json` - raw test data
- `projects/cpi/etap2_report.md` - this report

## 6. Ready for Etap 3

All 3 searchers tested and operational. Ready for PriceCalculator + HistoricalValidator.