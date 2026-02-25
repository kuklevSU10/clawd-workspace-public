"""
run_expand2.py - adds final batch of patterns to reach 140+
"""
import json
from pathlib import Path

PATTERNS_FILE = Path(r'C:\Users\kuklev.d.s\clawd\projects\revit-openclaw\bim-semantic-layer\global_patterns.json')

with open(PATTERNS_FILE, encoding='utf-8') as f:
    data = json.load(f)
existing = data['patterns']
existing_ids = {p['id'] for p in existing}
print(f"[LOAD] Current: {len(existing)} patterns", flush=True)

EXTRA = [
 # MEP extra (5)
 {"id":"fan_coil_unit","label":"Фанкойлы (FCU)","group":"mep.fan_coil","keywords":["фанкойл","fan coil","FCU","фан-койл","кассетный кондиционер","канальный кондиционер"],"regex":[],"unit":"count","categories":["MechanicalEquipment"],"priority":12,"negative_keywords":[]},
 {"id":"water_meter","label":"Приборы учёта воды и тепла","group":"mep.meter","keywords":["счётчик воды","водомер","теплосчётчик","water meter","heat meter","ПУ воды","узел учёта"],"regex":[],"unit":"count","categories":["MechanicalEquipment","PipeAccessory"],"priority":11,"negative_keywords":[]},
 {"id":"expansion_tank","label":"Расширительные баки","group":"mep.expansion_tank","keywords":["расширительный бак","expansion tank","расширитель","мембранный бак"],"regex":[],"unit":"count","categories":["MechanicalEquipment"],"priority":10,"negative_keywords":[]},
 {"id":"vrf_system","label":"VRF/VRV системы кондиционирования","group":"mep.vrf","keywords":["VRF","VRV","мультизональная система","чиллер VRF","наружный блок VRF","кондиционирование VRF"],"regex":[],"unit":"count","categories":["MechanicalEquipment"],"priority":13,"negative_keywords":[]},
 {"id":"hvac_damper","label":"Противопожарные клапаны","group":"mep.fire_damper_hvac","keywords":["противопожарный клапан","fire damper","КПВ","клапан дымоудаления","smoke damper"],"regex":["КПВ-\\d"],"unit":"count","categories":["DuctAccessory","MechanicalEquipment"],"priority":14,"negative_keywords":[]},
 # Electrical extra (4)
 {"id":"emergency_lighting","label":"Аварийное и эвакуационное освещение","group":"electrical.emergency_light","keywords":["аварийный светильник","эвакуационный светильник","emergency light","exit sign","световой указатель выход"],"regex":[],"unit":"count","categories":["LightingFixtures"],"priority":13,"negative_keywords":[]},
 {"id":"audio_system","label":"Аудио и оповещение","group":"electrical.audio","keywords":["громкоговоритель","speaker","оповещение","СОУЭ","звуковой оповещатель","horn speaker"],"regex":[],"unit":"count","categories":["DataDevices"],"priority":10,"negative_keywords":[]},
 {"id":"elec_meter","label":"Счётчики электроэнергии","group":"electrical.meter","keywords":["счётчик электроэнергии","electricity meter","electric meter","ПУЭ","прибор учёта электр"],"regex":[],"unit":"count","categories":["ElectricalEquipment"],"priority":11,"negative_keywords":[]},
 {"id":"grounding_system","label":"Заземление и молниезащита","group":"electrical.grounding","keywords":["заземление","молниезащита","lightning protection","ground bus","шина заземления","контур заземления"],"regex":[],"unit":"m","categories":["ElectricalEquipment"],"priority":10,"negative_keywords":[]},
 # Architectural extra (4)
 {"id":"column_casing","label":"Облицовка колонн","group":"architectural.column_casing","keywords":["облицовка колонн","column casing","обшивка колонны","column cover","декоративная колонна"],"regex":[],"unit":"m2","categories":["Columns","StructuralColumns"],"priority":9,"negative_keywords":[]},
 {"id":"ceiling_tile","label":"Плиточный подвесной потолок (Armstrong)","group":"architectural.ceiling_tile","keywords":["armstrong","армстронг","плита потолочная","mineral fiber ceiling","минеральный потолок","кассетный потолок"],"regex":[],"unit":"m2","categories":["Ceilings"],"priority":11,"negative_keywords":[]},
 {"id":"floor_epoxy","label":"Наливные полы (эпоксидные)","group":"architectural.floor_epoxy","keywords":["наливной пол","эпоксидный пол","epoxy floor","полиуретановый пол","polyurethane floor","промышленный пол"],"regex":[],"unit":"m2","categories":["Floors"],"priority":10,"negative_keywords":[]},
 {"id":"wall_panel_gkl","label":"Стеновые панели ГКЛ","group":"architectural.wall_panel_gkl","keywords":["стеновая панель ГКЛ","гипсокартон","GKL","ГКЛ","Кнауф стена","knauf wall","перегородка ГКЛ"],"regex":[],"unit":"m2","categories":["Walls"],"priority":10,"negative_keywords":["несущая","монолит","кирпич","потолок"]},
]

added = 0
skipped = []
for p in EXTRA:
    if p['id'] in existing_ids:
        skipped.append(p['id'])
    else:
        existing.append(p)
        existing_ids.add(p['id'])
        added += 1

print(f"[MERGE] Added: {added}, Skipped (dupes): {len(skipped)}", flush=True)

existing.sort(key=lambda p: (p['group'], p['id']))
data['patterns'] = existing

with open(PATTERNS_FILE, 'w', encoding='utf-8') as f:
    json.dump(data, f, ensure_ascii=False, indent=2)

print(f"[DONE] Total patterns: {len(existing)}", flush=True)

from collections import Counter
groups = Counter(p['group'].split('.')[0] for p in existing)
for grp, cnt in sorted(groups.items()):
    print(f"  {grp}: {cnt} patterns", flush=True)
