"""Database connection helpers (uses Python's built-in sqlite3 driver)."""
import os
import sqlite3

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "library.db")


def get_connection():
    """Open library.db with foreign keys on and rows readable by column name; error if it doesn't exist."""
    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(
            f"Database not found at {DB_PATH}. Run 'python3 init_db.py' first to create it."
        )
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def query(sql, params=()):
    """Run a SELECT and return all matching rows."""
    with get_connection() as conn:
        return conn.execute(sql, params).fetchall()


def query_one(sql, params=()):
    """Run a SELECT and return the first row, or None if there isn't one."""
    with get_connection() as conn:
        return conn.execute(sql, params).fetchone()


def execute(sql, params=()):
    """Run one INSERT, UPDATE or DELETE, save it, and return the new row's ID."""
    conn = get_connection()
    try:
        cur = conn.execute(sql, params)
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()
