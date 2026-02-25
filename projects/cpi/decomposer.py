"""
CPI Decomposer - LLM-based VOR position decomposition.
Breaks construction work items into structured components for price search.
"""
import hashlib
import json
import os
import sqlite3
import time
from datetime import datetime
from pathlib import Path
from typing import Optional

import requests
from dotenv import load_dotenv

# Load environment
load_dotenv(Path(__file__).resolve().parents[2] / ".env")

# Paths
BASE_DIR = Path(__file__).resolve().parents[2]
PROMPTS_DIR = Path(__file__).resolve().parent / "prompts"
CACHE_DB = BASE_DIR / "data" / "cpi_cache.db"

# Config
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
DEFAULT_MODEL = "anthropic/claude-sonnet-4-6"
MAX_BATCH_SIZE = 15
MAX_RETRIES = 3
RETRY_DELAY = 5


def _load_system_prompt() -> str:
    """Load system prompt from file."""
    prompt_path = PROMPTS_DIR / "decompose_system.txt"
    with open(prompt_path, "r", encoding="utf-8") as f:
        prompt = f.read()
    return prompt


def _load_examples() -> list:
    """Load few-shot examples from file."""
    examples_path = PROMPTS_DIR / "decompose_examples.json"
    with open(examples_path, "r", encoding="utf-8") as f:
        return json.load(f)


def _build_few_shot_text(examples: list) -> str:
    """Build few-shot text from examples."""
    lines = []
    lines.append("ПРИМЕРЫ:")
    for ex in examples:
        lines.append(f"\nВход: {ex['input']}")
        lines.append(f"Выход: {json.dumps(ex['output'], ensure_ascii=False)}")
    return "\n".join(lines)


def _hash_text(text: str) -> str:
    """SHA256 hash of normalized text."""
    normalized = text.strip().lower()
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


class DecompositionCache:
    """SQLite cache for decomposition results."""

    def __init__(self, db_path: Optional[Path] = None):
        self.db_path = db_path or CACHE_DB
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self):
        conn = sqlite3.connect(str(self.db_path))
        conn.execute("""
            CREATE TABLE IF NOT EXISTS decomposition_cache (
                hash TEXT PRIMARY KEY,
                original TEXT NOT NULL,
                decomposition TEXT NOT NULL,
                model TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_cache_created
            ON decomposition_cache(created_at)
        """)
        conn.commit()
        conn.close()

    def get(self, text: str) -> Optional[dict]:
        """Get cached decomposition or None."""
        h = _hash_text(text)
        conn = sqlite3.connect(str(self.db_path))
        row = conn.execute(
            "SELECT decomposition FROM decomposition_cache WHERE hash = ?",
            (h,)
        ).fetchone()
        conn.close()
        if row:
            return json.loads(row[0])
        return None

    def put(self, text: str, decomposition: dict, model: str):
        """Store decomposition in cache."""
        h = _hash_text(text)
        now = datetime.now().isoformat()
        conn = sqlite3.connect(str(self.db_path))
        conn.execute("""
            INSERT OR REPLACE INTO decomposition_cache
            (hash, original, decomposition, model, created_at)
            VALUES (?, ?, ?, ?, ?)
        """, (h, text, json.dumps(decomposition, ensure_ascii=False), model, now))
        conn.commit()
        conn.close()

    def stats(self) -> dict:
        """Return cache statistics."""
        conn = sqlite3.connect(str(self.db_path))
        row = conn.execute("SELECT COUNT(*) FROM decomposition_cache").fetchone()
        conn.close()
        return {"total_cached": row[0]}


