"""
database.py
Handles all persistence: user profiles, saved recommendations, and
skill-progress tracking over time. Uses SQLite so the whole project
runs with zero external database setup.
"""

import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

DB_PATH = Path(__file__).parent / "career_recommender.db"


@contextmanager
def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    """Create tables if they don't exist yet. Safe to call every app start."""
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS profiles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                skills TEXT NOT NULL,
                interests TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS recommendations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                career_id TEXT NOT NULL,
                career_title TEXT NOT NULL,
                match_score REAL NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS progress_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                skill TEXT NOT NULL,
                proficiency INTEGER NOT NULL,
                logged_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        """)


def get_or_create_user(name: str) -> int:
    name = name.strip()
    with get_connection() as conn:
        row = conn.execute("SELECT id FROM users WHERE name = ?", (name,)).fetchone()
        if row:
            return row["id"]
        cur = conn.execute(
            "INSERT INTO users (name, created_at) VALUES (?, ?)",
            (name, datetime.now().isoformat()),
        )
        return cur.lastrowid


def list_users():
    with get_connection() as conn:
        return [r["name"] for r in conn.execute("SELECT name FROM users ORDER BY name")]


def save_profile(user_id: int, skills: list[str], interests: str):
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO profiles (user_id, skills, interests, created_at) VALUES (?, ?, ?, ?)",
            (user_id, ",".join(skills), interests, datetime.now().isoformat()),
        )


def save_recommendations(user_id: int, ranked_matches: list[dict]):
    with get_connection() as conn:
        now = datetime.now().isoformat()
        for match in ranked_matches:
            conn.execute(
                """INSERT INTO recommendations
                   (user_id, career_id, career_title, match_score, created_at)
                   VALUES (?, ?, ?, ?, ?)""",
                (user_id, match["id"], match["title"], match["score"], now),
            )


def log_progress(user_id: int, skill: str, proficiency: int):
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO progress_log (user_id, skill, proficiency, logged_at) VALUES (?, ?, ?, ?)",
            (user_id, skill.strip().lower(), proficiency, datetime.now().isoformat()),
        )


def get_progress_history(user_id: int):
    with get_connection() as conn:
        rows = conn.execute(
            """SELECT skill, proficiency, logged_at FROM progress_log
               WHERE user_id = ? ORDER BY logged_at ASC""",
            (user_id,),
        ).fetchall()
        return [dict(r) for r in rows]


def get_recommendation_history(user_id: int):
    with get_connection() as conn:
        rows = conn.execute(
            """SELECT career_title, match_score, created_at FROM recommendations
               WHERE user_id = ? ORDER BY created_at DESC""",
            (user_id,),
        ).fetchall()
        return [dict(r) for r in rows]
