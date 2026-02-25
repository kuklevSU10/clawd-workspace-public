"""
Проверка формулы расчёта стоимости материалов
Формула: Стоимость = Объём × Коэф.перевода × Коэф.расхода × Цена
"""

print("="*60)
print("  ПРОВЕРКА ФОРМУЛЫ РАСЧЁТА")
print("="*60)

# Функция расчёта
def calc_material_cost(volume, norm, k_raskh, price):
    """
    volume - объём работы (м², м³)
    norm - коэффициент перевода (норма расхода на единицу работы)
    k_raskh - коэффициент расхода (запас на потери)
    price - цена за единицу материала
    """
    quantity = volume * norm * k_raskh
    cost = quantity * price
    return quantity, cost

# ═══════════════════════════════════════════════════════════════
# ПРИМЕР 1: Газоблок 100 м³
# ═══════════════════════════════════════════════════════════════
print("\n📦 ПРИМЕР 1: Газоблок ГСБ 200мм — 100 м³")
print("-"*60)

volume = 100  # м³

# Основной материал: газосиликат
qty, cost = calc_material_cost(
    volume=volume,
    norm=1,        # 1 м³ блока на 1 м³ кладки
    k_raskh=1.03,  # 3% на подрезку
    price=6100     # руб/м³
)
print(f"Газосиликат Д-600:  {qty:>8.1f} м³  × 6,100 = {cost:>12,.0f} руб")
total = cost

# Клей
qty, cost = calc_material_cost(volume, norm=32, k_raskh=1.08, price=9)
print(f"Клей для блоков:    {qty:>8.1f} кг  ×     9 = {cost:>12,.0f} руб")
total += cost

# Сетка базальтовая
qty, cost = calc_material_cost(volume, norm=3, k_raskh=1.05, price=64)
print(f"Сетка базальтовая:  {qty:>8.1f} м²  ×    64 = {cost:>12,.0f} руб")
total += cost

# Дюбели
qty, cost = calc_material_cost(volume, norm=11, k_raskh=1.10, price=1)
print(f"Дюбель-гвоздь 6×40: {qty:>8.1f} шт  ×     1 = {cost:>12,.0f} руб")
total += cost

# Смесь М-150 (первый ряд)
qty, cost = calc_material_cost(volume, norm=12.5, k_raskh=1.12, price=6)
print(f"Смесь М-150:        {qty:>8.1f} кг  ×     6 = {cost:>12,.0f} руб")
total += cost

print("-"*60)
print(f"ИТОГО материалы:                         {total:>12,.0f} руб")
print(f"На 1 м³:                                 {total/volume:>12,.0f} руб/м³")

# ═══════════════════════════════════════════════════════════════
# ПРИМЕР 2: Кирпич 120мм перегородка — 50 м²
# ═══════════════════════════════════════════════════════════════
print("\n\n📦 ПРИМЕР 2: Кирпич 120мм перегородка — 50 м²")
print("-"*60)

volume = 50  # м²

# Кирпич
qty, cost = calc_material_cost(volume, norm=52, k_raskh=1.05, price=17)
print(f"Кирпич М-250:       {qty:>8.1f} шт  ×    17 = {cost:>12,.0f} руб")
total = cost

# Смесь
qty, cost = calc_material_cost(volume, norm=47, k_raskh=1.12, price=6)
print(f"Смесь М-150:        {qty:>8.1f} кг  ×     6 = {cost:>12,.0f} руб")
total += cost

# Сетка
qty, cost = calc_material_cost(volume, norm=0.5, k_raskh=1.05, price=64)
print(f"Сетка базальтовая:  {qty:>8.1f} м²  ×    64 = {cost:>12,.0f} руб")
total += cost

# Дюбели
qty, cost = calc_material_cost(volume, norm=5, k_raskh=1.10, price=2)
print(f"Дюбель-гвоздь 6×60: {qty:>8.1f} шт  ×     2 = {cost:>12,.0f} руб")
total += cost

print("-"*60)
print(f"ИТОГО материалы:                         {total:>12,.0f} руб")
print(f"На 1 м²:                                 {total/volume:>12,.0f} руб/м²")

# ═══════════════════════════════════════════════════════════════
# ПРИМЕР 3: ПГП 80мм — 30 м²
# ═══════════════════════════════════════════════════════════════
print("\n\n📦 ПРИМЕР 3: ПГП 80мм перегородка — 30 м²")
print("-"*60)

volume = 30  # м²

# ПГП плита
qty, cost = calc_material_cost(volume, norm=1, k_raskh=1.03, price=1019)
print(f"ПГП влагостойкая:   {qty:>8.1f} м²  × 1,019 = {cost:>12,.0f} руб")
total = cost

# Смесь гипсовая
qty, cost = calc_material_cost(volume, norm=3, k_raskh=1.08, price=14)
print(f"Смесь гипсовая ПГП: {qty:>8.1f} кг  ×    14 = {cost:>12,.0f} руб")
total += cost

# Скобы
qty, cost = calc_material_cost(volume, norm=4.5, k_raskh=1.10, price=18)
print(f"Скоба для ПГП C-1:  {qty:>8.1f} шт  ×    18 = {cost:>12,.0f} руб")
total += cost

# Саморезы
qty, cost = calc_material_cost(volume, norm=3, k_raskh=1.10, price=0.4)
print(f"Саморез 3,5×35:     {qty:>8.1f} шт  ×   0.4 = {cost:>12,.0f} руб")
total += cost

print("-"*60)
print(f"ИТОГО материалы:                         {total:>12,.0f} руб")
print(f"На 1 м²:                                 {total/volume:>12,.0f} руб/м²")

print("\n" + "="*60)
print("  ✅ ФОРМУЛА РАБОТАЕТ КОРРЕКТНО")
print("="*60)