class WorkDecomposer:
    """LLM-based decomposer for VOR positions."""

    def __init__(
        self,
        model: str = DEFAULT_MODEL,
        api_key: Optional[str] = None,
        use_cache: bool = True,
        cache_db: Optional[Path] = None,
    ):
        self.model = model
        self.api_key = api_key or OPENROUTER_API_KEY
        if not self.api_key:
            raise ValueError("OPENROUTER_API_KEY not set in .env")
        self.system_prompt = _load_system_prompt()
        self.examples = _load_examples()
        self.few_shot_text = _build_few_shot_text(self.examples)
        self.use_cache = use_cache
        self.cache = DecompositionCache(cache_db) if use_cache else None
        self._stats = {"api_calls": 0, "cached_hits": 0, "total_items": 0}

    def decompose(self, positions: list[str]) -> list[dict]:
        """
        Decompose a list of VOR positions.
        Returns list of decomposition dicts (same order as input).
        Uses cache for already-seen positions, calls LLM for new ones.
        """
        results = [None] * len(positions)
        uncached_indices = []

        # Check cache first
        if self.use_cache and self.cache:
            for i, pos in enumerate(positions):
                cached = self.cache.get(pos)
                if cached:
                    results[i] = cached
                    self._stats["cached_hits"] += 1
                else:
                    uncached_indices.append(i)
        else:
            uncached_indices = list(range(len(positions)))

        # Process uncached in batches
        if uncached_indices:
            uncached_texts = [positions[i] for i in uncached_indices]
            decomposed = self._batch_decompose(uncached_texts)
            for idx, dec in zip(uncached_indices, decomposed):
                results[idx] = dec
                if self.use_cache and self.cache:
                    self.cache.put(positions[idx], dec, self.model)

        self._stats["total_items"] += len(positions)
        return results

    def _batch_decompose(self, texts: list[str]) -> list[dict]:
        """Split into batches and call LLM."""
        all_results = []
        for start in range(0, len(texts), MAX_BATCH_SIZE):
            batch = texts[start:start + MAX_BATCH_SIZE]
            print(f"[DECOMPOSER] Processing batch {start // MAX_BATCH_SIZE + 1} "
                  f"({len(batch)} items)...", flush=True)
            batch_results = self._call_llm(batch)
            all_results.extend(batch_results)
        return all_results

    def _call_llm(self, batch: list[str]) -> list[dict]:
        """Call OpenRouter API with batch of positions."""
        user_content = "Декомпозируй следующие позиции ВОР:\n\n"
        for i, text in enumerate(batch, 1):
            user_content += f"{i}. {text}\n"

        messages = [
            {"role": "system", "content": self.system_prompt + "\n\n" + self.few_shot_text},
            {"role": "user", "content": user_content},
        ]

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://cpi.su10.dev",
            "X-Title": "CPI Decomposer",
        }

        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": 0.1,
            "max_tokens": 16000,
        }

        for attempt in range(MAX_RETRIES):
            try:
                resp = requests.post(
                    OPENROUTER_URL, headers=headers,
                    json=payload, timeout=120
                )
                resp.raise_for_status()
                data = resp.json()
                content = data["choices"][0]["message"]["content"]
                self._stats["api_calls"] += 1

                # Parse JSON from response
                parsed = self._parse_response(content, len(batch))
                if parsed and len(parsed) == len(batch):
                    return parsed
                elif parsed:
                    # Pad with empty dicts if count mismatch
                    print(f"[DECOMPOSER] WARNING: got {len(parsed)} results "
                          f"for {len(batch)} items", flush=True)
                    while len(parsed) < len(batch):
                        parsed.append(self._empty_decomposition(batch[len(parsed)]))
                    return parsed[:len(batch)]
                else:
                    print(f"[DECOMPOSER] Failed to parse response (attempt {attempt + 1})",
                          flush=True)
            except requests.exceptions.RequestException as e:
                print(f"[DECOMPOSER] API error (attempt {attempt + 1}): {e}", flush=True)
            except (KeyError, IndexError, json.JSONDecodeError) as e:
                print(f"[DECOMPOSER] Parse error (attempt {attempt + 1}): {e}", flush=True)

            if attempt < MAX_RETRIES - 1:
                time.sleep(RETRY_DELAY * (attempt + 1))

        # Fallback: return empty decompositions
        print("[DECOMPOSER] All retries failed, returning empty decompositions", flush=True)
        return [self._empty_decomposition(t) for t in batch]

    def _parse_response(self, content: str, expected_count: int) -> Optional[list]:
        """Parse LLM response into list of dicts."""
        # Try direct JSON parse
        content = content.strip()

        # Remove markdown code fences if present
        if content.startswith("```"):
            lines = content.split("\n")
            # Remove first line (```json) and last line (```)
            start_idx = 1
            end_idx = len(lines)
            for i in range(len(lines) - 1, 0, -1):
                if lines[i].strip() == "```":
                    end_idx = i
                    break
            content = "\n".join(lines[start_idx:end_idx])

        try:
            parsed = json.loads(content)
            if isinstance(parsed, list):
                return parsed
            elif isinstance(parsed, dict):
                return [parsed]
        except json.JSONDecodeError:
            pass

        # Try to find JSON array in the content
        start = content.find("[")
        end = content.rfind("]")
        if start != -1 and end != -1 and end > start:
            try:
                parsed = json.loads(content[start:end + 1])
                if isinstance(parsed, list):
                    return parsed
            except json.JSONDecodeError:
                pass

        return None

    def _empty_decomposition(self, text: str) -> dict:
        """Return minimal decomposition for failed items."""
        return {
            "original": text,
            "section": "прочее",
            "work_type": "неизвестно",
            "work_category": "неизвестно",
            "main_material": {"name": "неизвестно", "search_terms": []},
            "secondary_materials": [],
            "parameters": {},
            "unit": "неизвестно",
            "search_hints": {"avr_terms": [], "material_terms": [], "m29_terms": []},
        }

    @property
    def stats(self) -> dict:
        """Return usage statistics."""
        cache_stats = self.cache.stats() if self.cache else {}
        return {**self._stats, **cache_stats}


# ---- CLI entry point ----
if __name__ == "__main__":
    import sys

    print("[DECOMPOSER] Starting test...", flush=True)
    decomposer = WorkDecomposer()
    print(f"[DECOMPOSER] Model: {decomposer.model}", flush=True)
    print(f"[DECOMPOSER] Cache: {decomposer.cache.db_path}", flush=True)

    test_positions = [
        "Кладка СТЕН: толщиной 250 мм из кирпича одинарного рядового",
        "Устройство железобетонных стен, толщиной: 200 мм (08.20г)",
    ]

    results = decomposer.decompose(test_positions)
    for r in results:
        print(json.dumps(r, ensure_ascii=False, indent=2), flush=True)

    print(f"\n[DECOMPOSER] Stats: {decomposer.stats}", flush=True)
