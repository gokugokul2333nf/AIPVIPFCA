"""SQLite access layer: connection handling, schema (report section 4.3) and seeding."""
import sqlite3

import click
from flask import current_app, g
from werkzeug.security import generate_password_hash

from seed_data import DEFAULT_ADMINS, QUESTIONS

# The six tables from the project report (users, candidate_profiles, interviews,
# questions, answers, results) keep their documented columns; extra columns that
# the features need are appended after them.
SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    user_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL,
    email       TEXT UNIQUE NOT NULL,
    password    TEXT NOT NULL,
    role        TEXT NOT NULL CHECK (role IN ('admin', 'candidate')),
    username    TEXT UNIQUE NOT NULL,
    priority    INTEGER NOT NULL DEFAULT 0,
    created_at  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS candidate_profiles (
    profile_id  INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER UNIQUE NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    phone       TEXT,
    resume      TEXT,
    skills      TEXT,
    experience  TEXT,
    updated_at  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    resume_analysis    TEXT,
    resume_analysed_at DATETIME
);

CREATE TABLE IF NOT EXISTS questions (
    question_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    question_text TEXT NOT NULL,
    category      TEXT,
    difficulty    TEXT,
    keywords      TEXT,
    ideal_answer  TEXT,
    hint          TEXT,
    created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS interviews (
    interview_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id        INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    interview_date DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    status         TEXT NOT NULL DEFAULT 'in_progress',
    score          REAL,
    category       TEXT,
    difficulty     TEXT,
    mode           TEXT NOT NULL DEFAULT 'text',
    warnings       INTEGER NOT NULL DEFAULT 0,
    decision       TEXT NOT NULL DEFAULT 'pending',
    completed_at   DATETIME
);

CREATE TABLE IF NOT EXISTS interview_questions (
    interview_id INTEGER NOT NULL REFERENCES interviews(interview_id) ON DELETE CASCADE,
    question_id  INTEGER NOT NULL REFERENCES questions(question_id) ON DELETE CASCADE,
    position     INTEGER NOT NULL,
    PRIMARY KEY (interview_id, question_id)
);

CREATE TABLE IF NOT EXISTS answers (
    answer_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    interview_id    INTEGER NOT NULL REFERENCES interviews(interview_id) ON DELETE CASCADE,
    question_id     INTEGER NOT NULL REFERENCES questions(question_id) ON DELETE CASCADE,
    answer_text     TEXT,
    score           REAL,
    clarity         REAL,
    content         REAL,
    confidence      REAL,
    self_confidence INTEGER,
    feedback        TEXT,
    video_path      TEXT,
    time_taken      INTEGER,
    UNIQUE (interview_id, question_id)
);

CREATE TABLE IF NOT EXISTS results (
    result_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    interview_id  INTEGER UNIQUE NOT NULL REFERENCES interviews(interview_id) ON DELETE CASCADE,
    total_score   REAL,
    result_status TEXT,
    remarks       TEXT,
    clarity       REAL,
    content       REAL,
    confidence    REAL,
    strengths     TEXT,
    improvements  TEXT,
    created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS attender_feedback (
    feedback_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    interview_id  INTEGER REFERENCES interviews(interview_id) ON DELETE CASCADE,
    user_id       INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    relevance     TEXT NOT NULL,
    av_quality    TEXT NOT NULL,
    easy_to_use   TEXT NOT NULL,
    ai_accuracy   TEXT NOT NULL,
    comments      TEXT,
    created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_interviews_user ON interviews(user_id);
CREATE INDEX IF NOT EXISTS idx_answers_interview ON answers(interview_id);
CREATE INDEX IF NOT EXISTS idx_questions_cat ON questions(category, difficulty);
"""


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(_exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


MIGRATIONS = {  # columns added after the first release: (table, column) -> type
    ("candidate_profiles", "resume_analysis"): "TEXT",
    ("candidate_profiles", "resume_analysed_at"): "DATETIME",
}


def migrate(db):
    for (table, column), col_type in MIGRATIONS.items():
        cols = {r[1] for r in db.execute(f"PRAGMA table_info({table})")}
        if column not in cols:
            db.execute(f"ALTER TABLE {table} ADD COLUMN {column} {col_type}")


def init_db():
    db = get_db()
    db.executescript(SCHEMA)
    migrate(db)
    seed(db)
    db.commit()


def seed(db):
    """Insert the default admins and the question bank when the tables are empty."""
    if db.execute("SELECT COUNT(*) FROM users WHERE role = 'admin'").fetchone()[0] == 0:
        for admin in DEFAULT_ADMINS:
            db.execute(
                "INSERT INTO users (name, email, password, role, username, priority) "
                "VALUES (?, ?, ?, 'admin', ?, ?)",
                (admin["name"], admin["email"], generate_password_hash(admin["password"]),
                 admin["username"], admin["priority"]),
            )
    if db.execute("SELECT COUNT(*) FROM questions").fetchone()[0] == 0:
        for q in QUESTIONS:
            db.execute(
                "INSERT INTO questions (question_text, category, difficulty, keywords, ideal_answer, hint) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (q["text"], q["category"], q["difficulty"], ", ".join(q["keywords"]),
                 q["ideal"], q["hint"]),
            )


@click.command("init-db")
def init_db_command():
    """Create the tables and seed default data."""
    init_db()
    click.echo("Database initialised.")


def init_app(app):
    app.teardown_appcontext(close_db)
    app.cli.add_command(init_db_command)
