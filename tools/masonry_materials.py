"""
Аналитика: основной vs вспомогательный материал для кладки
"""
import duckdb

DB = r"C:\Users\kuklev.d.s\clawd\tools\prices.duckdb"
con = duckdb.connect(DB)

def analyze_composition(title, work_like):
    print(f"\n{'='*70}")
    print(f"  {title}")
    print(f"{'='*70}")
    
    # Нормы расхода для этой работы
    norms = con.execute(f"""
        SELECT material_name, material_unit, median_norm, records
        FROM work_composition
        WHERE LOWER(work_name) LIKE '%{work_like}%'
        AND median_norm > 0
        ORDER BY records DESC
        LIMIT 15
    """).fetchall()
    
    if not norms:
        print("  НЕТ ДАННЫХ")
        return
    
    # Классификация
    main_mats = []  # основной материал
    aux_mats = []   # вспомогательные
    
    main_keywords = ['кирпич', 'блок', 'газосиликат', 'газобетон', 'пазогребн', 'пгп', 'керамзит', 'скц', 'камень']
    
    for m in norms:
        name, unit, norm, recs = m
        name_lower = name.lower()
        
        is_main = any(kw in name_lower for kw in main_keywords)
        
        # Получаем цену материала
        price_row = con.execute("""
            SELECT median_price FROM material_prices 
            WHERE material_name = ? LIMIT 1
        """, [name]).fetchone()
        price = price_row[0] if price_row else 0
        
        row = {"name": name, "unit": unit, "norm": norm, "records": recs, "price": price}
        
        if is_main:
            main_mats.append(row)
        else:
            aux_mats.append(row)
    
    print(f"\n  📦 ОСНОВНОЙ МАТЕРИАЛ:")
    if main_mats:
        for m in main_mats:
            cost = m['norm'] * m['price'] if m['price'] else 0
            print(f"    {m['records']:3d}x | норма {m['norm']:>6.1f} {m['unit']:8s} × {m['price']:>7,.0f} = {cost:>8,.0f} | {m['name'][:40]}")
    else:
        print("    (не найден)")
    
    print(f"\n  🔧 ВСПОМОГАТЕЛЬНЫЕ:")
    if aux_mats:
        total_aux = 0
        for m in aux_mats:
            cost = m['norm'] * m['price'] if m['price'] else 0
            total_aux += cost
            print(f"    {m['records']:3d}x | норма {m['norm']:>6.1f} {m['unit']:8s} × {m['price']:>7,.0f} = {cost:>8,.0f} | {m['name'][:40]}")
        print(f"    {'─'*60}")
        print(f"    ИТОГО вспомогательные: {total_aux:,.0f} руб")
    else:
        print("    (не найдены)")


# ГСБ перегородки
analyze_composition("ГСБ перегородки (газосиликат)", "газосиликат")

# Кирпич перегородки 120мм
analyze_composition("Кирпич 120мм перегородки", "кирпич%120")

# Кирпич стены 250мм
analyze_composition("Кирпич 250мм стены", "кирпич%250")

# Легкобетон СКЦ
analyze_composition("СКЦ легкобетон 190мм", "легкобетон%190")

# ПГП
analyze_composition("ПГП пазогребневые", "пазогребн")

con.close()

print("\n" + "="*70)
print("  ВЫВОД: Основной материал = сам блок/кирпич")
print("         Вспомогательные = смесь, клей, дюбели, сетка, закладные")
print("="*70)
