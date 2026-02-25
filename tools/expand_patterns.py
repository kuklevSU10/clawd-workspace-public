"""
expand_patterns.py - adds 65+ new patterns to global_patterns.json
"""
import json
from pathlib import Path

PATTERNS_FILE = Path(r'C:\Users\kuklev.d.s\clawd\projects\revit-openclaw\bim-semantic-layer\global_patterns.json')

with open(PATTERNS_FILE, encoding='utf-8') as f:
    data = json.load(f)

existing = data['patterns']
existing_ids = {p['id'] for p in existing}
print(f"[START] Existing: {len(existing)}", flush=True)

# ============================================================
# BLOCK A: MEP (12 patterns)
# ============================================================
A = [
 {"id":"hvac_diffuser","label":"Диффузоры и воздухораспределители","group":"mep.hvac_diffuser",
  "keywords":["диффузор","воздухораспределитель","diffuser","решётка приточная","анемостат"],
  "regex":[],"unit":"count","categories":["MechanicalEquipment","AirTerminals"],"priority":12,"negative_keywords":[]},
 {"id":"hvac_fan","label":"Вентиляторы","group":"mep.hvac_fan",
  "keywords":["вентилятор","fan","ВО-","ВР-","крышный вентилятор","осевой вентилятор","радиальный вентилятор"],
  "regex":["ВО-\\d","ВР-\\d"],"unit":"count","categories":["MechanicalEquipment"],"priority":12,"negative_keywords":[]},
 {"id":"hvac_valve","label":"Клапаны и задвижки ОВКВ","group":"mep.hvac_valve",
  "keywords":["клапан","задвижка","valve","butterfly","КВД","КВП","КЛОП","обратный клапан","балансировочный клапан"],
  "regex":["КВ[ДП]","КЛОП"],"unit":"count","categories":["MechanicalEquipment","DuctAccessory","PipeAccessory"],"priority":11,"negative_keywords":["пожарный","fire"]},
 {"id":"pipe_insulation","label":"Изоляция трубопроводов","group":"mep.pipe_insulation",
  "keywords":["изоляция труб","труба в изоляции","pipe insulation","утеплённая труба","скорлупа"],
  "regex":[],"unit":"m","categories":["Pipes"],"priority":13,"negative_keywords":["воздуховод","duct"]},
 {"id":"sprinkler_head","label":"Спринклеры и оросители","group":"mep.sprinkler",
  "keywords":["спринклер","sprinkler","ороситель","дренчер","drencher"],
  "regex":[],"unit":"count","categories":["PipeAccessory","MechanicalEquipment"],"priority":12,"negative_keywords":[]},
 {"id":"plumbing_fixture","label":"Сантехнические приборы","group":"mep.plumbing_fixture",
  "keywords":["раковина","умывальник","ванна","душ","унитаз","смеситель","писсуар","биде","мойка"],
  "regex":[],"unit":"count","categories":["PlumbingFixtures"],"priority":12,"negative_keywords":[]},
 {"id":"boiler_unit","label":"Котлы и теплогенераторы","group":"mep.boiler",
  "keywords":["котёл","котел","boiler","теплогенератор","водонагреватель","бойлер","газовый котел"],
  "regex":[],"unit":"count","categories":["MechanicalEquipment"],"priority":12,"negative_keywords":[]},
 {"id":"ahu_unit","label":"Приточные установки (АХУ/ПВУ)","group":"mep.ahu",
  "keywords":["приточная установка","вентустановка","AHU","ПВУ","приточно-вытяжная","моноблочная установка"],
  "regex":["ПВУ-\\d","AHU-\\d"],"unit":"count","categories":["MechanicalEquipment"],"priority":13,"negative_keywords":[]},
 {"id":"duct_fitting","label":"Фасонные части воздуховодов","group":"mep.duct_fitting",
  "keywords":["отвод воздуховод","тройник воздуховод","переход воздуховод","фасонная часть","duct fitting","duct elbow"],
  "regex":[],"unit":"count","categories":["DuctFitting"],"priority":10,"negative_keywords":[]},
 {"id":"pipe_fitting","label":"Фасонные части трубопроводов","group":"mep.pipe_fitting",
  "keywords":["отвод трубопровод","тройник труб","муфта","переходник трубы","pipe fitting","фланец"],
  "regex":[],"unit":"count","categories":["PipeFitting"],"priority":10,"negative_keywords":[]},
 {"id":"heat_exchanger","label":"Теплообменники","group":"mep.heat_exchanger",
  "keywords":["теплообменник","heat exchanger","рекуператор","recuperator","пластинчатый теплообменник"],
  "regex":[],"unit":"count","categories":["MechanicalEquipment"],"priority":11,"negative_keywords":[]},
 {"id":"grille_register","label":"Вентиляционные решётки","group":"mep.grille",
  "keywords":["решётка вентиляция","решетка вытяжная","вытяжная решётка","grille","register","louvre"],
  "regex":[],"unit":"count","categories":["AirTerminals","MechanicalEquipment"],"priority":11,"negative_keywords":["приточная"]},
]

