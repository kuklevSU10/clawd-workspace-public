#!/usr/bin/env node
/**
 * SQLite Cache for Google Sheets
 * Синхронизирует данные из Google Sheets в локальную SQLite базу для быстрого доступа
 */

import Database from 'better-sqlite3';
import { exec } from 'child_process';
import { promisify } from 'util';
import fs from 'fs';
import path from 'path';

const execAsync = promisify(exec);

// Конфигурация
const CONFIG = {
  dbPath: './cache/sheets.db',
  cacheDir: './cache',
  mcporterServer: 'google-workspace'
};

class SheetsCacheManager {
  constructor(dbPath) {
    // Создаем директорию для кэша
    const dir = path.dirname(dbPath);
    if (!fs.existsSync(dir)) {
      fs.mkdirSync(dir, { recursive: true });
    }

    this.db = new Database(dbPath);
    this.initDatabase();
  }

  /**
   * Инициализация структуры БД
   */
  initDatabase() {
    // Таблица метаданных кэша
    this.db.exec(`
      CREATE TABLE IF NOT EXISTS cache_metadata (
        sheet_id TEXT PRIMARY KEY,
        sheet_name TEXT NOT NULL,
        range TEXT,
        last_sync INTEGER NOT NULL,
        row_count INTEGER,
        column_count INTEGER
      )
    `);

    // Таблица для хранения данных листов (generic storage)
    this.db.exec(`
      CREATE TABLE IF NOT EXISTS sheet_data (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        sheet_id TEXT NOT NULL,
        row_index INTEGER NOT NULL,
        data_json TEXT NOT NULL,
        UNIQUE(sheet_id, row_index)
      )
    `);

    // Индекс для быстрого поиска
    this.db.exec(`
      CREATE INDEX IF NOT EXISTS idx_sheet_data_sheet_id 
      ON sheet_data(sheet_id)
    `);

    console.log('✓ Database initialized');
  }

  /**
   * Получение данных из Google Sheets через mcporter
   * @param {string} spreadsheetId - ID таблицы
   * @param {string} range - Диапазон (например, "Sheet1!A1:Z100")
   */
  async fetchFromSheets(spreadsheetId, range = 'A1:Z1000') {
    console.log(`Fetching data from Google Sheets: ${spreadsheetId}...`);
    
    try {
      // Используем mcporter для вызова Google Sheets API
      const command = `mcporter call google-workspace sheets_get_values --spreadsheetId "${spreadsheetId}" --range "${range}"`;
      const { stdout, stderr } = await execAsync(command);
      
      if (stderr) {
        console.error('Warning:', stderr);
      }

      const result = JSON.parse(stdout);
      return result.values || [];
    } catch (error) {
      console.error('Error fetching from Sheets:', error.message);
      throw error;
    }
  }

  /**
   * Синхронизация данных из массива (для ручной загрузки)
   * @param {string} sheetId - Уникальный ID для кэша
   * @param {string} sheetName - Человекочитаемое имя
   * @param {Array} data - Двумерный массив данных
   */
  syncFromArray(sheetId, sheetName, data) {
    console.log(`Syncing ${data.length} rows to cache...`);
    
    const transaction = this.db.transaction((rows) => {
      // Очищаем старые данные
      this.db.prepare('DELETE FROM sheet_data WHERE sheet_id = ?').run(sheetId);
      
      // Вставляем новые
      const insert = this.db.prepare(
        'INSERT OR REPLACE INTO sheet_data (sheet_id, row_index, data_json) VALUES (?, ?, ?)'
      );
      
      rows.forEach((row, index) => {
        insert.run(sheetId, index, JSON.stringify(row));
      });

      // Обновляем метаданные
      const metadata = this.db.prepare(`
        INSERT OR REPLACE INTO cache_metadata 
        (sheet_id, sheet_name, last_sync, row_count, column_count)
        VALUES (?, ?, ?, ?, ?)
      `);
      
      const maxColumns = Math.max(...rows.map(r => r.length));
      metadata.run(
        sheetId,
        sheetName,
        Date.now(),
        rows.length,
        maxColumns
      );
    });

    transaction(data);
    console.log('✓ Sync completed');
  }

