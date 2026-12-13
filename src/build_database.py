"""
Step 3: Load the clean CSV into a SQLite database using the schema in
sql/01_schema.sql. SQLite needs no server or password, which makes it
perfect for a portfolio project. The SQL you write here transfers almost
unchanged to MySQL / PostgreSQL.
"""

import sqlite3
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLEAN_PATH = ROOT / "data" / "clean_ecommerce_sales.csv"
DB_PATH = ROOT / "data" / "ecommerce.db"
SCHEMA_PATH = ROOT / "sql" / "01_schema.sql"


def main() -> None:
    df = pd.read_csv(CLEAN_PATH)
    conn = sqlite3.connect(DB_PATH)
    conn.executescript(SCHEMA_PATH.read_text())
    df.to_sql("orders", conn, if_exists="append", index=False)
    count = conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
    conn.commit()
    conn.close()
    print(f"Database written: {DB_PATH}  ({count:,} orders loaded)")


if __name__ == "__main__":
    main()
