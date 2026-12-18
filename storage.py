"""Uploaded files (resumes and video answers).

Files are written to UPLOAD_FOLDER. With PostgreSQL configured (serverless hosting) they are also kept in the
stored_files table, and read back from there, so any server instance can serve or analyse them.
"""
import os

from flask import current_app

from db import get_db, is_postgres


def _path(kind, name):
    return os.path.join(current_app.config["UPLOAD_FOLDER"], kind, name)


def save(kind, name, file):
    """Save a werkzeug FileStorage under kind ('resumes' or 'videos')."""
    path = _path(kind, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    file.save(path)
    if is_postgres():
        with open(path, "rb") as fh:
            data = fh.read()
        db = get_db()
        db.execute("INSERT INTO stored_files (kind, name, data) VALUES (?, ?, ?) ON CONFLICT (kind, name) "
                   "DO UPDATE SET data = excluded.data RETURNING kind", (kind, name, data))
        db.commit()


def local_path(kind, name):
    """Path of the file on this instance (fetched from the database when needed), or None if it doesn't exist."""
    path = _path(kind, name)
    if is_postgres():  # always refresh: another instance may have replaced the file
        row = get_db().execute("SELECT data FROM stored_files WHERE kind = ? AND name = ?", (kind, name)).fetchone()
        if row is None:
            return None
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as fh:
            fh.write(row["data"])
        return path
    return path if os.path.isfile(path) else None


def delete(kind, name):
    try:
        os.remove(_path(kind, name))
    except OSError:
        pass
    if is_postgres():
        get_db().execute("DELETE FROM stored_files WHERE kind = ? AND name = ?", (kind, name))
