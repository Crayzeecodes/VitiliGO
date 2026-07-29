import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional

DB_PATH = Path(__file__).resolve().parent / "vitiligo.db"


def get_connection(db_path: Path = DB_PATH) -> sqlite3.Connection:
    """Helper to return a sqlite3 connection with Row factory enabled."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


# --- USERS ---
def create_user(email: str, name: str, db_path: Path = DB_PATH) -> int:
    """Create a user (and a linked patient profile for new users) or return
    existing user id if email already exists."""
    with get_connection(db_path) as conn:
        row = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
        if row:
            return row["id"]
        user_cursor = conn.execute(
            "INSERT INTO users (email, name) VALUES (?, ?)", (email, name)
        )
        new_user_id = user_cursor.lastrowid
        # Auto-create a patient profile linked to this new user
        conn.execute(
            "INSERT INTO patients (name, email, user_id) VALUES (?, ?, ?)",
            (name, email, new_user_id),
        )
        conn.commit()
        return new_user_id


def get_user_by_email(email: str, db_path: Path = DB_PATH) -> Optional[Dict[str, Any]]:
    with get_connection(db_path) as conn:
        row = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        return dict(row) if row else None


def get_user(user_id: int, db_path: Path = DB_PATH) -> Optional[Dict[str, Any]]:
    with get_connection(db_path) as conn:
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        return dict(row) if row else None


# --- PATIENTS ---
def create_patient(
    name: str,
    email: Optional[str] = None,
    user_id: Optional[int] = None,
    db_path: Path = DB_PATH,
) -> int:
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            "INSERT INTO patients (name, email, user_id) VALUES (?, ?, ?)",
            (name, email, user_id),
        )
        conn.commit()
        return cursor.lastrowid


def get_patient(patient_id: int, db_path: Path = DB_PATH) -> Optional[Dict[str, Any]]:
    with get_connection(db_path) as conn:
        row = conn.execute("SELECT * FROM patients WHERE id = ?", (patient_id,)).fetchone()
        return dict(row) if row else None


def list_patients(db_path: Path = DB_PATH) -> List[Dict[str, Any]]:
    with get_connection(db_path) as conn:
        rows = conn.execute("SELECT * FROM patients").fetchall()
        return [dict(row) for row in rows]


def get_patient_for_user(user_id: int, db_path: Path = DB_PATH) -> Optional[Dict[str, Any]]:
    """Return the patient record that belongs to the given user_id, or None."""
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM patients WHERE user_id = ? LIMIT 1", (user_id,)
        ).fetchone()
        return dict(row) if row else None


def is_patient_owned_by_user(patient_id: int, user_id: int, db_path: Path = DB_PATH) -> bool:
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT 1 FROM patients WHERE id = ? AND user_id = ?", (patient_id, user_id)
        ).fetchone()
        return row is not None


def is_patch_owned_by_user(patch_id: int, user_id: int, db_path: Path = DB_PATH) -> bool:
    with get_connection(db_path) as conn:
        row = conn.execute(
            """SELECT 1 FROM patches p
               JOIN patients pt ON p.patient_id = pt.id
               WHERE p.id = ? AND pt.user_id = ?""",
            (patch_id, user_id),
        ).fetchone()
        return row is not None


# --- PATCHES ---
def create_patch(patient_id: int, body_location: str, notes: Optional[str] = None, db_path: Path = DB_PATH) -> int:
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            "INSERT INTO patches (patient_id, body_location, notes) VALUES (?, ?, ?)",
            (patient_id, body_location, notes),
        )
        conn.commit()
        return cursor.lastrowid


def get_patch(patch_id: int, db_path: Path = DB_PATH) -> Optional[Dict[str, Any]]:
    with get_connection(db_path) as conn:
        row = conn.execute("SELECT * FROM patches WHERE id = ?", (patch_id,)).fetchone()
        return dict(row) if row else None


def list_patches_for_patient(patient_id: int, db_path: Path = DB_PATH) -> List[Dict[str, Any]]:
    with get_connection(db_path) as conn:
        rows = conn.execute("SELECT * FROM patches WHERE patient_id = ?", (patient_id,)).fetchall()
        return [dict(row) for row in rows]


# --- TREATMENTS ---
def create_treatment(
    patch_id: int,
    treatment_type: str,
    start_date: str,
    dosage: Optional[str] = None,
    frequency: Optional[str] = None,
    end_date: Optional[str] = None,
    notes: Optional[str] = None,
    db_path: Path = DB_PATH,
) -> int:
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """INSERT INTO treatments (patch_id, treatment_type, dosage, frequency, start_date, end_date, notes)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (patch_id, treatment_type, dosage, frequency, start_date, end_date, notes),
        )
        conn.commit()
        return cursor.lastrowid


def list_treatments_for_patch(patch_id: int, db_path: Path = DB_PATH) -> List[Dict[str, Any]]:
    with get_connection(db_path) as conn:
        rows = conn.execute("SELECT * FROM treatments WHERE patch_id = ?", (patch_id,)).fetchall()
        return [dict(row) for row in rows]


# --- TRIGGERS ---
def create_trigger(
    patch_id: int,
    trigger_name: str,
    logged_date: str,
    severity: Optional[str] = "medium",
    notes: Optional[str] = None,
    db_path: Path = DB_PATH,
) -> int:
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """INSERT INTO triggers (patch_id, trigger_name, severity, logged_date, notes)
               VALUES (?, ?, ?, ?, ?)""",
            (patch_id, trigger_name, severity, logged_date, notes),
        )
        conn.commit()
        return cursor.lastrowid


def list_triggers_for_patch(patch_id: int, db_path: Path = DB_PATH) -> List[Dict[str, Any]]:
    with get_connection(db_path) as conn:
        rows = conn.execute("SELECT * FROM triggers WHERE patch_id = ?", (patch_id,)).fetchall()
        return [dict(row) for row in rows]


# --- MEASUREMENTS ---
def create_measurement(
    patch_id: int,
    area_sq_cm: float,
    image_path: Optional[str] = None,
    notes: Optional[str] = None,
    db_path: Path = DB_PATH,
) -> int:
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """INSERT INTO measurements (patch_id, area_sq_cm, image_path, notes)
               VALUES (?, ?, ?, ?)""",
            (patch_id, area_sq_cm, image_path, notes),
        )
        conn.commit()
        return cursor.lastrowid


def list_measurements_for_patch(patch_id: int, db_path: Path = DB_PATH) -> List[Dict[str, Any]]:
    with get_connection(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM measurements WHERE patch_id = ? ORDER BY measured_at DESC, id DESC", (patch_id,)
        ).fetchall()
        return [dict(row) for row in rows]


# --- JOURNAL ENTRIES ---
def create_journal_entry(
    patient_id: int,
    entry_text: str,
    mood_score: int,
    db_path: Path = DB_PATH,
) -> int:
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            "INSERT INTO journal_entries (patient_id, entry_text, mood_score) VALUES (?, ?, ?)",
            (patient_id, entry_text, mood_score),
        )
        conn.commit()
        return cursor.lastrowid


def list_journal_entries_for_patient(patient_id: int, db_path: Path = DB_PATH) -> List[Dict[str, Any]]:
    with get_connection(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM journal_entries WHERE patient_id = ? ORDER BY created_at DESC",
            (patient_id,),
        ).fetchall()
        return [dict(row) for row in rows]

