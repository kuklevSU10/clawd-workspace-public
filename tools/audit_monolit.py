"""
АУДИТ МОНОЛИТА — ЖК Муза
Анализ 176 позиций по 6 направлениям
"""
import json, sys, math, statistics
from collections import defaultdict
from datetime import date

sys.stdout = open(sys.stdout.fileno(), mode='w', encoding='utf-8', buffering=1)

with open(r'C:\Users\kuklev.d.s\clawd\tools\monolit_opus_review.json', encoding='utf-8') as f:
    data = json.load(f)

positions = data['positions']

out_lines = []
def p(s=''):
    out_lines.append(s)
    print(s, flush=True)

# ─────────────────────────────────────────────────
p(f"# АУДИТ МОНОЛИТА — ЖК МУЗА")
p(f"## Дата: {date.today()}")
p()

# ══════════════════════════════════════════════════
# ИТОГ (краткое)
# ══════════════════════════════════════════════════
p("## ИТОГ — ГЛАВНЫЕ НАХОДКИ")
p()

# ══════════════════════════════════════════════════
# НАПРАВЛЕНИЕ 1 — Аномалии объёмов
# ══════════════════════════════════════════════════
p("## 1. АНОМАЛИИ ОБЪЁМОВ")
p()

by_type = defaultdict(list)
for pos in positions:
    et = pos.get('element_type', 'unknown')
    qty = pos.get('qty', 0)
    if et != 'деформационный_шов':  # пропускаем м.п.
        by_type[et].append((pos, qty))

p("### 1.1 Статистика по типам конструктивов")
p()
p(f"{'Тип':<22} {'N':>4} {'Сред':>10} {'Медиана':>10} {'σ':>10} {'Мин':>10} {'Макс':>10}")
p("-" * 80)

anomalies = []
for et, items in sorted(by_type.items(), key=lambda x: -sum(v for _, v in x[1])):
    qtys = [v for _, v in items]
    n = len(qtys)
    if n == 0:
        continue
    mean = statistics.mean(qtys)
    med = statistics.median(qtys)
    sigma = statistics.stdev(qtys) if n > 1 else 0
    mn = min(qtys)
    mx = max(qtys)
    p(f"{et:<22} {n:>4} {mean:>10.2f} {med:>10.2f} {sigma:>10.2f} {mn:>10.2f} {mx:>10.2f}")
    
    # Аномалии
    for pos, qty in items:
        if sigma > 0:
            z = (qty - mean) / sigma
            if z > 2.0:
                anomalies.append(('БОЛЬШОЙ', z, pos, qty, mean, sigma))
            elif z < -1.5 and qty < 1.0:
                anomalies.append(('МАЛЫЙ', z, pos, qty, mean, sigma))
        if qty < 0.2:
            anomalies.append(('МИКРО', 0, pos, qty, mean, sigma))

p()
p("### 1.2 Аномальные объёмы (выбросы)")
p()
# Убираем дубли
seen = set()
for kind, z, pos, qty, mean, sigma in anomalies:
    key = pos['row']
    if key in seen:
        continue
    seen.add(key)
    flag = f"[{kind} z={z:.1f}]" if z != 0 else f"[{kind}]"
    p(f"  {flag} Строка {pos['row']} | {pos['code']} | {pos['name'][:70]} | {qty} м3 (ср={mean:.1f})")

# ══════════════════════════════════════════════════
# НАПРАВЛЕНИЕ 2 — Классы бетона
# ══════════════════════════════════════════════════
p()
p("## 2. КЛАССЫ БЕТОНА — ПРОВЕРКА СООТВЕТСТВИЯ")
p()

# Ожидаемые классы по типу и расположению
CONCRETE_RULES = {
    'плита_фундаментная': {'min': 30, 'max': 40, 'require_W': True,  'require_F150': True},
    'стена': {             'min': 25, 'max': 40, 'require_W': False, 'require_F150': False},
    'перекрытие': {        'min': 25, 'max': 35, 'require_W': False, 'require_F150': False},
    'колонна': {           'min': 25, 'max': 40, 'require_W': False, 'require_F150': False},
    'пилон': {             'min': 25, 'max': 40, 'require_W': False, 'require_F150': False},
    'балка': {             'min': 25, 'max': 35, 'require_W': False, 'require_F150': False},
    'лестница': {          'min': 20, 'max': 30, 'require_W': False, 'require_F150': False},
    'стена_парапет': {     'min': 20, 'max': 30, 'require_W': False, 'require_F150': False},
    'рампа': {             'min': 25, 'max': 35, 'require_W': False, 'require_F150': False},
}

