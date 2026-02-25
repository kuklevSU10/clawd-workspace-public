"""
VOR Validator Package
Валидация ВОР заказчика через NotebookLM
"""
from .config import *
from .utils import NotebookLMClient, RateLimiter, QueryCache, setup_logger
from .vor_parser import VORPosition, parse_vor_positions, group_by_section
from .validator import VORValidator, ValidationStatus, ValidationResult
