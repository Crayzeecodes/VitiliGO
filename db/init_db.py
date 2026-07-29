import os
import sqlite3
from pathlib import Path

DB_DIR = Path(__file__).resolve().parent
DB_PATH = DB_DIR / "vitiligo.db"
SCHEMA_PATH = DB_DIR / "schema.sql"


def init_db(db_path: Path = DB_PATH, schema_path: Path = SCHEMA_PATH) -> None:
    """Initialize SQLite database using schema.sql script."""
    if not schema_path.exists():
        raise FileNotFoundError(f"Schema file not found at {schema_path}")

    # Remove existing DB file for fresh creation if needed
    if db_path.exists():
        db_path.unlink()

    with sqlite3.connect(db_path) as conn:
        conn.execute("PRAGMA foreign_keys = ON;")
        with open(schema_path, "r", encoding="utf-8") as f:
            schema_script = f.read()
        conn.executescript(schema_script)
        conn.commit()
    print(f"Database initialized successfully at {db_path}")



if __name__ == "__main__":
    init_db()