concrete_issues = []
for pos in positions:
    cc = pos.get('concrete_class', '') or ''
    et = pos.get('element_type', '')
    if not cc or et == 'деформационный_шов':
        continue
    
    # Парсим класс: B40 F150 W6 → 40, F150, W6
    b_class = None
    has_w = 'W' in cc
    has_f150 = 'F150' in cc
    
    try:
        for part in cc.split():
            if part.startswith('В') or part.startswith('B'):
                b_class = int(''.join(c for c in part if c.isdigit()))
                break
    except:
        pass
    
    if b_class is None:
        continue
    
    rule = CONCRETE_RULES.get(et, {})
    if not rule:
        continue
    
    issues = []
    if b_class < rule.get('min', 0):
        issues.append(f"класс B{b_class} НИЖЕ нормы (мин B{rule['min']})")
    if b_class > rule.get('max', 999):
        issues.append(f"класс B{b_class} ВЫШЕ нормы (макс B{rule['max']}) — избыточно/дорого")
    if rule.get('require_W') and not has_w:
        issues.append("нет водонепроницаемости W — ОШИБКА для подземной конструкции!")
    if rule.get('require_F150') and not has_f150:
        issues.append("нет F150 — ОШИБКА для подземной конструкции!")
    
    if issues:
        for iss in issues:
            concrete_issues.append((pos, cc, iss))

if concrete_issues:
    p(f"{'Строка':>6} {'Код':<15} {'Тип':<20} {'Класс':<20} Проблема")
    p("-" * 100)
    for pos, cc, issue in concrete_issues:
        p(f"  {pos['row']:>6} {pos['code']:<15} {pos.get('element_type',''):<20} {cc:<20} ⚠️ {issue}")
else:
    p("  Критических нарушений не найдено")

# ══════════════════════════════════════════════════
# НАПРАВЛЕНИЕ 3 — Армирование
# ══════════════════════════════════════════════════
p()
p("## 3. АРМИРОВАНИЕ — ПЛОТНОСТИ")
p()

REBAR_RULES = {
    'плита_фундаментная': (100, 200, 140),
    'стена':              (150, 300, 210),
    'перекрытие':         (100, 200, 150),
    'колонна':            (150, 300, 220),
    'пилон':              (150, 300, 220),
    'балка':              (150, 300, 160),
    'лестница':           (80,  180, 130),
    'стена_парапет':      (80,  200, 120),
    'рампа':              (100, 200, 150),
}

rebar_issues = []
for pos in positions:
    et = pos.get('element_type', '')
    rd = pos.get('rebar_density_kg_m3')
    if rd is None or et == 'деформационный_шов':
        continue
    rule = REBAR_RULES.get(et)
    if not rule:
        continue
    mn, mx, norm = rule
    if rd < mn:
        rebar_issues.append(('НИЗКОЕ', pos, rd, mn, mx))
    elif rd > mx:
        rebar_issues.append(('ВЫСОКОЕ', pos, rd, mn, mx))

if rebar_issues:
    p(f"{'Строка':>6} {'Код':<15} {'Тип':<20} {'кг/м3':>7} {'Норма':>12} Оценка")
    p("-" * 90)
    for kind, pos, rd, mn, mx in rebar_issues:
        p(f"  {pos['row']:>6} {pos['code']:<15} {pos.get('element_type',''):<20} {rd:>7} {mn}-{mx} кг/м3  ⚠️ {kind}")
else:
    p("  Критических нарушений не найдено")

p()
p("### 3.1 Все позиции армирования по типам")
p()
for et, items in sorted(by_type.items()):
    rds = [pos.get('rebar_density_kg_m3') for pos, _ in items if pos.get('rebar_density_kg_m3')]
    if rds:
        p(f"  {et:<22}: {sorted(set(rds))}")

# ══════════════════════════════════════════════════
# НАПРАВЛЕНИЕ 4 — Дубликаты
# ══════════════════════════════════════════════════
p()
p("## 4. ДУБЛИКАТЫ И СТРУКТУРНЫЕ ПРОБЛЕМЫ")
p()

# По имени (без кода раздела)
name_groups = defaultdict(list)
for pos in positions:
    name_stripped = pos['name'].strip()
    name_groups[name_stripped].append(pos)

dups = [(name, poss) for name, poss in name_groups.items() if len(poss) > 1]
p(f"Позиций с одинаковым именем в разных секциях: {len(dups)}")
p()