  /**
   * Синхронизация напрямую из Google Sheets
   */
  async syncFromGoogleSheets(spreadsheetId, range = 'A1:Z1000', cacheName = null) {
    const data = await this.fetchFromSheets(spreadsheetId, range);
    const sheetId = cacheName || spreadsheetId;
    const sheetName = cacheName || `Sheet_${spreadsheetId}`;
    
    this.syncFromArray(sheetId, sheetName, data);
    return data.length;
  }

  /**
   * Получение всех данных из кэша
   */
  getAllData(sheetId) {
    const rows = this.db.prepare(
      'SELECT row_index, data_json FROM sheet_data WHERE sheet_id = ? ORDER BY row_index'
    ).all(sheetId);

    return rows.map(r => JSON.parse(r.data_json));
  }

  /**
   * SQL запрос к данным (требует создания view или temp table)
   */
  queryData(sheetId, filter = null) {
    const allData = this.getAllData(sheetId);
    
    if (!filter) {
      return allData;
    }

    // Простой фильтр по индексу колонки
    if (typeof filter === 'function') {
      return allData.filter(filter);
    }

    return allData;
  }

  /**
   * Создание материализованного view для SQL запросов
   * Преобразует JSON данные в нормализованные колонки
   */
  createMaterializedView(sheetId, columns, viewName = null) {
    const tableName = viewName || `view_${sheetId}`;
    
    // Создаем таблицу с нужными колонками
    const columnDefs = columns.map(c => `${c.name} ${c.type || 'TEXT'}`).join(', ');
    this.db.exec(`DROP TABLE IF EXISTS ${tableName}`);
    this.db.exec(`CREATE TABLE ${tableName} (id INTEGER PRIMARY KEY, ${columnDefs})`);

    // Заполняем данные
    const data = this.getAllData(sheetId);
    const insert = this.db.prepare(
      `INSERT INTO ${tableName} VALUES (${['?'.repeat(columns.length + 1)].join(', ')})`
    );

    const transaction = this.db.transaction((rows) => {
      rows.forEach((row, idx) => {
        const values = [idx, ...columns.map(c => row[c.index] || null)];
        insert.run(...values);
      });
    });

    transaction(data);
    console.log(`✓ Created materialized view: ${tableName}`);
    return tableName;
  }

  /**
   * Статистика кэша
   */
  getStats() {
    const sheets = this.db.prepare('SELECT * FROM cache_metadata').all();
    
    sheets.forEach(sheet => {
      const age = Math.floor((Date.now() - sheet.last_sync) / 1000 / 60);
      console.log(`\n📊 ${sheet.sheet_name}:`);
      console.log(`   Rows: ${sheet.row_count}, Columns: ${sheet.column_count}`);
      console.log(`   Last sync: ${age} minutes ago`);
      console.log(`   Sheet ID: ${sheet.sheet_id}`);
    });

    return sheets;
  }

  /**
   * Прямой SQL запрос
   */
  sql(query, params = []) {
    try {
      const stmt = this.db.prepare(query);
      return stmt.all(...params);
    } catch (error) {
      console.error('SQL Error:', error.message);
      throw error;
    }
  }

  close() {
    this.db.close();
  }
}

// ============================================================================
// CLI INTERFACE
// ============================================================================

