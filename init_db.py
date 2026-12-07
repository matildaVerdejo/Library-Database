"""Create (or reset) library.db from sql/create_schema.sql and sql/initialize_data.sql."""

import os
import sqlite3

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "library.db")

def init_db():
    """Run both SQL scripts to build library.db, then print the row count of each table."""
    conn = sqlite3.connect(DB_PATH)
    for name in ("create_schema.sql", "initialize_data.sql"):
        with open(os.path.join(BASE_DIR, "sql", name), encoding="utf-8") as f:
            conn.executescript(f.read())
    conn.commit()
    counts = {
        t: conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
        for t in ("Books", "Members", "Staff", "BorrowRecords", "Returns", "Fines")
    }
    conn.close()
    print(f"Database created at {DB_PATH}")
    for table, n in counts.items():
        print(f"  {table:<14}{n} rows")


if __name__ == "__main__":
    init_db()