# Дубли С РАЗНЫМ бетоном — это подозрительно
truly_suspicious = []
for name, poss in dups:
    concretes = set(pos.get('concrete_class', '') for pos in poss)
    sections = [pos.get('section', '') for pos in poss]
    if len(concretes) > 1:
        truly_suspicious.append((name, poss, concretes, sections))

p(f"Из них с РАЗНЫМИ классами бетона (подозрительно): {len(truly_suspicious)}")
p()
if truly_suspicious:
    for name, poss, concretes, sections in truly_suspicious[:15]:
        p(f"  Имя: {name[:80]}")
        for pos in poss:
            p(f"    → стр.{pos['row']} [{pos['section']}] {pos.get('concrete_class','')} {pos.get('qty','')} м3")
        p()

# Корпус 2 vs Корпус 1 разница
k1 = [p for p in positions if p.get('section') == 'Корпус1']
k2 = [p for p in positions if p.get('section') == 'Корпус2']
park = [p for p in positions if p.get('section') == 'Паркинг']
p(f"### 4.1 Диспропорция разделов")
p(f"  Паркинг: {len(park)} поз, {sum(p.get('qty',0) for p in park):.1f} м3")
p(f"  Корпус1: {len(k1)} поз, {sum(p.get('qty',0) for p in k1):.1f} м3")
p(f"  Корпус2: {len(k2)} поз, {sum(p.get('qty',0) for p in k2):.1f} м3")
p(f"  → Корпус2 в {len(k2)/max(len(k1),1):.1f}x больше Корпуса1 по количеству позиций")
p(f"  → Возможно: К2 выше/сложнее, или К1 — типовой, К2 — нетипичный")

# ══════════════════════════════════════════════════
# НАПРАВЛЕНИЕ 5 — Геометрия балок и колонн
# ══════════════════════════════════════════════════
p()
p("## 5. ГЕОМЕТРИЧЕСКИЕ АНОМАЛИИ")
p()

p("### 5.1 Балки — анализ сечений")
p()
beams = [(pos, qty) for pos, qty in by_type.get('балка', [])]
import re

def parse_beam_section(name):
    # Ищем паттерны: 400х30, 300x715, 250х50 и т.п.
    patterns = [
        r'(\d+)[хx×](\d+)мм',
        r'(\d+)[хx×](\d+)',
        r'шириной\s+(\d+).*?высотой\s+(\d+)',
        r'(\d+)/(\d+)',
    ]
    for pat in patterns:
        m = re.search(pat, name, re.IGNORECASE)
        if m:
            return int(m.group(1)), int(m.group(2))
    return None, None

p(f"{'Стр':>5} {'Код':<15} {'Сечение':>12} {'Объём':>8} {'Сечение м2':>12} Оценка")
p("-" * 80)
beam_issues = []
for pos, qty in beams:
    w, h = parse_beam_section(pos['name'])
    if w and h:
        ratio = max(w,h) / min(w,h) if min(w,h) > 0 else 0
        area_m2 = (w/1000) * (h/1000)
        flags = []
        if min(w,h) < 50:
            flags.append("ОШИБКА: сечение < 50мм!")
        if ratio > 10:
            flags.append(f"ПОДОЗРИТЕЛЬНО: соотношение сторон {ratio:.0f}:1")
        if qty < 0.1:
            flags.append("МИКРООБЪЁМ")
        flag_str = ' '.join(flags) if flags else 'OK'
        p(f"  {pos['row']:>5} {pos['code']:<15} {w}x{h}мм {qty:>8.3f} {area_m2:>12.4f} {flag_str}")
        if flags:
            beam_issues.append((pos, w, h, qty, flags))
    else:
        p(f"  {pos['row']:>5} {pos['code']:<15} {'?':>12} {qty:>8.3f} {'':>12} (не удалось распознать сечение)")

# ══════════════════════════════════════════════════
# НАПРАВЛЕНИЕ 6 — Финансовый риск
# ══════════════════════════════════════════════════
p()
p("## 6. ФИНАНСОВЫЙ РИСК (оценка бюджета)")
p()

PRICE_RANGES = {
    'плита_фундаментная': (35000, 45000),
    'стена':              (38000, 55000),
    'перекрытие':         (28000, 42000),
    'колонна':            (50000, 70000),
    'пилон':              (50000, 70000),
    'балка':              (45000, 65000),
    'лестница':           (45000, 60000),
    'стена_парапет':      (30000, 45000),
    'рампа':              (40000, 55000),
    'деформационный_шов': (15000, 25000),  # руб/м.п.
}

