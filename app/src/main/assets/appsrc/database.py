import json
import os
import sqlite3
from pathlib import Path

from textclean import clean

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = Path(os.environ.get("CAT_DB_PATH", BASE_DIR / "data" / "cat_bkd.db"))

def get_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def clean_question_metadata(conn):
    """Buang penanda generator ([Set #N], [BatchN #N], 'modul #N') dari soal
    yang sudah ada di database. Aman dijalankan berulang kali."""
    changed = 0
    rows = conn.execute(
        "SELECT id, question, options, explanation FROM questions"
    ).fetchall()
    for row in rows:
        question = clean(row["question"])
        explanation = clean(row["explanation"])
        try:
            options = json.loads(row["options"])
            for option in options:
                option["text"] = clean(option.get("text", ""))
            options_json = json.dumps(options, ensure_ascii=False)
        except (TypeError, ValueError):
            options_json = row["options"]

        # bandingkan setelah dinormalisasi agar format JSON lama tidak memicu update
        try:
            same_options = json.loads(options_json) == json.loads(row["options"])
        except (TypeError, ValueError):
            same_options = True
        if (question == row["question"] and explanation == row["explanation"]
                and same_options):
            continue
        conn.execute(
            "UPDATE questions SET question=?, options=?, explanation=? WHERE id=?",
            (question, options_json, explanation, row["id"])
        )
        changed += 1
    return changed

def init_db():
    conn = get_db()

    conn.executescript("""
    CREATE TABLE IF NOT EXISTS questions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        category TEXT NOT NULL,
        question TEXT NOT NULL,
        options TEXT NOT NULL,
        correct_answer TEXT NOT NULL,
        explanation TEXT NOT NULL,
        difficulty TEXT DEFAULT 'sulit',
        source TEXT DEFAULT 'soal_baru',
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS sessions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        mode TEXT NOT NULL,
        started_at TEXT DEFAULT CURRENT_TIMESTAMP,
        finished_at TEXT,
        duration_seconds INTEGER DEFAULT 0,
        twk_score INTEGER DEFAULT 0,
        tiu_score INTEGER DEFAULT 0,
        tkp_score INTEGER DEFAULT 0,
        total_score INTEGER DEFAULT 0,
        status TEXT DEFAULT 'ongoing'
    );

    CREATE TABLE IF NOT EXISTS session_questions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id INTEGER NOT NULL,
        question_id INTEGER NOT NULL,
        question_order INTEGER NOT NULL,
        selected_answer TEXT,
        score INTEGER DEFAULT 0,
        is_doubtful INTEGER DEFAULT 0,
        FOREIGN KEY(session_id) REFERENCES sessions(id),
        FOREIGN KEY(question_id) REFERENCES questions(id),
        UNIQUE(session_id, question_id)
    );

    CREATE INDEX IF NOT EXISTS idx_questions_category
    ON questions(category);

    CREATE INDEX IF NOT EXISTS idx_session_questions_session
    ON session_questions(session_id);
    """)

    # Migrasi database lama tanpa menghapus data
    columns = [
        row["name"] for row in
        conn.execute("PRAGMA table_info(session_questions)")
    ]

    if "is_doubtful" not in columns:
        conn.execute("""
            ALTER TABLE session_questions
            ADD COLUMN is_doubtful INTEGER DEFAULT 0
        """)

    cleaned = clean_question_metadata(conn)

    conn.commit()
    conn.close()
    print("DATABASE SIAP!")
    print(f"Pembersihan metadata soal: {cleaned} soal dirapikan")
    print("Migrasi status ragu-ragu: OK")

if __name__ == "__main__":
    init_db()