async function main() {
  const args = process.argv.slice(2);
  const command = args[0];

  const manager = new SheetsCacheManager(CONFIG.dbPath);

  try {
    switch (command) {
      case 'sync': {
        // sync <spreadsheetId> [range] [cacheName]
        const spreadsheetId = args[1];
        const range = args[2] || 'A1:Z1000';
        const cacheName = args[3] || spreadsheetId;

        if (!spreadsheetId) {
          console.error('Usage: sync <spreadsheetId> [range] [cacheName]');
          process.exit(1);
        }

        const rowCount = await manager.syncFromGoogleSheets(spreadsheetId, range, cacheName);
        console.log(`✓ Synced ${rowCount} rows`);
        break;
      }

      case 'import': {
        // import <jsonFile> <cacheName>
        const jsonFile = args[1];
        const cacheName = args[2];

        if (!jsonFile || !cacheName) {
          console.error('Usage: import <jsonFile> <cacheName>');
          process.exit(1);
        }

        const data = JSON.parse(fs.readFileSync(jsonFile, 'utf8'));
        manager.syncFromArray(cacheName, cacheName, data);
        break;
      }

      case 'query': {
        // query <sheetId>
        const sheetId = args[1];
        if (!sheetId) {
          console.error('Usage: query <sheetId>');
          process.exit(1);
        }

        const data = manager.getAllData(sheetId);
        console.log(JSON.stringify(data, null, 2));
        break;
      }

      case 'stats': {
        manager.getStats();
        break;
      }

      case 'sql': {
        // sql <query>
        const query = args.slice(1).join(' ');
        if (!query) {
          console.error('Usage: sql <query>');
          process.exit(1);
        }

        const result = manager.sql(query);
        console.log(JSON.stringify(result, null, 2));
        break;
      }

      case 'demo': {
        console.log('Running demo...\n');
        await runDemo(manager);
        break;
      }

      default: {
        console.log(`
SQLite Cache for Google Sheets

Usage:
  node sync-sheets-to-sqlite.js <command> [options]

Commands:
  sync <spreadsheetId> [range] [name]  - Sync from Google Sheets
  import <jsonFile> <name>             - Import from JSON file
  query <sheetId>                      - Get all cached data
  sql <query>                          - Run SQL query
  stats                                - Show cache statistics
  demo                                 - Run demonstration

Examples:
  # Sync from Google Sheets
  node sync-sheets-to-sqlite.js sync "1A2B3C..." "Sheet1!A1:D100" "mydata"
  
  # Import from JSON
  node sync-sheets-to-sqlite.js import data.json "mydata"
  
  # Query cached data
  node sync-sheets-to-sqlite.js query "mydata"
  
  # SQL query
  node sync-sheets-to-sqlite.js sql "SELECT * FROM cache_metadata"
        `);
      }
    }
  } catch (error) {
    console.error('Error:', error.message);
    process.exit(1);
  } finally {
    manager.close();
  }
}

/**
 * Демонстрация возможностей
 */
async function runDemo(manager) {
  // Пример данных (как будто из Google Sheets)
  const sampleData = [
    ['Name', 'Age', 'City', 'Score'],
    ['Alice', '25', 'Moscow', '95'],
    ['Bob', '30', 'SPb', '87'],
    ['Charlie', '35', 'Moscow', '92'],
    ['Diana', '28', 'Kazan', '88'],
    ['Eve', '32', 'Moscow', '91']
  ];

  console.log('1. Importing sample data...');
  manager.syncFromArray('demo_sheet', 'Demo Data', sampleData);

  console.log('\n2. Getting all data:');
  const allData = manager.getAllData('demo_sheet');
  console.log(allData.slice(0, 3)); // Показываем первые 3 строки

  console.log('\n3. Creating materialized view with typed columns:');
  const tableName = manager.createMaterializedView('demo_sheet', [
    { name: 'name', index: 0, type: 'TEXT' },
    { name: 'age', index: 1, type: 'INTEGER' },
    { name: 'city', index: 2, type: 'TEXT' },
    { name: 'score', index: 3, type: 'INTEGER' }
  ], 'people');

  console.log('\n4. SQL Query - People from Moscow with score > 90:');
  const results = manager.sql(
    "SELECT name, age, score FROM people WHERE city = 'Moscow' AND score > 90 ORDER BY score DESC"
  );
  console.log(results);

  console.log('\n5. Statistics:');
  manager.getStats();

  console.log('\n✓ Demo completed!');
}

// Запуск CLI если вызван напрямую
if (import.meta.url === `file://${process.argv[1]}`) {
  main().catch(console.error);
}

export default SheetsCacheManager;
