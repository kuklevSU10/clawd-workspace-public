"""
Строим JSON со всеми строками расценки монолита.
Каждая позиция → 3 пакета (опалубка + армирование + бетонирование).
"""
import json, sys
sys.stdout = open(sys.stdout.fileno(), mode='w', encoding='utf-8', buffering=1)

with open(r'C:\Users\kuklev.d.s\clawd\tools\monolit_opus_review.json', encoding='utf-8') as f:
    data = json.load(f)

positions = data['positions']

# K_опалубки (м2 опалубки / м3 бетона)
K_OPL = {
    'плита_фундаментная': 3.5,
    'перекрытие':         5.5,
    'стена':              10.0,
    'стена_парапет':      10.0,
    'колонна':            10.0,
    'пилон':              10.0,
    'балка':               8.0,
    'лестница':            7.0,
    'рампа':               5.5,
    'деформационный_шов':  0.0,   # не считаем
}

rows = []   # [{row_type, col_F, data...}, ...]

def add_row(row_type, col_e, col_f, name, unit, qty, price_per_unit=None, note=''):
    rows.append({
        'row_type':      row_type,     # 'заказчик' | 'раб' | 'мат'
        'col_e':         col_e,        # '' | 'основ' | 'вспом'
        'col_f':         col_f,        # 'Заказчик' | 'раб' | 'мат'
        'name':          name,
        'unit':          unit,
        'qty':           round(qty, 3) if qty else '',
        'price':         round(price_per_unit, 2) if price_per_unit else '',
        'note':          note,
    })

section_prev = None

for pos in positions:
    et   = pos.get('element_type', '')
    sect = pos.get('section', '')
    name = pos['name']
    qty  = pos.get('qty', 0) or 0
    unit = pos.get('unit', 'м3')
    cc   = pos.get('concrete_class', '') or ''
    rd   = pos.get('rebar_density_kg_m3') or 140  # кг/м3
    thickness = pos.get('thickness_mm') or 0

    # Пропускаем деф.швы (единица м.п. — отдельная логика)
    if et == 'деформационный_шов':
        add_row('заказчик', '', 'Заказчик',
                name, 'м.п.', qty,
                note='Деформационный шов — требует отдельной расценки')
        continue

    k_opl = K_OPL.get(et, 5.0)

    # ── ЗАКАЗЧИК ──
    add_row('заказчик', '', 'Заказчик', name, unit, qty)

    # ══ ПАКЕТ 1: ОПАЛУБКА ══
    vol_opl = round(qty * k_opl, 2)
    opl_work_name = f'Монтаж и демонтаж инвентарной опалубки ({et}, k={k_opl} м2/м3)'
    add_row('раб', '', 'раб', opl_work_name, 'м2', vol_opl)
    # Материалы опалубки
    add_row('мат', 'основ', 'мат', 'Опалубка инвентарная (аренда)', 'м2', vol_opl)
    add_row('мат', 'вспом', 'мат', 'Смазка опалубочная (кг)', 'кг', round(vol_opl * 0.3, 2))
    add_row('мат', 'вспом', 'мат', 'Элементы крепления (стяжки, подпорки)', 'компл', round(vol_opl * 0.15, 2))

    # ══ ПАКЕТ 2: АРМИРОВАНИЕ ══
    vol_reb = round(qty * rd / 1000, 3)   # тонны
    reb_work_name = f'Вязка арматурного каркаса ({et}, К арм.={rd} кг/м3)'
    add_row('раб', '', 'раб', reb_work_name, 'тн', vol_reb)
    # Материалы армирования
    add_row('мат', 'основ', 'мат', 'Арматура А500С d12-25 (тн)', 'тн', vol_reb)
    add_row('мат', 'вспом', 'мат', 'Проволока вязальная 1.2мм (кг)', 'кг', round(vol_reb * 8, 2))
    add_row('мат', 'вспом', 'мат', 'Фиксаторы защитного слоя (шт)', 'шт', round(vol_opl * 8, 0))

    # ══ ПАКЕТ 3: БЕТОНИРОВАНИЕ ══
    bet_work_name = f'Бетонирование монолитных конструкций ({et})'
    # Коэффициент потерь/запаса бетона
    k_bet = 1.02  # 2% запас
    vol_bet_mat = round(qty * k_bet, 3)
    add_row('раб', '', 'раб', bet_work_name, 'м3', qty)
    # Материалы бетонирования
    bet_grade = cc if cc else 'Бетон В25 F100'
    add_row('мат', 'основ', 'мат', f'{bet_grade} (м3)', 'м3', vol_bet_mat)
    add_row('мат', 'вспом', 'мат', 'Пластификатор (кг)', 'кг', round(qty * 2.5, 2))
    add_row('мат', 'вспом', 'мат', 'Уход за бетоном (укрывной материал) (м2)', 'м2', round(qty * 2.0, 2))

print(f'Сгенерировано строк: {len(rows)}')
print(f'  Заказчик: {sum(1 for r in rows if r["row_type"]=="заказчик")}')
print(f'  Раб:      {sum(1 for r in rows if r["row_type"]=="раб")}')
print(f'  Мат:      {sum(1 for r in rows if r["row_type"]=="мат")}')

out = {
    'total_rows': len(rows),
    'positions_count': len(positions),
    'rows': rows
}
with open(r'C:\Users\kuklev.d.s\clawd\tools\monolit_sheet_rows.json', 'w', encoding='utf-8') as f:
    json.dump(out, f, ensure_ascii=False, indent=2)

print('Saved: tools/monolit_sheet_rows.json')
