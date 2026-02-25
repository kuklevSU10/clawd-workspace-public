# CPI Etap 4: Test Results — price_single on 5 positions

Date: 2026-02-20

## Test Summary

| # | Category | Position | Unit | Total | Labour | Material | Secondary | Method | Conf | Color | Hist Med | Dev |
|---|----------|----------|------|-------|--------|----------|-----------|--------|------|-------|----------|-----|
| 1 | masonry | Кладка стен 510мм КСЦ-190 | м3 | 7,440 | 7,040 | 33 | 367 | full_calc | 0.63 | YELLOW | 7,040 | +6% |
| 2 | monolith | Бетонирование стен 200мм | м3 | 59,207 | 47,986 | 7,300 | 3,921 | full_calc | 0.77 | YELLOW | 47,986 | +23% |
| 3 | facade | Утепление фасада минватой 150мм | м2 | 978 | 300 | 588 | 90 | full_calc | 0.36 | RED | 396 | +147% |
| 4 | hvac | Монтаж воздуховодов оцинк. | м2 | 1,346 | 450 | 449 | 447 | full_calc | 0.36 | RED | 490 | +175% |
| 5 | electrical | Прокладка кабеля ВВГнг 3x2.5 | м | 182 | 38 | 133 | 11 | full_calc | 0.25 | RED | 48 | +280% |

## Key Findings

### What works (YELLOW/GREEN: 2 of 5)
- **Masonry (KSC-190):** 7,440 rub/m3. Labour dominates (95%). Historical 7,040 rub. Dev +6%. Confidence 0.63.
- **Monolith (walls 200mm):** 59,207 rub/m3. Labour 48K + concrete 7.3K + reinforcement etc. Dev +23%. Confidence 0.77.

### Structural issue persists (RED: 3 of 5)
Same root cause as Etap 3: AVR stores **labour-only** prices, our calculator adds materials on top.

- **Facade:** Labour=300, but mineral wool=588 rub/m2 on top. AVR says 396 total = labour only. Dev +147%.
- **HVAC:** Labour=450, steel duct material=449. AVR says 490 = labour. Dev +175%.
- **Electrical:** Labour=38, cable=133 rub/m. AVR says 48 = labour. Dev +280%.

### Calculated prices are realistic
The TOTAL prices (labour + material) make market sense:
- Facade insulation 150mm: 978 rub/m2 (market: 800-1200)
- Duct installation: 1,346 rub/m2 (market: 1000-2000)
- Cable installation: 182 rub/m (market: 100-300)

### Performance
Average: ~9 sec per position (dominated by LLM decomposition, ~7s each).
Cached positions would be ~0.1s (DB search only).

## Flags and Warnings
| # | Flags | Warnings |
|---|-------|----------|
| 1 | - | - |
| 2 | WIDE_PRICE_RANGE | WIDE_PRICE_RANGE |
| 3 | EXTREME_DEVIATION, WIDE_PRICE_RANGE | SECONDARY_CAPPED, WIDE_PRICE_RANGE |
| 4 | EXTREME_DEVIATION | - |
| 5 | EXTREME_DEVIATION, WIDE_PRICE_RANGE | SECONDARY_CAPPED, WIDE_PRICE_RANGE |

## Conclusion
- **Pipeline works end-to-end:** Decompose -> Search -> Calculate -> Validate -> Report
- **100% pricing coverage** (all 5 positions priced via full_calc)
- **Validation improvement needed:** Compare labour-only where AVR is labour-only
- **Ready for Etap 5** (real VOR testing with calibration)
