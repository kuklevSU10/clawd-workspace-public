"""
VOR Validator Utilities - Rate Limiter & Logger
"""
import time
import logging
import hashlib
import json
import subprocess
import os
from pathlib import Path
from datetime import datetime, timedelta
from typing import Optional, Dict, Any

from config import (
    NOTEBOOKLM_PAUSE_SEC, NOTEBOOKLM_MAX_RETRIES, NOTEBOOKLM_RETRY_PAUSE,
    NOTEBOOKLM_VENV, NOTEBOOKLM_SCRIPT, CACHE_DIR, CACHE_TTL_DAYS,
    LOGS_DIR, LOG_FORMAT, LOG_DATE_FORMAT
)

# ============== LOGGER ==============

def setup_logger(name: str = "vor_validator") -> logging.Logger:
    """Настройка логгера с выводом в файл и консоль"""
    logger = logging.getLogger(name)
    logger.setLevel(logging.DEBUG)
    
    # Файл лога
    log_file = LOGS_DIR / f"{name}_{datetime.now().strftime('%Y%m%d')}.log"
    file_handler = logging.FileHandler(log_file, encoding='utf-8')
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(logging.Formatter(LOG_FORMAT, LOG_DATE_FORMAT))
    
    # Консоль
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(logging.Formatter(LOG_FORMAT, LOG_DATE_FORMAT))
    
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    
    return logger

# ============== RATE LIMITER ==============

class RateLimiter:
    """Rate limiter для NotebookLM запросов"""
    
    def __init__(self, min_interval: float = NOTEBOOKLM_PAUSE_SEC):
        self.min_interval = min_interval
        self.last_request_time = 0
        self.request_count = 0
        self.logger = setup_logger("rate_limiter")
    
    def wait(self):
        """Ждёт нужное время перед следующим запросом"""
        elapsed = time.time() - self.last_request_time
        if elapsed < self.min_interval:
            wait_time = self.min_interval - elapsed
            self.logger.info(f"Rate limit: waiting {wait_time:.1f}s...")
            time.sleep(wait_time)
        self.last_request_time = time.time()
        self.request_count += 1
    
    def get_stats(self) -> Dict[str, Any]:
        return {
            "total_requests": self.request_count,
            "min_interval": self.min_interval
        }

# ============== CACHE ==============

