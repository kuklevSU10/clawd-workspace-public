# Lessons Learned — Тендерный отдел

## Архитектура агентов
- Один агент = одна атомарная задача (макс 7 tool calls)
- Данные через файлы, НЕ через sessions_send
- Coordinator готовит БРИФ для Opus (не "читай файл")
- contextTokens = 1M, иначе агенты падают

## Расценка AVR
- НЕВЕРНО: брать первый sub_row с ценой -> только работа без материала
- ВЕРНО: work_price = строки без mat_type; material_price = SUM(price x coeff)
- НЕВЕРНО: конвертировать м3 <-> м2 через умножение на толщину
- ВЕРНО: проверить единицы AVR vs единицы ВОР

## Агенты
- Timeout: лёгкая 600s, средняя 1500s, тяжёлая 3000s
- При abort -> перезапуск с x5 timeout
- ТОЛЬКО 1 раздел за раз (не параллельно разделы одного тендера)
- Максимум 2 тендера параллельно

## Anti-hack
- Перед сдачей: "Knowing everything I know now, is this the elegant solution?"
- Перед approve: "Would a senior cost engineer approve this?"
- Если этап провалился 2 раза -> СТОП, re-plan, согласовать с Господином
