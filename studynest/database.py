import sqlite3
from datetime import datetime

DB_FILE = "studynest.db"


def connect():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with connect() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS study_sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            subject TEXT NOT NULL, topic TEXT NOT NULL, minutes INTEGER NOT NULL,
            confidence INTEGER NOT NULL, notes TEXT DEFAULT '', created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS quiz_attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            subject TEXT NOT NULL, topic TEXT NOT NULL, score INTEGER NOT NULL,
            total INTEGER NOT NULL, created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS flashcards (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            subject TEXT NOT NULL, question TEXT NOT NULL, answer TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS planner_tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            study_date TEXT NOT NULL, start_time TEXT NOT NULL, minutes INTEGER NOT NULL,
            subject TEXT NOT NULL, topic TEXT NOT NULL, completed INTEGER DEFAULT 0
        );
        """)


def add_session(subject, topic, minutes, confidence, notes=""):
    with connect() as conn:
        conn.execute(
            "INSERT INTO study_sessions(subject,topic,minutes,confidence,notes,created_at) VALUES(?,?,?,?,?,?)",
            (subject, topic, minutes, confidence, notes, datetime.now().isoformat(timespec="seconds")),
        )


def get_sessions(limit=250):
    with connect() as conn:
        return [
            dict(r)
            for r in conn.execute("SELECT * FROM study_sessions ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall()
        ]


def add_quiz_attempt(subject, topic, score, total):
    with connect() as conn:
        conn.execute(
            "INSERT INTO quiz_attempts(subject,topic,score,total,created_at) VALUES(?,?,?,?,?)",
            (subject, topic, score, total, datetime.now().isoformat(timespec="seconds")),
        )


def get_quiz_attempts():
    with connect() as conn:
        return [dict(r) for r in conn.execute("SELECT * FROM quiz_attempts ORDER BY created_at DESC").fetchall()]


def add_flashcards(subject, cards):
    with connect() as conn:
        for card in cards:
            q, a = card.get("question", "").strip(), card.get("answer", "").strip()
            if q and a:
                conn.execute(
                    "INSERT INTO flashcards(subject,question,answer,created_at) VALUES(?,?,?,?)",
                    (subject, q, a, datetime.now().isoformat(timespec="seconds")),
                )


def get_flashcards():
    with connect() as conn:
        return [dict(r) for r in conn.execute("SELECT * FROM flashcards ORDER BY id DESC").fetchall()]


def add_task(day, start, minutes, subject, topic):
    with connect() as conn:
        conn.execute(
            "INSERT INTO planner_tasks(study_date,start_time,minutes,subject,topic) VALUES(?,?,?,?,?)",
            (str(day), str(start), minutes, subject, topic),
        )


def get_tasks():
    with connect() as conn:
        return [dict(r) for r in conn.execute("SELECT * FROM planner_tasks ORDER BY study_date,start_time").fetchall()]


def set_task_done(task_id, done):
    with connect() as conn:
        conn.execute("UPDATE planner_tasks SET completed=? WHERE id=?", (int(done), task_id))
