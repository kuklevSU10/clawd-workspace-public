# CPI Etap 5.2: Analiz rezultatov testa na ZhK Muza (12 pozicij kladki)

## Obshchaya statistika

| Metrika | Znachenie |
|---------|-----------|
| Vsego pozicij | 12 |
| Rasceneno | 12 (100%) |
| Srednyaya uverennost | 45% |
| GREEN [OK] | 3 (25%) |
| YELLOW [~~] | 1 (8%) |
| RED [!!] | 8 (67%) |
| BLUE [??] | 0 (0%) |
| Vremya | 0.7s (keshirovannaya dekompoziciya) |

## Podetalnyi analiz kazhdoj pozicii

### #1: Peregorodki iz kirpicha tolshch. 120 mm
- Cena: 12,237 rub/m2 | Conf: 25% | Color: RED
- Labour: 1,500 (12%) | Main mat: 10,287 (84%) | Secondary: 450 (4%)
- Istoricheskaya mediana: 1,593 rub/m2 (n=657) | Otklon: +668%
- Flags: EXTREME_DEVIATION
- PROBLEMA: Norma raskhoda kirpicha = 610 sht/m2 (!!). Eto norma dlya m3, ne m2.
  Pri tolshchine 120mm norma dolzhna byt ~50 sht/m2. Calculator ne uchel edinitsu izmeneniya.
- Root cause: norm_level=4 (glubokij poisk) — nashel normu dlya m3, primenyal k m2.

### #2: Polnotelyi vlagostojkij blok 80 mm (PGP)
- Cena: 1,911 rub/m2 | Conf: 65% | Color: YELLOW
- Labour: 1,500 (78%) | Main mat: 33 (2%) | Secondary: 378 (20%)
- Istoricheskaya mediana: 1,593 rub/m2 (n=657) | Otklon: +20%
- Flags: WIDE_PRICE_RANGE
- OCENKA: Cena adekvatnaya! 1,911 rub/m2 za PGP 80mm blizka k rynku (1,500-2,500 rub/m2).
  No material cost = 33 rub — yavno zanizhena (PGP block stoit ~200-400 rub/m2).
  Labour dominates — eto normal'no, no material dolzhen byt ~15-25% ot obshchej ceny.

### #3: Gazobeton 200mm (vnutrennie steny) — 1 etazh
- Cena: 683 rub/m2 | Conf: 90% | Color: GREEN
- Labour: 500 (73%) | Main mat: 33 (5%) | Secondary: 150 (22%)
- Istoricheskaya mediana: 720 rub/m2 (n=93) | Otklon: -5%
- Flags: net
- OCENKA: Otlichnoe sovpadenie! 683 vs 720 median = vsego -5%. No material cost = 33 rub
  slishkom nizok. Gazobeton 200mm stoit ~600-800 rub/m2 za bloki + kleij.
  Paradoks: cena pravilnaya, no sostav nepravilnyj (labour 73% vmesto ~35-40%).

### #4: Gazobeton 200mm (naruzhnye steny) — 1 etazh
- Cena: 683 rub/m2 | Conf: 90% | Color: GREEN
- Identichno #3 — ta zhe dekompoziciya, tot zhe poisk.
- OCENKA: Adekvatnaya cena. Toj zhe problema s nizkim material cost.

### #5: Gazobeton 150mm (peregorodki)
- Cena: 6,940 rub/m2 | Conf: 21% | Color: RED
- Labour: 500 (7%) | Main mat: 6,290 (91%) | Secondary: 150 (2%)
- Istoricheskaya mediana: 1,036 rub/m2 (n=9) | Otklon: +570%
- Flags: PRICE_BELOW_MATERIAL, EXTREME_DEVIATION
- PROBLEMA: Material cost = 6,290 rub/m2. Eto cena KUBOMETRA blokov (~6,180 rub/m3),
  primenennaya kak cena za m2. Norm = 1.018 m3/m2 — eto znachit calculator schitaet
  chto na 1 m2 steny nuzhno 1 m3 betona (absurd dlya 150mm tolshchiny).
- Root cause: Norma ne uchityvaet tolshchinu. Pravilnaya norma = 0.15 m3/m2.
  Eto glavnaya oshibka norm_search: ne fil'truet po tolshchine.

