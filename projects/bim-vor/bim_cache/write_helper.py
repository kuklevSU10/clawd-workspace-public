# -*- coding: utf-8 -*-
"""
Хелпер для записи объёма в открытый Excel через COM.
Агенты копируют этот код в свои скрипты.

ВАЖНО: Excel с ВОР файлом должен быть открыт!
"""
import win32com.client

WORKBOOK_MARKER = "2025-12-16"   # частичное имя файла
QTY_GP_COL = 5                   # колонка "КОЛИЧЕСТВО ГП"


def get_worksheet():
    """Получить активный лист ВОР из открытого Excel."""
    xl = win32com.client.GetActiveObject("Excel.Application")
    for wb in xl.Workbooks:
        if WORKBOOK_MARKER in wb.Name:
            return wb.ActiveSheet
    raise Exception("Excel workbook not found. Is the VOR file open?")


def write_volume(row_index, volume):
    """
    Записать объём в колонку 'КОЛИЧЕСТВО ГП' (col 5).
    row_index: 1-based номер строки в Excel
    volume: число (м2, м3, шт)
    """
    ws = get_worksheet()
    ws.Cells(row_index, QTY_GP_COL).Value = round(float(volume), 2)
    return True


def read_current_value(row_index):
    """Прочитать текущее значение в col 5."""
    ws = get_worksheet()
    return ws.Cells(row_index, QTY_GP_COL).Value


def clear_value(row_index):
    """Очистить значение (для отмены)."""
    ws = get_worksheet()
    ws.Cells(row_index, QTY_GP_COL).Value = None


if __name__ == "__main__":
    # Тест
    ws = get_worksheet()
    print("Sheet:", ws.Name, flush=True)
    print("COM write helper ready!", flush=True)
