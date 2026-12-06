import os
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = Path(os.environ.get("CAT_DB_PATH", BASE_DIR / "data" / "cat_bkd.db"))

def get_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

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

    conn.commit()
    conn.close()
    print("DATABASE SIAP!")
    print("Migrasi status ragu-ragu: OK")

if __name__ == "__main__":
    init_db()