budget_items = []
total_min, total_max = 0, 0

p(f"{'Тип':<22} {'N':>4} {'Объём':>10} {'Мин (млн)':>12} {'Макс (млн)':>12}")
p("-" * 70)

for et, (price_min, price_max) in sorted(PRICE_RANGES.items(), key=lambda x: -sum(p.get('qty',0) for p in positions if p.get('element_type')==x[0])):
    et_pos = [p for p in positions if p.get('element_type') == et]
    if not et_pos:
        continue
    total_qty = sum(p.get('qty',0) for p in et_pos)
    bmin = total_qty * price_min / 1e6
    bmax = total_qty * price_max / 1e6
    total_min += bmin * 1e6
    total_max += bmax * 1e6
    p(f"  {et:<22} {len(et_pos):>4} {total_qty:>10.1f} {bmin:>12.1f} {bmax:>12.1f}")

p()
p(f"  ИТОГО ОЦЕНКА: {total_min/1e9:.2f} — {total_max/1e9:.2f} млрд руб")
p()

# ТОП-10 позиций по риску (объём × макс цена)
p("### 6.1 ТОП-10 позиций по финансовому риску")
p()

risk_items = []
for pos in positions:
    et = pos.get('element_type', '')
    qty = pos.get('qty', 0)
    pr = PRICE_RANGES.get(et)
    if pr and qty > 0:
        risk = qty * pr[1] / 1e6  # млн руб (макс оценка)
        risk_items.append((risk, pos, qty, pr))

risk_items.sort(reverse=True)
p(f"{'#':>3} {'Стр':>5} {'Код':<15} {'Объём':>8} {'Риск млн':>10} Наименование")
p("-" * 100)
for i, (risk, pos, qty, pr) in enumerate(risk_items[:10], 1):
    p(f"  {i:>3} {pos['row']:>5} {pos['code']:<15} {qty:>8.1f} {risk:>10.1f}  {pos['name'][:60]}")

# ══════════════════════════════════════════════════
# ИТОГ (краткое — вставляем после заголовка)
# ══════════════════════════════════════════════════
summary_lines = [
    "",
    "## ИТОГ — ГЛАВНЫЕ НАХОДКИ",
    "",
    f"**Всего позиций:** 176 WORK + 32 HEADER + 530 COMPONENT = 738 строк ВОРа",
    f"**Общий объём монолита:** 34,237 м3",
    f"**Оценочный бюджет:** {total_min/1e9:.2f}–{total_max/1e9:.2f} млрд руб",
    "",
    "### Критические ошибки (требуют уточнения у заказчика)",
]

if beam_issues:
    for pos, w, h, qty, flags in beam_issues:
        summary_lines.append(f"  - **ГЕОМЕТРИЯ:** стр.{pos['row']} {pos['code']} балка {w}x{h}мм — {' / '.join(flags)}")

if concrete_issues:
    for pos, cc, issue in concrete_issues[:5]:
        summary_lines.append(f"  - **БЕТОН:** стр.{pos['row']} {pos['code']} {cc} — {issue}")

if rebar_issues:
    for kind, pos, rd, mn, mx in rebar_issues[:5]:
        summary_lines.append(f"  - **АРМИР:** стр.{pos['row']} {pos['code']} {rd} кг/м3 — {kind} (норма {mn}-{mx})")

summary_lines.extend([
    "",
    f"### Структурные наблюдения",
    f"  - Корпус2 в {len(k2)/max(len(k1),1):.0f}x больше Корпуса1 — уточнить причину",
    f"  - {len(truly_suspicious)} пар позиций с одинаковым именем но разным классом бетона — это разные этажи/зоны?",
    f"  - 4 позиции деформационных швов (м.п.) — требуют специальной расценки",
    "",
])

# Записываем в файл
out_path = r'C:\Users\kuklev.d.s\clawd\tenders\muza_etap1\monolit\OPUS_AUDIT.md'
with open(out_path, 'w', encoding='utf-8') as f:
    # Заголовок уже в out_lines[0:3], вставляем summary после него
    f.write(out_lines[0] + '\n')  # # АУДИТ
    f.write(out_lines[1] + '\n')  # ## Дата
    f.write('\n')
    for sl in summary_lines:
        f.write(sl + '\n')
    # Остальной отчёт
    for line in out_lines[3:]:
        f.write(line + '\n')

print(f"\n✅ Записано в {out_path}")
