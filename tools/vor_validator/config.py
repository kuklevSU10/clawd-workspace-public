"""
VOR Validator Configuration
"""
from pathlib import Path

# Paths
BASE_DIR = Path(__file__).parent
CACHE_DIR = BASE_DIR / "cache"
REPORTS_DIR = BASE_DIR / "reports"
LOGS_DIR = BASE_DIR / "logs"

# NotebookLM settings
NOTEBOOKLM_PAUSE_SEC = 60      # Пауза между запросами (избежать блокировки) - увеличено
NOTEBOOKLM_BATCH_SIZE = 1      # Позиций за один запрос (упрощено для надёжности)
NOTEBOOKLM_MAX_RETRIES = 3     # Повторов при ошибке
NOTEBOOKLM_RETRY_PAUSE = 120   # Пауза при retry (сек)

# NotebookLM paths
NOTEBOOKLM_VENV = Path(r"C:\Users\kuklev.d.s\clawd\skills\notebooklm\.venv\Scripts\python.exe")
NOTEBOOKLM_SCRIPT = Path(r"C:\Users\kuklev.d.s\clawd\skills\notebooklm\scripts\ask_question.py")

# Cache settings
CACHE_TTL_DAYS = 7             # Время жизни кэша

# Classification thresholds
VOLUME_TOLERANCE_PERCENT = 10  # Допуск по объёмам (±%)

# Status colors (для Google Sheets)
STATUS_COLORS = {
    "green": {"red": 0.85, "green": 0.92, "blue": 0.83},   # Есть, объёмы ок
    "yellow": {"red": 1.0, "green": 0.95, "blue": 0.8},    # Есть, объёмы разные
    "red": {"red": 0.96, "green": 0.8, "blue": 0.8},       # Нет в документации
    "blue": {"red": 0.81, "green": 0.89, "blue": 0.95},    # Пропущено заказчиком
}

# Google Sheets
SPREADSHEET_ID = "12KPn73IuE0SE6S_jHvH6InTDbILfkn0EhjVpLrUHg-U"
DEFAULT_SHEET_NAME = "Позиции заказчика"

# AVR Database paths
AVR_CALC_DB = Path(r"C:\Users\kuklev.d.s\clawd\tools\calc_db.json")
AVR_EMBS_PATH = Path(r"C:\Users\kuklev.d.s\clawd\tools\calc_db_embs.npz")  # embeddings для calc_db
AVR_NAMES_PATH = Path(r"C:\Users\kuklev.d.s\clawd\tools\avr_names.json")   # отдельная база имён (не используется в матчинге)
AVR_MIN_CONFIDENCE = 0.45      # Минимальный confidence для матча (cosine ~0.45+ = хороший матч для стройки)
AVR_TOP_K = 10                 # Кандидатов из embeddings

# Logging
LOG_FORMAT = "%(asctime)s | %(levelname)s | %(message)s"
LOG_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"
