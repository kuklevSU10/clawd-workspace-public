# Errors Log

Command failures, exceptions, and unexpected behaviors.

---

## [2026-02-17] PowerShell python -c "..." — SyntaxError / unterminated string

**Context:** Windows PowerShell, exec tool
**Error:** `SyntaxError: unterminated string literal` или `SyntaxError: unterminated f-string`
**Cause:** PowerShell ломает многострочный Python код переданный через `python -c "..."` — кавычки, кириллица и перенос строк конфликтуют с PowerShell-парсером.

**Fix (permanent rule):**
> **НИКОГДА не использовать `python -c "..."` в PowerShell для многострочного кода.**
> Всегда писать Python код в файл (`Write` tool) и запускать `python file.py`.

```powershell
# ❌ НЕПРАВИЛЬНО:
python -c "print('hello'); x = 1; print(x)"

# ✅ ПРАВИЛЬНО:
# 1. Write к файлу tools/tmp_script.py
# 2. python "C:\Users\kuklev.d.s\clawd\tools\tmp_script.py"
```

**Promoted to:** TOOLS.md

---
