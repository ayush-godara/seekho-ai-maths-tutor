import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from app.config import get_settings


def _ensure_parent_dir(db_path: str) -> Path:
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def init_db(db_path: str | None = None) -> None:
    resolved_path = _ensure_parent_dir(db_path or get_settings().database_path)
    with sqlite3.connect(resolved_path) as conn:
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS learning_sessions (
                id TEXT PRIMARY KEY,
                question TEXT NOT NULL,
                recognized_attempt TEXT NOT NULL,
                created_at TEXT NOT NULL,
                analysis_result TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS solution_steps (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                step_number INTEGER NOT NULL,
                expression TEXT NOT NULL,
                status TEXT NOT NULL,
                error_category TEXT NOT NULL,
                FOREIGN KEY (session_id) REFERENCES learning_sessions(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS tutoring_interactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                message_type TEXT NOT NULL,
                message TEXT NOT NULL,
                hint_level INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL,
                FOREIGN KEY (session_id) REFERENCES learning_sessions(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS learner_progress (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL UNIQUE,
                failed_attempts INTEGER NOT NULL DEFAULT 0,
                understanding_status TEXT NOT NULL,
                concept TEXT NOT NULL,
                final_reflection TEXT,
                state_json TEXT NOT NULL,
                FOREIGN KEY (session_id) REFERENCES learning_sessions(id) ON DELETE CASCADE
            );
            """
        )
        conn.commit()


@contextmanager
def get_connection(db_path: str | None = None) -> Iterator[sqlite3.Connection]:
    resolved_path = _ensure_parent_dir(db_path or get_settings().database_path)
    conn = sqlite3.connect(resolved_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()