class QueryCache:
    """Кэш ответов NotebookLM"""
    
    def __init__(self):
        self.cache_file = CACHE_DIR / "notebooklm_cache.json"
        self.cache = self._load_cache()
        self.logger = setup_logger("cache")
    
    def _load_cache(self) -> Dict:
        if self.cache_file.exists():
            try:
                with open(self.cache_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except:
                return {}
        return {}
    
    def _save_cache(self):
        with open(self.cache_file, 'w', encoding='utf-8') as f:
            json.dump(self.cache, f, ensure_ascii=False, indent=2)
    
    def _make_key(self, notebook_id: str, question: str) -> str:
        content = f"{notebook_id}:{question}"
        return hashlib.md5(content.encode()).hexdigest()
    
    def get(self, notebook_id: str, question: str) -> Optional[str]:
        """Получить из кэша если не устарел"""
        key = self._make_key(notebook_id, question)
        if key in self.cache:
            entry = self.cache[key]
            cached_at = datetime.fromisoformat(entry["cached_at"])
            if datetime.now() - cached_at < timedelta(days=CACHE_TTL_DAYS):
                self.logger.debug(f"Cache HIT: {key[:8]}...")
                return entry["answer"]
        return None
    
    def set(self, notebook_id: str, question: str, answer: str):
        """Сохранить в кэш"""
        key = self._make_key(notebook_id, question)
        self.cache[key] = {
            "notebook_id": notebook_id,
            "question": question[:100],
            "answer": answer,
            "cached_at": datetime.now().isoformat()
        }
        self._save_cache()
        self.logger.debug(f"Cache SET: {key[:8]}...")
    
    def get_stats(self) -> Dict[str, Any]:
        """Статистика кэша"""
        total = len(self.cache)
        valid = 0
        expired = 0
        
        for entry in self.cache.values():
            cached_at = datetime.fromisoformat(entry["cached_at"])
            if datetime.now() - cached_at < timedelta(days=CACHE_TTL_DAYS):
                valid += 1
            else:
                expired += 1
        
        return {
            "total_entries": total,
            "valid": valid,
            "expired": expired,
            "cache_file": str(self.cache_file)
        }
    
    def clear_expired(self):
        """Удалить устаревшие записи"""
        keys_to_delete = []
        for key, entry in self.cache.items():
            cached_at = datetime.fromisoformat(entry["cached_at"])
            if datetime.now() - cached_at >= timedelta(days=CACHE_TTL_DAYS):
                keys_to_delete.append(key)
        
        for key in keys_to_delete:
            del self.cache[key]
        
        if keys_to_delete:
            self._save_cache()
            self.logger.info(f"Cleared {len(keys_to_delete)} expired entries")

# ============== NOTEBOOKLM CLIENT ==============

class NotebookLMClient:
    """Клиент для запросов к NotebookLM с rate limiting и кэшированием.
    
    Два режима работы:
    1. Одиночный запрос: subprocess (старый режим, для единичных вопросов)
    2. Сессионный режим: браузер держится открытым, вопросы задаются подряд
       Использование:
           client.open_session("nb-003")
           ans = client.ask("nb-003", "вопрос1")  # → через сессию
           ans = client.ask("nb-003", "вопрос2")  # → через сессию (без перезапуска)
           client.close_session()
    """
    
    MOCK_MODE = False

    # Путь к скриптам NotebookLM
    _NB_SCRIPTS_DIR = Path(r"C:\Users\kuklev.d.s\clawd\skills\notebooklm\scripts")
    _NB_VENV_PYTHON = Path(r"C:\Users\kuklev.d.s\clawd\skills\notebooklm\.venv\Scripts\python.exe")

    def __init__(self):
        self.rate_limiter = RateLimiter()
        self.cache = QueryCache()
        self.logger = setup_logger("notebooklm_client")
        self._session = None  # NotebookLMSession instance когда активна
    
    # ------------------------------------------------------------------ #
    #  Session management
    # ------------------------------------------------------------------ #

    def open_session(self, notebook_id: str, pause_sec: int = 45) -> bool:
        """
        Открывает постоянную сессию через venv-процесс.
        Для внутреннего использования в ask_batch.
        """
        # Сессия реализована через subprocess (venv Python), не через import
        # _session хранит параметры, не объект
        self._session = {"notebook_id": notebook_id, "pause_sec": pause_sec}
        return True

    def close_session(self):
        """Сбрасывает текущую сессию."""
        self._session = None
        self.logger.info("Session cleared")

    def ask_batch(self, notebook_id: str, questions: list, pause_sec: int = 45) -> list:
        """
        Пакетный запрос через notebooklm_session.py (venv Python).
        Открывает браузер один раз, задаёт все вопросы подряд.

        Returns:
            List[{"question": ..., "answer": ..., "ok": bool}]
        """
        import tempfile, json as _json

        if self.MOCK_MODE:
            return [{"question": q, "answer": self._mock_response(q), "ok": True} for q in questions]

        # Проверяем кэш — возможно уже все есть
        results = []
        uncached = []
        for q in questions:
            cached = self.cache.get(notebook_id, q)
            if cached:
                results.append({"question": q, "answer": cached, "ok": True, "_cached": True})
            else:
                uncached.append(q)
                results.append(None)  # placeholder

        if not uncached:
            self.logger.info(f"All {len(questions)} answers from cache")
            return results

        # Пишем вопросы во временный файл
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', encoding='utf-8', delete=False) as f:
            _json.dump(uncached, f, ensure_ascii=False)
            questions_file = f.name

        # Выходной файл
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', encoding='utf-8', delete=False) as f:
            output_file = f.name

        session_script = self._NB_SCRIPTS_DIR / "notebooklm_session.py"

        try:
            env = os.environ.copy()
            env["PYTHONIOENCODING"] = "utf-8"

            self.logger.info(f"[Batch] Opening session for {notebook_id}, {len(uncached)} questions, pause={pause_sec}s")

            proc = subprocess.run(
                [str(self._NB_VENV_PYTHON), str(session_script),
                 "--notebook-id", notebook_id,
                 "--questions-file", questions_file,
                 "--pause", str(pause_sec),
                 "--output", output_file],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                env=env,
                timeout=1_000_000  # Без таймаута — ждём сколько нужно
            )

            if proc.returncode == 0 and Path(output_file).stat().st_size > 2:
                batch_results = _json.loads(Path(output_file).read_text(encoding="utf-8"))
                # Кэшируем
                for r in batch_results:
                    if r.get("answer"):
                        self.cache.set(notebook_id, r["question"], r["answer"])
                # Заполняем placeholders
                batch_idx = 0
                for i, r in enumerate(results):
                    if r is None:
                        results[i] = batch_results[batch_idx] if batch_idx < len(batch_results) else {"question": uncached[batch_idx], "answer": None, "ok": False}
                        batch_idx += 1
                return results
            else:
                self.logger.error(f"Session script failed: {proc.stderr[:200]}")
                for i, r in enumerate(results):
                    if r is None:
                        results[i] = {"question": questions[i], "answer": None, "ok": False}
                return results

        except subprocess.TimeoutExpired:
            self.logger.error("Batch session timeout")
            return [{"question": q, "answer": None, "ok": False} for q in questions]
        except Exception as e:
            self.logger.error(f"ask_batch error: {e}")
            return [{"question": q, "answer": None, "ok": False} for q in questions]
        finally:
            for f in [questions_file, output_file]:
                try:
                    os.unlink(f)
                except Exception:
                    pass

    def _mock_response(self, question: str) -> str:
        """Генерирует мок-ответ для тестирования пайплайна"""
        import random
        statuses = ["ЕСТЬ", "ЕСТЬ", "НЕТ", "ПОХОЖЕ"]  # 50% ЕСТЬ
        status = random.choice(statuses)
        
        if status == "ЕСТЬ":
            volume = random.randint(10, 1000)
            return f"{status} | {volume} м² | Указано в разделе АР, лист {random.randint(1, 50)}"
        elif status == "НЕТ":
            return f"{status} | - | Такой работы нет в проектной документации"
        else:
            return f"{status} | ~{random.randint(50, 500)} м² | Есть похожая работа, но с другими параметрами"
    
    def ask(self, notebook_id: str, question: str, use_cache: bool = True) -> Optional[str]:
        """
        Задать вопрос NotebookLM
        
        Args:
            notebook_id: ID блокнота (nb-001, nb-002, ...)
            question: Вопрос
            use_cache: Использовать кэш
        
        Returns:
            Ответ или None при ошибке
        """
        # Мок-режим
        if self.MOCK_MODE:
            self.logger.info(f"[MOCK] Question: {question[:50]}...")
            time.sleep(0.5)
            answer = self._mock_response(question)
            self.logger.info(f"[MOCK] Answer: {answer[:50]}...")
            return answer

        # Проверяем кэш
        if use_cache:
            cached = self.cache.get(notebook_id, question)
            if cached:
                self.logger.info(f"Cache hit for: {question[:40]}")
                return cached

        # Если активна сессия для этого ноутбука — ask_batch уже обрабатывает это
        # Одиночный ask() всегда идёт через subprocess

        # Rate limiting (для subprocess режима)
        self.rate_limiter.wait()
        
        # Выполняем запрос
        for attempt in range(NOTEBOOKLM_MAX_RETRIES):
            try:
                self.logger.info(f"Asking NotebookLM ({notebook_id}): {question[:50]}...")
                
                env = os.environ.copy()
                env["PYTHONIOENCODING"] = "utf-8"
                
                # Используем temp файл для передачи кириллицы (PowerShell корраптит аргументы и stdin)
                import tempfile
                with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', encoding='utf-8', delete=False) as f:
                    f.write(question)
                    question_file = f.name
                
                try:
                    result = subprocess.run(
                        [str(NOTEBOOKLM_VENV), str(NOTEBOOKLM_SCRIPT),
                         "--question-file", question_file,
                         "--notebook-id", notebook_id],
                        capture_output=True,
                        text=True,
                        encoding='utf-8',
                        errors='replace',
                        env=env,
                        timeout=1_000_000  # Без таймаута
                    )
                    result_stdout = result.stdout
                    result_stderr = result.stderr
                    result_returncode = result.returncode
                finally:
                    # Удаляем temp файл
                    try:
                        os.unlink(question_file)
                    except:
                        pass
                
                if result_returncode == 0:
                    # Парсим ответ (между === markers)
                    answer = self._parse_answer(result_stdout)
                    
                    if answer:
                        self.cache.set(notebook_id, question, answer)
                        self.logger.info(f"Got answer: {len(answer)} chars")
                        return answer
                
                self.logger.warning(f"Attempt {attempt+1} failed: {result_stderr[:100]}")
                
            except subprocess.TimeoutExpired:
                self.logger.error("Request timeout")
            except Exception as e:
                self.logger.error(f"Error: {e}")
            
            if attempt < NOTEBOOKLM_MAX_RETRIES - 1:
                # Exponential backoff: 120s, 240s, 480s...
                wait_time = NOTEBOOKLM_RETRY_PAUSE * (2 ** attempt)
                self.logger.info(f"Retrying in {wait_time}s (attempt {attempt+2}/{NOTEBOOKLM_MAX_RETRIES})...")
                time.sleep(wait_time)
        
        return None
    
    def _parse_answer(self, output: str) -> Optional[str]:
        """Извлекает ответ из вывода скрипта"""
        lines = output.split('\n')
        in_answer = False
        answer_lines = []
        
        for line in lines:
            if "Question:" in line:
                in_answer = True
                continue
            if "EXTREMELY IMPORTANT" in line:
                break
            if in_answer and line.strip():
                answer_lines.append(line)
        
        return '\n'.join(answer_lines).strip() if answer_lines else None
