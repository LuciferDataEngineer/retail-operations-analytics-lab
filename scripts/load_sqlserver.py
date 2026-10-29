"""Load validated CSV using parameterized inserts. Requires pyodbc and an ODBC driver.
Set SQLSERVER_CONNECTION_STRING in your shell; never commit it or print it.
Run setup.sql first against a disposable empty database. Loading is insert-only.
"""
import csv
import os
from pathlib import Path
import pyodbc

ROOT = Path(__file__).resolve().parents[1]
EXPECTED_COLUMNS = {
    "stores": ["store_id", "store"],
    "products": ["sku", "category", "price_cents", "cost_cents"],
    "orders": ["order_id", "store_id", "order_date", "promised_date", "delivered_date"],
    "order_lines": ["line_id", "order_id", "sku", "ordered_qty", "shipped_qty", "unit_price_cents"],
}
connection = pyodbc.connect(os.environ["SQLSERVER_CONNECTION_STRING"], autocommit=False)
try:
    cursor = connection.cursor()
    for table, columns in EXPECTED_COLUMNS.items():
        with (ROOT / "data" / f"{table}.csv").open() as handle:
            reader = csv.DictReader(handle)
            if reader.fieldnames != columns:
                raise ValueError(f"Unexpected CSV schema for {table}")
            rows = [tuple(row[c] for c in columns) for row in reader]
        placeholders = ",".join("?" for _ in columns)
        cursor.executemany(f"INSERT INTO dbo.{table} ({','.join(columns)}) VALUES ({placeholders})", rows)
    connection.commit()
    print("Loaded four validated tables.")
except Exception:
    connection.rollback()
    raise
finally:
    connection.close()
