"""
Configuration for NotebookLM Skill
Centralizes constants, selectors, and paths
"""

from pathlib import Path

# Paths
SKILL_DIR = Path(__file__).parent.parent
DATA_DIR = SKILL_DIR / "data"
SHOW_BROWSER=True       # Default browser displayte"
BROWSER_STATE_DIR = DATA_DIR / "browser_state"
BROWSER_PROFILE_DIR = BROWSER_STATE_DIR / "browser_profile"
STATE_FILE = BROWSER_STATE_DIR / "state.json"
AUTH_INFO_FILE = DATA_DIR / "auth_info.json"
LIBRARY_FILE = DATA_DIR / "library.json"

# NotebookLM Selectors - Query Input
QUERY_INPUT_SELECTORS = [
    'textarea[aria-label="Поле для запросов"]',  # Primary (RU, 2025+)
    "textarea.cdk-textarea-autosize",             # Class fallback
    'textarea[placeholder*="Введите"]',           # Placeholder fallback RU
    'textarea[aria-label="Feld für Anfragen"]',   # DE
    'textarea[aria-label="Input for queries"]',   # EN
    "textarea.query-box-input",                   # Legacy (pre-2025)
    'textarea[placeholder*="question"]',          # Generic fallback
    ".query-input textarea",                      # Structure fallback
]

# NotebookLM Selectors - Response Text (in priority order)
RESPONSE_SELECTORS = [
    "chat-message .message-text-content",            # Primary (2025+ UI)
    ".to-user-message-inner-cont .message-text-content",  # Specific container
    ".message-text-content",                         # Any message text
    ".to-user-container .message-text-content",      # Legacy
    "[data-message-author='bot'] .message-text-content",
    "[data-message-author='assistant'] .message-text-content",
    ".response-container .message-content",
    ".chat-response .text-content",
    "[role='article'] .message-text-content",
    ".message-bubble .content",
]

# Selectors for detecting "thinking" state
THINKING_SELECTORS = [
    "div.thinking-message",
    ".loading-indicator",
    "[data-loading='true']",
    ".generating-response",
    ".typing-indicator",
]

# Alias for compatibility with ask_question.py
LOADING_SELECTORS = THINKING_SELECTORS

# Clawd Browser CDP (постоянно открытый браузер, использовать для всего)
CLAWD_BROWSER_CDP = "http://localhost:18800"
CLAWD_BROWSER_USER_DATA = r"C:\Users\kuklev.d.s\.clawdbot\browser\clawd\user-data"

# Browser Configuration
BROWSER_ARGS = [
    '--disable-blink-features=AutomationControlled',  # Patches navigator.webdriver
    '--disable-dev-shm-usage',
    '--no-sandbox',
    '--no-first-run',
    '--no-default-browser-check'
]

USER_AGENT = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'

# Timeouts
LOGIN_TIMEOUT_MINUTES = 10
QUERY_TIMEOUT_SECONDS = 1_000_000  # Без таймаута — ждём сколько нужно
PAGE_LOAD_TIMEOUT = 120_000        # 2 минуты на загрузку страницы

# Stability Detection (for answer extraction)
STABILITY_THRESHOLD_SECONDS = 2.0  # Text must be unchanged for this long
STABILITY_CHECK_INTERVAL = 0.5  # Check every N seconds
MAX_EXTRACTION_RETRIES = 3  # Number of retry attempts

# Aliases for ask_question.py compatibility
STABILIZATION_SECONDS = STABILITY_THRESHOLD_SECONDS
POLL_INTERVAL_SECONDS = STABILITY_CHECK_INTERVAL
MIN_STABLE_CHECKS = 3
RETRY_COUNT = MAX_EXTRACTION_RETRIES
RETRY_DELAY_SECONDS = 2

# Telegram Limits
TELEGRAM_MAX_MESSAGE_LENGTH = 4096
TELEGRAM_MAX_LENGTH = TELEGRAM_MAX_MESSAGE_LENGTH
