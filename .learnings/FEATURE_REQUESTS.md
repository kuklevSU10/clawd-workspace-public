# FEATURE REQUESTS LOG

User-requested capabilities and enhancements.

---

## [FEAT-20260218-001] vor_validator_blue_status

**Logged**: 2026-02-18T00:25:00+03:00
**Priority**: high
**Status**: pending
**Area**: backend

### Requested Capability
🔵 СИНИЙ статус в VOR Validator — работы есть в документации, но НЕТ в ВОР заказчика.

### User Context
При проверке ВОР нужно не только валидировать что есть, но и находить пропущенное. 
Workflow: спросить NotebookLM "Какие работы есть в документации, но нет в этом списке ВОР?"

### Complexity Estimate
medium

### Suggested Implementation
1. После первого прохода (валидация) сделать второй проход
2. Сгруппировать позиции по разделам
3. Для каждого раздела спросить: "Какие работы [раздела] есть в документации, но не указаны здесь?"
4. Добавить найденные в отчёт как 🔵 СИНИЙ

### Metadata
- Frequency: first_time
- Related Features: VOR Validator, NotebookLM integration

---

## [FEAT-20260218-002] notebooklm_stdin_input

**Logged**: 2026-02-18T00:26:00+03:00
**Priority**: critical
**Status**: pending
**Area**: backend

### Requested Capability
Передача вопросов в NotebookLM скрипт через stdin вместо аргументов командной строки.

### User Context
Кириллица в аргументах PowerShell корраптится. Нужен надёжный способ передачи UTF-8 текста.

### Complexity Estimate
simple

### Suggested Implementation
```python
# ask_question.py
parser.add_argument('--stdin', action='store_true')

if args.stdin:
    import sys
    question = sys.stdin.read().strip()
else:
    question = args.question
```

```python
# utils.py NotebookLMClient
proc = subprocess.Popen(
    [python, script, "--stdin", "--notebook-id", notebook_id],
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE
)
stdout, stderr = proc.communicate(input=question.encode('utf-8'))
```

### Metadata
- Frequency: blocking
- Related Features: NotebookLM skill, VOR Validator
- See Also: ERR-20260218-001

---
