"""
AI-рематчинг 662 красных позиций через Gemini 3 Flash
"""
import json
import requests
import time
from pathlib import Path
from dotenv import load_dotenv
import os

# Загружаем .env
load_dotenv(Path(__file__).parent.parent / ".env")

OPENROUTER_KEY = os.getenv("OPENROUTER_API_KEY")
MODEL = "google/gemini-2.0-flash-001"  # Gemini 3 Flash через OpenRouter

# Пути
NO_MATCH_FILE = Path(__file__).parent / "no_match_report.json"
AVR_NAMES_FILE = Path(__file__).parent / "avr_names.json"
OUTPUT_FILE = Path(__file__).parent / "gemini_rematch_results.json"

def load_avr_names():
    """Загружает названия работ из АВР базы"""
    if AVR_NAMES_FILE.exists():
        with open(AVR_NAMES_FILE, encoding='utf-8') as f:
            return json.load(f)
    
    # Альтернатива: загрузить из DuckDB
    import duckdb
    db = duckdb.connect(str(Path(__file__).parent / "prices.duckdb"), read_only=True)
    result = db.execute("SELECT DISTINCT work_name FROM work_prices ORDER BY work_name").fetchall()
    names = [r[0] for r in result]
    db.close()
    
    # Кэшируем
    with open(AVR_NAMES_FILE, 'w', encoding='utf-8') as f:
        json.dump(names, f, ensure_ascii=False, indent=2)
    
    return names

def call_gemini(prompt, max_retries=3):
    """Вызов Gemini 3 Flash через OpenRouter"""
    for attempt in range(max_retries):
        try:
            r = requests.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {OPENROUTER_KEY}",
                    "Content-Type": "application/json",
                    "HTTP-Referer": "https://su10.ru",
                    "X-Title": "SU10 Tender Matcher"
                },
                json={
                    "model": MODEL,
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.1,
                    "max_tokens": 500
                },
                timeout=30
            )
            if r.status_code == 200:
                return r.json()["choices"][0]["message"]["content"]
            else:
                print(f"  Error {r.status_code}: {r.text[:100]}")
                time.sleep(2 ** attempt)
        except Exception as e:
            print(f"  Exception: {e}")
            time.sleep(2 ** attempt)
    return None

def find_best_match(position_name, avr_names_sample):
    """Просит Gemini найти лучшее соответствие"""
    prompt = f"""Ты эксперт по строительным работам. 
Найди наиболее похожую работу из справочника для позиции заказчика.

ПОЗИЦИЯ ЗАКАЗЧИКА:
{position_name}

СПРАВОЧНИК РАБОТ (выбери одну наиболее подходящую):
{chr(10).join(f"- {name}" for name in avr_names_sample)}

Ответь ТОЛЬКО названием работы из справочника, без пояснений.
Если ничего не подходит, ответь: НЕТ_СООТВЕТСТВИЯ"""

    return call_gemini(prompt)

def main():
    print("=== Gemini 3 Flash Rematcher ===")
    print(f"Model: {MODEL}")
    
    # Загружаем данные
    with open(NO_MATCH_FILE, encoding='utf-8') as f:
        no_match = json.load(f)
    print(f"Loaded {len(no_match)} unmatched positions")
    
    avr_names = load_avr_names()
    print(f"Loaded {len(avr_names)} AVR work names")
    
    # Результаты
    results = []
    matched = 0
    
    # Обрабатываем по 1 позиции (для теста — первые 10)
    test_count = 10  # Изменить на len(no_match) для полного прогона
    
    for i, pos in enumerate(no_match[:test_count]):
        print(f"\n[{i+1}/{test_count}] {pos['num']}: {pos['name'][:50]}...")
        
        # Берём случайную выборку 30 работ для контекста (чтобы влезло в промпт)
        import random
        sample = random.sample(avr_names, min(30, len(avr_names)))
        
        match = find_best_match(pos['name'], sample)
        
        if match and match != "НЕТ_СООТВЕТСТВИЯ":
            print(f"  -> MATCH: {match[:50]}...")
            matched += 1
            results.append({
                "num": pos['num'],
                "name": pos['name'],
                "original_score": pos['score'],
                "gemini_match": match,
                "status": "matched"
            })
        else:
            print(f"  -> NO MATCH")
            results.append({
                "num": pos['num'],
                "name": pos['name'],
                "original_score": pos['score'],
                "gemini_match": None,
                "status": "no_match"
            })
        
        time.sleep(0.5)  # Rate limiting
    
    # Сохраняем результаты
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    
    print(f"\n=== DONE ===")
    print(f"Processed: {len(results)}")
    print(f"Matched: {matched} ({matched*100/len(results):.1f}%)")
    print(f"Results saved to: {OUTPUT_FILE}")

if __name__ == "__main__":
    main()