### #6: Gazobeton 100mm (peregorodki)
- Cena: 6,940 rub/m2 | Conf: 21% | Color: RED
- Identichno #5. Ta zhe norma 1.018 m3/m2 vmesto 0.10 m3/m2.
- PROBLEMA: Tochno ta zhe — norma ne uchityvaet tolshchinu bloka.

### #7: Gazobeton D600 250mm (deformacionnyj shov)
- Cena: 813 rub/m2 | Conf: 23% | Color: RED
- Labour: 600 (74%) | Main mat: 33 (4%) | Secondary: 180 (22%)
- Istoricheskaya mediana: 2,350 rub/m2 (n=9) | Otklon: -65%
- Flags: EXTREME_DEVIATION, WIDE_PRICE_RANGE
- PROBLEMA: Material cost = 33 rub — norma = 0.005 m3/m2 (slishkom nizkaya).
  Dlya 250mm tolshchiny norma dolzhna byt 0.25 m3/m2.
  Labour level=3 (glubokij poisk) — nashel ne tochnyj analog.

### #8: Betonnyj kamen' KSR 190mm (mezhkvartirnye steny)
- Cena: 5,328 rub/m2 | Conf: 57% | Color: RED (no pochti yellow!)
- Labour: 3,600 (68%) | Main mat: 1,360 (26%) | Secondary: 367 (7%)
- Istoricheskaya mediana: 5,000 rub/m2 (n=6) | Otklon: +7%
- Flags: net
- OCENKA: Khoroshij rezul'tat! 5,328 vs 5,000 = +7%. Cena adekvatnaya.
  Red tol'ko iz-za nizkogo historical count (n=6) i labour_level=5.
  Material cost 1,360 rub — razumno dlya KSR blokov (101.5 rub/sht * 13.4 sht/m2).

### #9: Gazobeton 100mm (zashivka shakht)
- Cena: 6,940 rub/m2 | Conf: 21% | Color: RED
- Identichno #5/#6. Ta zhe oshibka normy.

### #10: Gazobeton 150mm (peregorodki, 2+ etazhi)
- Cena: 6,940 rub/m2 | Conf: 21% | Color: RED
- Identichno #5. Ta zhe oshibka normy.

### #11: Gazobeton 200mm (naruzhnye steny K1, 2+ etazhi)
- Cena: 683 rub/m2 | Conf: 90% | Color: GREEN
- Identichno #3/#4. Khoroshij rezul'tat.

### #12: Shakhty (Gazobeton 200)
- Cena: 6,616 rub/m2 | Conf: 23% | Color: RED
- Labour: 335 (5%) | Main mat: 6,180 (93%) | Secondary: 100 (2%)
- Istoricheskaya mediana: 600 rub/m2 (n=21) | Otklon: +1003%
- Flags: PRICE_BELOW_MATERIAL, EXTREME_DEVIATION, WIDE_PRICE_RANGE
- PROBLEMA: Material cost = 6,180 rub — opyat cena kubometra primenena k m2.
  Dlya 200mm tolshchiny pravilnaya norma = 0.20 m3/m2 = ~1,236 rub/m2.

---

## Gruppirovka problem

### Korrektno rascenennye pozicii (5 iz 12 = 42%)
| # | Poziciya | Cena | Mediana | Otklon | Kachestvo |
|---|---------|------|---------|--------|-----------|
| 2 | PGP blok 80mm | 1,911 | 1,593 | +20% | Khoroshee |
| 3 | Gazobeton 200mm (vnut) | 683 | 720 | -5% | Otlichnoe |
| 4 | Gazobeton 200mm (nar) | 683 | 720 | -5% | Otlichnoe |
| 8 | KSR 190mm | 5,328 | 5,000 | +7% | Khoroshee |
| 11 | Gazobeton 200mm (2+) | 683 | 720 | -5% | Otlichnoe |