# ============================================================
# BLOCK B: Electrical (9 patterns)
# ============================================================
B = [
 {'id':'elec_socket','label':'Розетки и штепсели','group':'electrical.socket',
  'keywords':['розетка','socket','outlet','РС ','штепсель','силовая розетка'],
  'regex':['РС-\\d'],'unit':'count','categories':['ElectricalFixtures'],'priority':11,'negative_keywords':[]},
 {'id':'elec_switch','label':'Выключатели и переключатели','group':'electrical.switch',
  'keywords':['выключатель','переключатель','switch','ВК ','пакетный выключатель','circuit breaker'],
  'regex':['ВК-\\d'],'unit':'count','categories':['ElectricalFixtures'],'priority':11,'negative_keywords':[]},
 {'id':'cable_wire','label':'Кабели и провода','group':'electrical.cable',
  'keywords':['кабель','cable','wire','провод','ВВГ','NYM','КВВ','кабельная линия'],
  'regex':['ВВГ\\d','КВВ\\d'],'unit':'m','categories':['Conduits','CableTrays'],'priority':10,'negative_keywords':[]},
 {'id':'busway','label':'Шинопроводы','group':'electrical.busduct',
  'keywords':['шинопровод','шина','busway','busduct','токопровод','магистральный шинопровод'],
  'regex':[],'unit':'m','categories':['ElectricalEquipment'],'priority':12,'negative_keywords':[]},
 {'id':'ups_system','label':'ИБП и дизель-генераторы','group':'electrical.ups',
  'keywords':['ИБП','UPS','источник бесперебойного питания','дизель-генератор','ДГУ'],
  'regex':['ИБП-\\d','ДГУ-\\d'],'unit':'count','categories':['ElectricalEquipment'],'priority':12,'negative_keywords':[]},
 {'id':'access_control','label':'Системы контроля доступа (СКУД)','group':'electrical.access_control',
  'keywords':['СКУД','считыватель','турникет','карт-ридер','access control','card reader','электромагнитный замок'],
  'regex':[],'unit':'count','categories':['DataDevices','ElectricalEquipment'],'priority':11,'negative_keywords':[]},
 {'id':'sensor_device','label':'Датчики и извещатели','group':'electrical.sensor',
  'keywords':['датчик','sensor','ПИ ','пожарный извещатель','дымовой датчик','smoke detector','датчик движения'],
  'regex':[],'unit':'count','categories':['DataDevices','ElectricalEquipment'],'priority':11,'negative_keywords':[]},
 {'id':'cctv_camera','label':'Видеонаблюдение (CCTV)','group':'electrical.cctv',
  'keywords':['камера видеонаблюдения','CCTV','IP камера','видеокамера','camera surveillance','PTZ камера'],
  'regex':[],'unit':'count','categories':['DataDevices'],'priority':11,'negative_keywords':[]},
 {'id':'data_rack','label':'Серверные шкафы и стойки','group':'electrical.data_rack',
  'keywords':['серверный шкаф','rack','стойка 19','коммутационный шкаф','патч-панель','patch panel'],
  'regex':[],'unit':'count','categories':['ElectricalEquipment'],'priority':10,'negative_keywords':[]},
]
