#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Excel/Google Sheets to SQLite importer
Usage:
  python import.py --file "path/to/file.xlsx" --db "output.db"
  python import.py --gsheet "spreadsheet_id" --db "output.db"
"""

import argparse
import json
import sqlite3
import sys
from pathlib import Path

import pandas as pd


def import_excel_to_sqlite(excel_path: str, db_path: str, max_rows: int = None):
    """Импорт Excel файла в SQLite"""
    print(f"Import {excel_path} -> {db_path}")
    
    # Читаем все листы
    excel_file = pd.ExcelFile(excel_path)
    conn = sqlite3.connect(db_path)
    
    metadata = {"tables": {}, "source": excel_path, "type": "excel"}
    
    for sheet_name in excel_file.sheet_names:
        print(f"  Sheet: {sheet_name}")
        
        # Читаем лист
        df = pd.read_excel(excel_file, sheet_name=sheet_name, nrows=max_rows)
        
        # Очищаем имя таблицы (SQLite не любит пробелы и спецсимволы)
        table_name = sheet_name.replace(" ", "_").replace("-", "_")
        table_name = "".join(c for c in table_name if c.isalnum() or c == "_")
        
        # Сохраняем в SQLite
        df.to_sql(table_name, conn, if_exists="replace", index=False)
        
        # Метаданные
        metadata["tables"][table_name] = {
            "original_name": sheet_name,
            "rows": len(df),
            "columns": list(df.columns),
            "types": {col: str(dtype) for col, dtype in df.dtypes.items()}
        }
        
        print(f"    ✅ {len(df)} строк, {len(df.columns)} колонок")
    
    conn.close()
    
    # Сохраняем метаданные
    metadata_path = Path(db_path).with_suffix(".meta.json")
    with open(metadata_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, ensure_ascii=False, indent=2)
    
    print(f"\n✅ Готово!")
    print(f"  База: {db_path}")
    print(f"  Метаданные: {metadata_path}")
    print(f"  Таблиц: {len(metadata['tables'])}")
    
    return db_path, metadata


def import_gsheet_to_sqlite(spreadsheet_id: str, db_path: str, credentials_path: str = None, max_rows: int = None):
    """Импорт Google Sheets в SQLite"""
    print(f"📊 Импорт Google Sheets {spreadsheet_id} → {db_path}")
    
    import gspread
    from google.oauth2.service_account import Credentials
    
    # Аутентификация
    if credentials_path:
        creds = Credentials.from_service_account_file(credentials_path)
        gc = gspread.authorize(creds)
    else:
        # Используем gspread oauth (если настроен)
        gc = gspread.oauth()
    
    # Открываем таблицу
    spreadsheet = gc.open_by_key(spreadsheet_id)
    conn = sqlite3.connect(db_path)
    
    metadata = {
        "tables": {},
        "source": f"https://docs.google.com/spreadsheets/d/{spreadsheet_id}",
        "type": "google_sheets",
        "title": spreadsheet.title
    }
    
    for sheet in spreadsheet.worksheets():
        sheet_name = sheet.title
        print(f"  📄 Лист: {sheet_name}")
        
        # Получаем данные
        data = sheet.get_all_records(head=1)
        
        if max_rows:
            data = data[:max_rows]
        
        if not data:
            print(f"    ⚠️  Пустой лист, пропускаем")
            continue
        
        # Конвертируем в DataFrame
        df = pd.DataFrame(data)
        
        # Очищаем имя таблицы
        table_name = sheet_name.replace(" ", "_").replace("-", "_")
        table_name = "".join(c for c in table_name if c.isalnum() or c == "_")
        
        # Сохраняем в SQLite
        df.to_sql(table_name, conn, if_exists="replace", index=False)
        
        # Метаданные
        metadata["tables"][table_name] = {
            "original_name": sheet_name,
            "rows": len(df),
            "columns": list(df.columns),
            "types": {col: str(dtype) for col, dtype in df.dtypes.items()}
        }
        
        print(f"    ✅ {len(df)} строк, {len(df.columns)} колонок")
    
    conn.close()
    
    # Сохраняем метаданные
    metadata_path = Path(db_path).with_suffix(".meta.json")
    with open(metadata_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, ensure_ascii=False, indent=2)
    
    print(f"\n✅ Готово!")
    print(f"  База: {db_path}")
    print(f"  Метаданные: {metadata_path}")
    print(f"  Таблиц: {len(metadata['tables'])}")
    
    return db_path, metadata


def main():
    parser = argparse.ArgumentParser(description="Excel/Google Sheets to SQLite importer")
    parser.add_argument("--file", help="Path to Excel file")
    parser.add_argument("--gsheet", help="Google Sheets spreadsheet ID")
    parser.add_argument("--db", required=True, help="Path to SQLite database (will be created)")
    parser.add_argument("--creds", help="Path to credentials.json (for Google Sheets)")
    parser.add_argument("--max-rows", type=int, help="Max rows to import (for testing)")
    
    args = parser.parse_args()
    
    if args.file:
        import_excel_to_sqlite(args.file, args.db, args.max_rows)
    elif args.gsheet:
        import_gsheet_to_sqlite(args.gsheet, args.db, args.creds, args.max_rows)
    else:
        print("❌ Укажи --file или --gsheet")
        sys.exit(1)


if __name__ == "__main__":
    main()