### Problemnye pozicii (7 iz 12 = 58%)
| # | Poziciya | Cena | Mediana | Otklon | Prichina |
|---|---------|------|---------|--------|---------|
| 1 | Kirpich 120mm | 12,237 | 1,593 | +668% | Norma m3 primenena k m2 |
| 5 | Gazobeton 150mm | 6,940 | 1,036 | +570% | Norma ne uchityvaet tolshchinu |
| 6 | Gazobeton 100mm | 6,940 | 1,036 | +570% | Norma ne uchityvaet tolshchinu |
| 7 | Gazobeton D600 250mm | 813 | 2,350 | -65% | Slishkom nizkaya norma materiala |
| 9 | Gazobeton 100mm (shakhty) | 6,940 | 1,036 | +570% | Norma ne uchityvaet tolshchinu |
| 10 | Gazobeton 150mm (2+) | 6,940 | 1,036 | +570% | Norma ne uchityvaet tolshchinu |
| 12 | Shakhty Gazobeton 200 | 6,616 | 600 | +1003% | Norma ne uchityvaet tolshchinu |

---

## Root Cause Analiz

### Glavnaya problema: NORMA RASKHODA MATERIALA (7 iz 7 problem)

Vsye 7 problemnykh pozicij imeyut odnu i tu zhe root cause:

**Norm search vozvrashchaet normu v m3/m3 (kubometri materiala na kubometr kladki),
a calculator primenyaet yeyo kak m3/m2 (kubometri materiala na kvadratnyj metr steny).**

Primer:
- Gazobeton: norma iz m29.db = ~1.0 m3/m3 (normal'no — na 1 m3 kladki nuzhno ~1 m3 blokov)
- No dlya pozicii v m2 s tolshchinoj 150mm nuzhno: 1.0 * 0.15 = 0.15 m3/m2
- Calculator ne delayet eto umnozheniye na tolshchinu

### Vtorichnaya problema: MATERIAL PRICE LOOKUP

Dlya pozicij #3, #4, #7, #11 material cost = 33 rub/m2 (ochen' nizko).
Eto proishodit potomu chto:
- unit_price = 6,180 rub/m3 (pravilno)
- norm = 0.005 m3/m2 (ochen' malo)
Prichina: pri nizkoj norme (norm_level=1) calculator beret minimalnyye normy,
kotorye mogut byt dlya drugogo tipa raboty.

---

## Rekomendacii po kalibrovke

### 1. [CRITICAL] Konversiya norm m3 -> m2 cherez tolshchinu
```python
# V calculator.py, posle polucheniya normy:
if unit == "m2" and decomp.get("parameters", {}).get("thickness_mm"):
    thickness_m = decomp["parameters"]["thickness_mm"] / 1000
    # Esli norma v m3/m3 — konvertirovat v m3/m2
    if norm > 0.5:  # Veroyatno norma v m3/m3
        norm = norm * thickness_m
```

### 2. [HIGH] Validaciya normy materiala po zdravomu smyslu
- Dlya kladki: norma materiala (m3) dolzhna byt blizka k tolshchine (m)
- Esli norma > 0.5 m3/m2 pri tolshchine < 300mm — flag "SUSPICIOUS_NORM"

### 3. [MEDIUM] Uluchshit' matching istoricheskikh dannykh
- Poziciya #8 (KSR) poluchila conf=57% hotya otkloneniye vsego +7%
- Prichina: labour_level=5 (ochen' glubokij poisk). Nuzhno uluchshit' FTS termy.

### 4. [LOW] Razdelit' GREEN na "real green" i "accidental green"
- Pozicii #3, #4, #11 — GREEN (90%) no material cost = 33 rub (2-5% ot ceny)
- Eto "sluchajnyj" GREEN: cena sovpala s medianoj potomu chto labour dominates
  i labour nayden pravilno, no material cost nepravilnyj

---

## Vyvody

1. **Pokrytiye 100%** — vsye 12 pozicij rasceneny, ni odnogo sboya
2. **Tochnost 42%** — 5 iz 12 pozicij adekvatny (otkloneniye < 25%)
3. **Glavnaya problema odna** — konversiya edinits norm (m3 vs m2 s uchetom tolshchiny)
4. **Fix etoj problemy mozhet ispravit' 7 pozicij** — potencial'naya tochnost' do ~90%
5. **Vremya raboty 0.7s** (cache) / ~65s (pervyj zapusk) — otlichnaya proizvoditel'nost'
