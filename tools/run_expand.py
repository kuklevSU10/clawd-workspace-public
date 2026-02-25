"""
run_expand.py - main runner: loads all blocks, deduplicates, merges, saves
"""
import json, sys
from pathlib import Path

PATTERNS_FILE = Path(r'C:\Users\kuklev.d.s\clawd\projects\revit-openclaw\bim-semantic-layer\global_patterns.json')

# --- Load existing ---
with open(PATTERNS_FILE, encoding='utf-8') as f:
    data = json.load(f)
existing = data['patterns']
existing_ids = {p['id'] for p in existing}
print(f"[LOAD] Existing: {len(existing)} patterns", flush=True)

# --- All new patterns inlined ---
ALL_NEW = [
 # MEP (12)
 {"id":"hvac_diffuser","label":"Диффузоры и воздухораспределители","group":"mep.hvac_diffuser","keywords":["диффузор","воздухораспределитель","diffuser","решётка приточная","анемостат"],"regex":[],"unit":"count","categories":["MechanicalEquipment","AirTerminals"],"priority":12,"negative_keywords":[]},
 {"id":"hvac_fan","label":"Вентиляторы","group":"mep.hvac_fan","keywords":["вентилятор","fan","ВО-","ВР-","крышный вентилятор","осевой вентилятор","радиальный вентилятор"],"regex":["ВО-\\d","ВР-\\d"],"unit":"count","categories":["MechanicalEquipment"],"priority":12,"negative_keywords":[]},
 {"id":"hvac_valve","label":"Клапаны и задвижки ОВКВ","group":"mep.hvac_valve","keywords":["клапан","задвижка","valve","butterfly","КВД","КВП","КЛОП","обратный клапан","балансировочный клапан"],"regex":["КВ[ДП]","КЛОП"],"unit":"count","categories":["MechanicalEquipment","DuctAccessory","PipeAccessory"],"priority":11,"negative_keywords":["пожарный","fire"]},
 {"id":"pipe_insulation","label":"Изоляция трубопроводов","group":"mep.pipe_insulation","keywords":["изоляция труб","труба в изоляции","pipe insulation","утеплённая труба","скорлупа"],"regex":[],"unit":"m","categories":["Pipes"],"priority":13,"negative_keywords":["воздуховод","duct"]},
 {"id":"sprinkler_head","label":"Спринклеры и оросители","group":"mep.sprinkler","keywords":["спринклер","sprinkler","ороситель","дренчер","drencher"],"regex":[],"unit":"count","categories":["PipeAccessory","MechanicalEquipment"],"priority":12,"negative_keywords":[]},
 {"id":"plumbing_fixture","label":"Сантехнические приборы","group":"mep.plumbing_fixture","keywords":["раковина","умывальник","ванна","душ","унитаз","смеситель","писсуар","биде","мойка"],"regex":[],"unit":"count","categories":["PlumbingFixtures"],"priority":12,"negative_keywords":[]},
 {"id":"boiler_unit","label":"Котлы и теплогенераторы","group":"mep.boiler","keywords":["котёл","котел","boiler","теплогенератор","водонагреватель","бойлер","газовый котел"],"regex":[],"unit":"count","categories":["MechanicalEquipment"],"priority":12,"negative_keywords":[]},
 {"id":"ahu_unit","label":"Приточные установки (АХУ/ПВУ)","group":"mep.ahu","keywords":["приточная установка","вентустановка","AHU","ПВУ","приточно-вытяжная","моноблочная установка"],"regex":["ПВУ-\\d","AHU-\\d"],"unit":"count","categories":["MechanicalEquipment"],"priority":13,"negative_keywords":[]},
 {"id":"duct_fitting","label":"Фасонные части воздуховодов","group":"mep.duct_fitting","keywords":["отвод воздуховод","тройник воздуховод","переход воздуховод","фасонная часть","duct fitting","duct elbow"],"regex":[],"unit":"count","categories":["DuctFitting"],"priority":10,"negative_keywords":[]},
 {"id":"pipe_fitting","label":"Фасонные части трубопроводов","group":"mep.pipe_fitting","keywords":["отвод трубопровод","тройник труб","муфта","переходник трубы","pipe fitting","фланец"],"regex":[],"unit":"count","categories":["PipeFitting"],"priority":10,"negative_keywords":[]},
 {"id":"heat_exchanger","label":"Теплообменники","group":"mep.heat_exchanger","keywords":["теплообменник","heat exchanger","рекуператор","recuperator","пластинчатый теплообменник"],"regex":[],"unit":"count","categories":["MechanicalEquipment"],"priority":11,"negative_keywords":[]},
 {"id":"grille_register","label":"Вентиляционные решётки","group":"mep.grille","keywords":["решётка вентиляция","решетка вытяжная","вытяжная решётка","grille","register","louvre"],"regex":[],"unit":"count","categories":["AirTerminals","MechanicalEquipment"],"priority":11,"negative_keywords":["приточная"]},
 # Electrical (9)
 {"id":"elec_socket","label":"Розетки и штепсели","group":"electrical.socket","keywords":["розетка","socket","outlet","РС ","штепсель","силовая розетка"],"regex":["РС-\\d"],"unit":"count","categories":["ElectricalFixtures"],"priority":11,"negative_keywords":[]},
 {"id":"elec_switch","label":"Выключатели и переключатели","group":"electrical.switch","keywords":["выключатель","переключатель","switch","ВК ","пакетный выключатель","circuit breaker"],"regex":["ВК-\\d"],"unit":"count","categories":["ElectricalFixtures"],"priority":11,"negative_keywords":[]},
 {"id":"cable_wire","label":"Кабели и провода","group":"electrical.cable","keywords":["кабель","cable","wire","провод","ВВГ","NYM","КВВ","кабельная линия"],"regex":["ВВГ\\d","КВВ\\d"],"unit":"m","categories":["Conduits","CableTrays"],"priority":10,"negative_keywords":[]},
 {"id":"busway","label":"Шинопроводы","group":"electrical.busduct","keywords":["шинопровод","шина","busway","busduct","токопровод","магистральный шинопровод"],"regex":[],"unit":"m","categories":["ElectricalEquipment"],"priority":12,"negative_keywords":[]},
 {"id":"ups_system","label":"ИБП и дизель-генераторы","group":"electrical.ups","keywords":["ИБП","UPS","источник бесперебойного питания","дизель-генератор","ДГУ"],"regex":["ИБП-\\d","ДГУ-\\d"],"unit":"count","categories":["ElectricalEquipment"],"priority":12,"negative_keywords":[]},
 {"id":"access_control","label":"Системы контроля доступа (СКУД)","group":"electrical.access_control","keywords":["СКУД","считыватель","турникет","карт-ридер","access control","card reader","электромагнитный замок"],"regex":[],"unit":"count","categories":["DataDevices","ElectricalEquipment"],"priority":11,"negative_keywords":[]},
 {"id":"sensor_device","label":"Датчики и извещатели","group":"electrical.sensor","keywords":["датчик","sensor","ПИ ","пожарный извещатель","дымовой датчик","smoke detector","датчик движения"],"regex":[],"unit":"count","categories":["DataDevices","ElectricalEquipment"],"priority":11,"negative_keywords":[]},
 {"id":"cctv_camera","label":"Видеонаблюдение (CCTV)","group":"electrical.cctv","keywords":["камера видеонаблюдения","CCTV","IP камера","видеокамера","camera surveillance","PTZ камера"],"regex":[],"unit":"count","categories":["DataDevices"],"priority":11,"negative_keywords":[]},
 {"id":"data_rack","label":"Серверные шкафы и стойки","group":"electrical.data_rack","keywords":["серверный шкаф","rack","стойка 19","коммутационный шкаф","патч-панель","patch panel"],"regex":[],"unit":"count","categories":["ElectricalEquipment"],"priority":10,"negative_keywords":[]},
 # Architectural furniture & finishes (10)
 {"id":"chair_seat","label":"Стулья и кресла","group":"architectural.furniture_chair","keywords":["стул","кресло","chair","сиденье","кресло офисное","стул посетителя"],"regex":[],"unit":"count","categories":["Furniture"],"priority":8,"negative_keywords":[]},
 {"id":"desk_table","label":"Столы и парты","group":"architectural.furniture_table","keywords":["стол","table","desk","парта","стол рабочий","стол переговорный"],"regex":[],"unit":"count","categories":["Furniture"],"priority":8,"negative_keywords":[]},
 {"id":"cabinet_shelf","label":"Шкафы и стеллажи","group":"architectural.furniture_cabinet","keywords":["шкаф","cabinet","тумба","стеллаж","полка","шкаф для одежды"],"regex":[],"unit":"count","categories":["Furniture","Casework"],"priority":8,"negative_keywords":[]},
 {"id":"sanitary_fixture","label":"Сантехнические приборы (архитектура)","group":"architectural.sanitary","keywords":["сантехприбор","умывальник","унитаз","ванна","душевая кабина","душевой поддон"],"regex":[],"unit":"count","categories":["Furniture","PlumbingFixtures"],"priority":10,"negative_keywords":[]},
 {"id":"floor_tile_finish","label":"Плитка напольная","group":"architectural.floor_tile","keywords":["плитка напольная","керамогранит","floor tile","керамика","плитка керамическая","мозаика пол"],"regex":[],"unit":"m2","categories":["Floors"],"priority":9,"negative_keywords":["стена","wall","фасад"]},
 {"id":"wall_tile_finish","label":"Плитка настенная","group":"architectural.wall_tile","keywords":["плитка настенная","wall tile","кафель","облицовка стен плиткой","декоративная плитка"],"regex":[],"unit":"m2","categories":["Walls"],"priority":9,"negative_keywords":["пол","floor","кровля"]},
 {"id":"acoustic_panel","label":"Акустические панели","group":"architectural.acoustic","keywords":["акустическая панель","acoustic panel","звукоизоляция","звукопоглощение","акустический потолок"],"regex":[],"unit":"m2","categories":["Ceilings","Walls"],"priority":9,"negative_keywords":[]},
 {"id":"suspended_floor","label":"Фальшпол / Поднятый пол","group":"architectural.raised_floor","keywords":["фальшпол","поднятый пол","raised floor","computer floor","фальш-пол","технологический пол"],"regex":[],"unit":"m2","categories":["Floors"],"priority":11,"negative_keywords":[]},
 {"id":"door_automatic","label":"Автоматические двери","group":"architectural.door_automatic","keywords":["автоматическая дверь","automatic door","раздвижная дверь","sliding door","revolving door"],"regex":[],"unit":"count","categories":["Doors","SpecialtyEquipment"],"priority":12,"negative_keywords":[]},
 {"id":"skylight_roof","label":"Световые фонари","group":"architectural.skylight","keywords":["световой фонарь","skylight","зенитный фонарь","купол световой","roof window","roof lantern"],"regex":[],"unit":"count","categories":["Roofs","Windows"],"priority":11,"negative_keywords":[]},
 # Structural (9)
 {"id":"masonry_facing_brick","label":"Облицовочный кирпич","group":"structural.masonry_facing","keywords":["облицовочный кирпич","facing brick","клинкер","плитка фасадная","кирпич лицевой"],"regex":[],"unit":"m2","categories":["Walls"],"priority":11,"negative_keywords":["монолит","бетон","несущая"]},
 {"id":"steel_truss","label":"Стальные фермы","group":"structural.steel_truss","keywords":["ферма","truss","стропильная ферма","подстропильная ферма","ферма металл","lattice girder"],"regex":[],"unit":"m","categories":["StructuralFraming"],"priority":11,"negative_keywords":[]},
 {"id":"metal_deck","label":"Профнастил и металлодек","group":"structural.metal_deck","keywords":["профнастил","metal deck","профилированный лист несущий","deck slab","сталежелезобетон"],"regex":["НС-\\d+","Н-\\d+"],"unit":"m2","categories":["Floors","Roofs"],"priority":11,"negative_keywords":[]},
 {"id":"precast_slab","label":"Сборные плиты перекрытия (ПК/ПП)","group":"structural.precast_slab","keywords":["плита перекрытия сборная","ПК-","ПП-","precast slab","предварительно напряжённая"],"regex":["ПК-\\d+","ПП-\\d+"],"unit":"m2","categories":["Floors"],"priority":12,"negative_keywords":["монолит","in-situ"]},
 {"id":"masonry_gas_silicate","label":"Газосиликатные блоки (расш.)","group":"structural.masonry_gas_silicate","keywords":["газосиликат","ячеистый бетон","YTONG","Д-400","Д-500","Д-600","газобетон блок"],"regex":["Д-[3-7]00"],"unit":"m3","categories":["Walls"],"priority":10,"negative_keywords":["кирпич","монолит"]},
 {"id":"pile_driven","label":"Сваи забивные и буронабивные","group":"structural.pile","keywords":["свая","pile","буронабивная свая","забивная свая","ростверк","свайное поле"],"regex":["С-\\d+","БВС-\\d+"],"unit":"m","categories":["StructuralFoundation","StructuralFraming"],"priority":12,"negative_keywords":[]},
 {"id":"foundation_slab_new","label":"Фундаментная плита (монолит)","group":"structural.foundation_slab_new","keywords":["фундаментная плита","подготовка бетонная","плита фундаментная","mat foundation","raft foundation"],"regex":[],"unit":"m3","categories":["StructuralFoundation","Floors"],"priority":13,"negative_keywords":["перекрытие","кровля"]},
 {"id":"concrete_curb","label":"Бордюры и поребрики","group":"structural.curb","keywords":["бордюр","поребрик","curb","бортовой камень","дорожный бортовой","бетонный бордюр"],"regex":[],"unit":"m","categories":["Floors","GenericModels"],"priority":9,"negative_keywords":[]},
 {"id":"coping_parapet","label":"Парапет и колпаки","group":"structural.parapet","keywords":["парапет","парапетный камень","coping","колпак парапет","парапетный блок"],"regex":[],"unit":"m","categories":["Walls","Roofs"],"priority":10,"negative_keywords":[]},
 # Generic / Special (10)
 {"id":"stair_landing","label":"Лестничные площадки","group":"generic.stair_landing","keywords":["лестничная площадка","landing","ЛП ","площадка лестн","марш площадка","stair landing"],"regex":["ЛП-\\d+"],"unit":"m2","categories":["Stairs","Floors"],"priority":11,"negative_keywords":[]},
 {"id":"parking_space","label":"Парковочные места","group":"generic.parking","keywords":["парковочное место","парковка","parking","машиноместо","паркинг","автостоянка"],"regex":[],"unit":"count","categories":["Parking"],"priority":9,"negative_keywords":[]},
 {"id":"room_space","label":"Помещения и зоны","group":"generic.room_tag","keywords":["помещение","room","зона","пространство","space","area","зона обслуживания"],"regex":[],"unit":"count","categories":["Rooms","Spaces"],"priority":5,"negative_keywords":[]},
 {"id":"anchor_bolt","label":"Анкерные болты и закладные","group":"generic.anchor_bolt","keywords":["анкер","болт","anchor","закладная деталь","закладная","анкерный болт","шпилька"],"regex":["М\\d{2}"],"unit":"count","categories":["GenericModels"],"priority":8,"negative_keywords":[]},
 {"id":"technology_equipment","label":"Технологическое оборудование","group":"generic.equipment","keywords":["оборудование технолог","apparatus tech","установка технологическая","технологический аппарат"],"regex":[],"unit":"count","categories":["GenericModels","MechanicalEquipment"],"priority":7,"negative_keywords":[]},
 {"id":"stair_flight","label":"Лестничные марши","group":"generic.stair_flight","keywords":["лестничный марш","stair flight","лм лестница","марш лестн"],"regex":["ЛМ-\\d+"],"unit":"count","categories":["Stairs"],"priority":11,"negative_keywords":["площадка"]},
 {"id":"roof_drain","label":"Кровельные воронки","group":"generic.roof_drain","keywords":["кровельная воронка","водосточная воронка","roof drain","водосточный лоток","водоотвод кровля"],"regex":[],"unit":"count","categories":["PipeAccessory","GenericModels"],"priority":10,"negative_keywords":[]},
 {"id":"utility_shaft","label":"Шахты и короба инженерные","group":"generic.utility_shaft","keywords":["шахта","shaft","инженерный короб","кабельный короб","вентиляционная шахта","лифтовая шахта"],"regex":[],"unit":"m","categories":["GenericModels"],"priority":9,"negative_keywords":[]},
 {"id":"loading_dock","label":"Погрузочные доки","group":"generic.loading_dock","keywords":["погрузочный доп","loading dock","пандус погрузочный","dock leveler","докшелтер"],"regex":[],"unit":"count","categories":["GenericModels","SpecialtyEquipment"],"priority":9,"negative_keywords":[]},
 {"id":"sign_signage","label":"Вывески и указатели","group":"generic.signage","keywords":["вывеска","указатель","signage","sign","табличка","эвакуационный знак"],"regex":[],"unit":"count","categories":["GenericModels","SpecialtyEquipment"],"priority":5,"negative_keywords":[]},
]

# --- Deduplicate ---
added = 0
skipped = []
for p in ALL_NEW:
    if p['id'] in existing_ids:
        skipped.append(p['id'])
    else:
        existing.append(p)
        existing_ids.add(p['id'])
        added += 1

print(f"[MERGE] Added: {added}, Skipped (dupes): {len(skipped)}", flush=True)
if skipped:
    print(f"  Skipped IDs: {skipped}", flush=True)

# --- Sort by group, then id ---
existing.sort(key=lambda p: (p['group'], p['id']))

# --- Save ---
data['patterns'] = existing
with open(PATTERNS_FILE, 'w', encoding='utf-8') as f:
    json.dump(data, f, ensure_ascii=False, indent=2)

print(f"[DONE] Total patterns: {len(existing)}", flush=True)
print(f"[FILE] Saved to: {PATTERNS_FILE}", flush=True)

# --- Summary by group ---
from collections import Counter
groups = Counter(p['group'].split('.')[0] for p in existing)
for grp, cnt in sorted(groups.items()):
    print(f"  {grp}: {cnt} patterns", flush=True)
