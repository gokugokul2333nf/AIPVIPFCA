"""Database access layer: connection handling, schema (report section 4.3) and seeding.

SQLite is used locally and in tests. When DATABASE_URL (or POSTGRES_URL) is set, e.g. a Neon database on
Vercel, the same queries run on PostgreSQL through a thin adapter, so every serverless instance shares
one database.
"""
import datetime as dt
import decimal
import hashlib
import os
import re
import secrets
import sqlite3

import click
from flask import current_app, g
from werkzeug.security import check_password_hash, generate_password_hash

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

CREATE TABLE IF NOT EXISTS app_settings (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS stored_files (
    kind  TEXT NOT NULL,
    name  TEXT NOT NULL,
    data  BLOB NOT NULL,
    PRIMARY KEY (kind, name)
);

CREATE INDEX IF NOT EXISTS idx_interviews_user ON interviews(user_id);
CREATE INDEX IF NOT EXISTS idx_answers_interview ON answers(interview_id);
CREATE INDEX IF NOT EXISTS idx_questions_cat ON questions(category, difficulty);
"""


def is_postgres(app=None):
    return bool((app or current_app).config.get("DATABASE_URL"))


def get_db():
    if "db" not in g:
        if is_postgres():
            g.db = PgConnection(current_app.config["DATABASE_URL"])
        else:
            g.db = sqlite3.connect(current_app.config["DATABASE"])
            g.db.row_factory = sqlite3.Row
            g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(_exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


# --------------------------------------------------------------------------- PostgreSQL adapter
PG_SCHEMA = (SCHEMA.replace("INTEGER PRIMARY KEY AUTOINCREMENT", "SERIAL PRIMARY KEY")
             .replace("DATETIME", "TIMESTAMP").replace(" REAL", " DOUBLE PRECISION").replace(" BLOB", " BYTEA"))
JSON_EXTRACT_RE = re.compile(r"json_extract\(([\w.]+), '\$\.([\w.]+)'\)")
ROUND_AVG_RE = re.compile(r"ROUND\((AVG\([^()]*\)), (\d)\)")


NAMED_PARAM_RE = re.compile(r"(?<![:\w]):([A-Za-z_]\w*)")


def _translate(sql, params):
    """SQLite dialect -> PostgreSQL for the handful of differences this app uses."""
    if params is not None:
        sql = sql.replace("%", "%%")
        sql = NAMED_PARAM_RE.sub(r"%(\1)s", sql) if isinstance(params, dict) else sql.replace("?", "%s")
    sql = JSON_EXTRACT_RE.sub(lambda m: "(%s::jsonb #> '{%s}')" % (m.group(1), m.group(2).replace(".", ",")), sql)
    sql = ROUND_AVG_RE.sub(r"ROUND(CAST(\1 AS NUMERIC), \2)", sql)
    return re.sub(r"\bLIKE\b", "ILIKE", sql)  # SQLite's LIKE is case-insensitive


def _plain(value):
    """Match what sqlite3 returns: timestamps as 'YYYY-MM-DD HH:MM:SS' text, numerics as float."""
    if isinstance(value, dt.datetime):
        return value.replace(microsecond=0, tzinfo=None).isoformat(sep=" ")
    if isinstance(value, dt.date):
        return value.isoformat()
    if isinstance(value, decimal.Decimal):
        return float(value)
    if isinstance(value, memoryview):
        return bytes(value)
    return value


class Row(dict):
    """dict that also supports row[0], like sqlite3.Row."""

    def __init__(self, columns, values):
        super().__init__(zip(columns, values))
        self._values = values

    def __getitem__(self, key):
        return self._values[key] if isinstance(key, int) else super().__getitem__(key)


def _row_factory(cursor):
    columns = [c.name for c in cursor.description or []]
    return lambda values: Row(columns, [_plain(v) for v in values])


class PgCursor:
    def __init__(self, cursor, lastrowid=None):
        self._cursor, self.lastrowid = cursor, lastrowid
        self.rowcount = cursor.rowcount

    def fetchone(self):
        return self._cursor.fetchone() if self._cursor.description else None

    def fetchall(self):
        return self._cursor.fetchall() if self._cursor.description else []

    def __iter__(self):
        return iter(self.fetchall())


class PgConnection:
    def __init__(self, url):
        import psycopg  # only needed when a Postgres URL is configured
        self._conn = psycopg.connect(url, row_factory=_row_factory, prepare_threshold=None, connect_timeout=10)

    def execute(self, sql, params=None):
        sql = _translate(sql, params)
        insert = sql.lstrip().upper().startswith("INSERT") and "RETURNING" not in sql.upper()
        if insert:
            sql += " RETURNING *"
        if params is not None and not isinstance(params, dict):
            params = tuple(params)
        cur = self._conn.execute(sql, params)
        lastrowid = None
        if insert:
            row = cur.fetchone()
            lastrowid = row[0] if row else None
        return PgCursor(cur, lastrowid)

    def executescript(self, script):
        for statement in filter(str.strip, script.split(";")):
            self._conn.execute(statement)

    def commit(self):
        self._conn.commit()

    def rollback(self):
        self._conn.rollback()

    def close(self):
        self._conn.close()


MIGRATIONS = {  # columns added after the first release: (table, column) -> type
    ("candidate_profiles", "resume_analysis"): "TEXT",
    ("candidate_profiles", "resume_analysed_at"): "DATETIME",
}


def migrate(db):
    if isinstance(db, PgConnection):
        for (table, column), col_type in MIGRATIONS.items():
            db.execute(f"ALTER TABLE {table} ADD COLUMN IF NOT EXISTS {column} {col_type.replace('DATETIME', 'TIMESTAMP')}")
        return
    for (table, column), col_type in MIGRATIONS.items():
        cols = {r[1] for r in db.execute(f"PRAGMA table_info({table})")}
        if column not in cols:
            db.execute(f"ALTER TABLE {table} ADD COLUMN {column} {col_type}")


def init_db():
    db = get_db()
    if isinstance(db, PgConnection):
        # serverless instances may cold-start together: one at a time creates and seeds the schema
        db.execute("SELECT pg_advisory_xact_lock(727274)")
        db.executescript(PG_SCHEMA)
    else:
        db.executescript(SCHEMA)
    migrate(db)
    seed(db)
    apply_admin_passwords(db)
    db.commit()


def shared_secret():
    """A secret key stored in the database, so every server instance signs sessions the same way."""
    db = get_db()
    db.execute("INSERT INTO app_settings (key, value) VALUES (?, ?) ON CONFLICT (key) DO NOTHING",
               ("secret_key", secrets.token_hex(32)))
    db.commit()
    return db.execute("SELECT value FROM app_settings WHERE key = ?", ("secret_key",)).fetchone()[0]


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


def admin_passwords_from_env():
    """New passwords for the default admins, from ADMIN1_PASSWORD, ADMIN2_PASSWORD and ADMIN3_PASSWORD."""
    found = {a["username"]: os.environ.get(a["username"].upper() + "_PASSWORD") for a in DEFAULT_ADMINS}
    return {username: password for username, password in found.items() if password}


def apply_admin_passwords(db):
    for username, password in admin_passwords_from_env().items():
        admin = db.execute("SELECT * FROM users WHERE username = ? AND role = 'admin'", (username,)).fetchone()
        if admin and not check_password_hash(admin["password"], password):
            db.execute("UPDATE users SET password = ? WHERE user_id = ?",
                       (generate_password_hash(password), admin["user_id"]))


def password_stamp(user):
    """Kept in the session so that changing a password ends the sign-ins made with the old one."""
    return hashlib.sha256(user["password"].encode()).hexdigest()[:16]


@click.command("init-db")
def init_db_command():
    """Create the tables and seed default data."""
    init_db()
    click.echo("Database initialised.")


def init_app(app):
    app.teardown_appcontext(close_db)
    app.cli.add_command(init_db_command)
