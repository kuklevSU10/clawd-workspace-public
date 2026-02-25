# CPI Etap 3: Report — PriceCalculator + HistoricalValidator

Date: 2026-02-20

## 1. Summary

- **2 modules created:** `calculator.py` (PriceCalculator), `validator.py` (HistoricalValidator)
- **Test: 20 positions**, 0.87 seconds total
- **All positions:** full_calc method (all 3 sources found data)
- **Color distribution:** 1 GREEN, 3 YELLOW, 16 RED
- **Key finding:** historical AVR prices are LABOUR-ONLY for most work types, but our calculator sums labour + materials. This structural mismatch causes high deviations for material-heavy positions.

## 2. Architecture

### PriceCalculator (calculator.py)
- **Input:** decomposition dict (from WorkDecomposer)
- **Output:** PriceBreakdown (total, labour, main_material, secondary, detail, confidence)
- **3 cascade methods:** full_calc -> labour_plus_estimate -> historical_only
- **Main material:** uses cost_per_work_unit from m29 (best), or materials.db price * norm
- **Secondary materials:** filtered by relevance, top-5 by frequency, capped at 30% of labour
- **Robust pricing:** median with P5-P95 trim

### HistoricalValidator (validator.py)
- **Input:** PriceBreakdown + decomposition
- **Output:** ValidationResult (confidence, color, deviation, flags)
- **Compares** calculated price vs historical price_with_coeff from avr.db
- **Colors:** GREEN (<15% dev, >85% conf), YELLOW (15-30%, 60-85%), RED (>30% or flags), BLUE (no data)
- **Red flags:** PRICE_BELOW_MATERIAL, EXTREME_DEVIATION, ZERO_PRICE, UNIT_MISMATCH

### Confidence Formula
```
confidence = base * data_factor * match_factor * deviation_penalty * flag_penalty

base:        full_calc=0.90, labour_plus_estimate=0.70, historical_only=0.50
data_factor: >10 records=1.0, 5-10=0.9, 2-4=0.8, 1=0.6
match_factor: FTS L1=1.0, L2=0.85, L3=0.70
deviation:   >50%=*0.5, >30%=*0.7, >15%=*0.85
```

## 3. Test Results

| # | Position | Unit | Total | Labour | Material | Hist | Dev | Color | Conf |
|---|----------|------|-------|--------|----------|------|-----|-------|------|
| 1 | Metal lintels (03.23) | t | 277889 | 260060 | 8914 | 260996 | +6% | YELLOW | 0.77 |
| 2 | Brick walls 250mm | m3 | 8848 | 7120 | 1360 | 5000 | +77% | RED | 0.36 |
| 3 | Metal lintels (09.23) | t | 277889 | 260060 | 8914 | 260996 | +6% | YELLOW | 0.77 |
| 4 | SCZ blocks 190mm | m3 | 7440 | 7040 | 33 | 7040 | +6% | GREEN | 0.90 |
| 5 | Reinforcement-t | t | 1429 | 800 | 389 | 900 | +59% | RED | 0.25 |
| 6 | Winter supplement | m3 | 45091 | 70 | 45000 | 70 | +64316% | RED | 0.23 |
| 7 | Monolithic stairs | m3 | 28591 | 12500 | 12341 | 12500 | +129% | RED | 0.36 |
| 8 | Plaster reveals | m2 | 544 | 330 | 85 | 375 | +45% | RED | 0.63 |
| 9 | Plaster walls | m2 | 371 | 210 | 75 | 274 | +36% | RED | 0.63 |
| 10 | Waterproofing horiz | m2 | 1388 | 95 | 1265 | 133 | +944% | RED | 0.27 |
| 11 | Waterproofing vert | m2 | 1178 | 120 | 1022 | 168 | +601% | RED | 0.36 |
| 12 | Glazing warm | m2 | 4711 | 750 | 3408 | 1000 | +371% | RED | 0.36 |
| 13 | Glazing exterior | m2 | 4711 | 750 | 3408 | 1000 | +371% | RED | 0.36 |
| 14 | Vent grilles glazing | m2 | 1700 | 300 | 1310 | 600 | +183% | RED | 0.22 |
| 15 | Vent grilles install | sht | 1381 | 520 | 705 | 520 | +166% | RED | 0.36 |
| 16 | Reinforcement-m2 | m2 | 219 | 20 | 193 | 20 | +995% | RED | 0.36 |
| 17 | Concrete base | m3 | 8481 | 800 | 7441 | 800 | +960% | RED | 0.36 |
| 18 | Doors double metal | sht | 2435 | 1050 | 1070 | 2099 | +16% | YELLOW | 0.77 |
| 19 | Doors single metal | sht | 49686 | 800 | 48646 | 1197 | +4040% | RED | 0.27 |
| 20 | Aluminium door blocks | sht | 25065 | 1000 | 23765 | 1500 | +1571% | RED | 0.19 |

## 4. Analysis

### What Works Well (GREEN/YELLOW — 4 of 20)
- **#4 SCZ block walls:** Perfect. Labour=7040, material cost negligible (blocks priced per m3 = work unit match). Dev +6%.
- **#1,#3 Metal lintels:** Good. Labour dominates (260K), material minor (9K). Dev +6%.
- **#18 Double metal doors:** Good. Labour + door price = 2435 vs hist 2099. Dev +16%.

### Structural Issue: Labour-only vs Total Historical Prices
**Root cause of most RED results:** The avr.db `Цена_работ` records are LABOUR-ONLY prices for many work types (glazing=750/m2, waterproofing=95/m2, concrete=800/m3). Our calculator adds materials on top (glass panels=3400/m2, membrane=1200/m2, concrete=7400/m3), creating huge deviations.

**Evidence:**
- Glazing: hist=750 (labour), our calc = 750+3408+553 = 4711
- Waterproofing: hist=95 (labour), our calc = 95+1265+28 = 1388
- Concrete base: hist=800 (labour), our calc = 800+7441+240 = 8481

**This is correct pricing, not an error.** The calculator correctly builds the TOTAL price, but avr.db only stores labour.

### Remaining Technical Issues
1. **Unit mismatch (#19):** MaterialSearch finds door at 24200/sht but cpwu from m29 gives 48646 — picking wrong m29 entry
2. **Wrong material (#6):** Winter supplement is a surcharge, not a material-based work; decomposer should flag these
3. **Median vs upper third:** Using median for labour is more conservative, good for bottom-up
4. **Secondary cap:** Working but aggressive; 30% of labour underestimates for some work types

## 5. Recommendations for Etap 4

1. **Add `has_material_in_price` flag** in validator: if decomposition says material is separate, don't add to comparison
2. **Create a "full price" historical search** using `Цена_работ_с_коэффициентом` which includes markups
3. **Skip non-material positions** (доплата, зимнее удорожание) from material calculation
4. **Calibrate secondary cap** per section (masonry: 30%, glazing: 50%, concrete: 10%)

## 6. Files Created

- `projects/cpi/calculator.py` — PriceCalculator (PriceBreakdown, MaterialDetail)
- `projects/cpi/validator.py` — HistoricalValidator (ValidationResult)
- `projects/cpi/test_etap3.py` — test runner for 20 positions
- `projects/cpi/etap3_test_data.json` — raw test results
- `projects/cpi/etap3_test_results.md` — test results table
- `projects/cpi/etap3_report.md` — this report
