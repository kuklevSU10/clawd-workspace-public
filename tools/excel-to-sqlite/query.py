#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SQLite query interface
Usage:
  python query.py --db "vor.db" --sql "SELECT * FROM table LIMIT 10"
  python query.py --db "vor.db" --schema  # show schema
  python query.py --db "vor.db" --tables  # list tables
"""

import argparse
import json
import sqlite3
import sys
from pathlib import Path

import pandas as pd


def get_schema(db_path: str) -> dict:
    """Получить схему базы"""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Список таблиц
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [row[0] for row in cursor.fetchall()]
    
    schema = {}
    
    for table in tables:
        # Информация о колонках
        cursor.execute(f"PRAGMA table_info({table})")
        columns = cursor.fetchall()
        
        # Количество строк
        cursor.execute(f"SELECT COUNT(*) FROM {table}")
        row_count = cursor.fetchone()[0]
        
        schema[table] = {
            "columns": [
                {"name": col[1], "type": col[2], "notnull": bool(col[3]), "pk": bool(col[5])}
                for col in columns
            ],
            "row_count": row_count
        }
    
    conn.close()
    return schema


def execute_query(db_path: str, sql: str, limit: int = None) -> pd.DataFrame:
    """Выполнить SQL запрос"""
    conn = sqlite3.connect(db_path)
    
    if limit:
        sql = f"{sql} LIMIT {limit}"
    
    df = pd.read_sql_query(sql, conn)
    conn.close()
    
    return df


def main():
    parser = argparse.ArgumentParser(description="SQLite query interface")
    parser.add_argument("--db", required=True, help="Path to SQLite database")
    parser.add_argument("--sql", help="SQL query")
    parser.add_argument("--schema", action="store_true", help="Show database schema")
    parser.add_argument("--tables", action="store_true", help="List tables")
    parser.add_argument("--limit", type=int, help="Limit rows in result")
    parser.add_argument("--format", choices=["table", "json", "csv"], default="table", help="Output format")
    
    args = parser.parse_args()
    
    db_path = Path(args.db)
    if not db_path.exists():
        print(f"❌ База не найдена: {db_path}")
        sys.exit(1)
    
    if args.schema:
        schema = get_schema(str(db_path))
        print(json.dumps(schema, indent=2, ensure_ascii=False))
    
    elif args.tables:
        schema = get_schema(str(db_path))
        print("📊 Таблицы:")
        for table, info in schema.items():
            print(f"  • {table}: {info['row_count']} строк, {len(info['columns'])} колонок")
    
    elif args.sql:
        df = execute_query(str(db_path), args.sql, args.limit)
        
        if args.format == "json":
            print(df.to_json(orient="records", force_ascii=False, indent=2))
        elif args.format == "csv":
            print(df.to_csv(index=False))
        else:
            print(df.to_string())
    
    else:
        print("❌ Укажи --schema, --tables или --sql")
        sys.exit(1)


if __name__ == "__main__":
    main()
