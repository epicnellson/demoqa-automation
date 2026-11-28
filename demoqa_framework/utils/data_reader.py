"""Helpers for data-driven testing: read CSV and Excel files into a list of dictionaries."""
import csv
import os

from openpyxl import load_workbook

from utils.config import DATA_DIR


def read_csv(file_name: str) -> list:
    """Read data/<file_name>; every row becomes a dict keyed by the CSV header."""
    path = os.path.join(DATA_DIR, file_name)
    with open(path, newline="", encoding="utf-8") as fh:
        return [dict(row) for row in csv.DictReader(fh)]


def read_excel(file_name: str, sheet: str = None) -> list:
    """Read data/<file_name>; first row is the header. Empty cells become an empty string."""
    path = os.path.join(DATA_DIR, file_name)
    wb = load_workbook(path, data_only=True)
    ws = wb[sheet] if sheet else wb.active
    rows = list(ws.iter_rows(values_only=True))
    header = [str(h).strip() for h in rows[0]]
    data = []
    for r in rows[1:]:
        if all(v is None for v in r):
            continue
        data.append({h: ("" if v is None else str(v)) for h, v in zip(header, r)})
    return data
