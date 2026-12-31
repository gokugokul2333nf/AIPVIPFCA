"""AI-Powered Virtual Interview Platform for Candidate Assessment.

Flask serves the JSON API under /api, protected uploads under /files, and the built
React app (frontend/dist) for every other path.
"""
import os
import secrets

from flask import Flask, g, jsonify, request, send_from_directory, session

import db

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DIST_DIR = os.path.join(BASE_DIR, "frontend", "dist")


def load_dotenv(path=os.path.join(BASE_DIR, ".env")):
    """Minimal .env reader (KEY=value lines); real environment variables win."""
    if not os.path.isfile(path):
        return
    with open(path) as fh:
        for line in fh:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def create_app(test_config=None):
    load_dotenv()
    # Serverless hosts (Vercel) have a read-only code directory: keep the database and uploads in /tmp.
    # Note /tmp is per instance and wiped on cold starts, so data there is temporary.
    instance = "/tmp/ai-virtual-interviewer" if os.environ.get("VERCEL") else os.path.join(BASE_DIR, "instance")
    app = Flask(__name__, instance_path=instance, static_folder=None)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY") or _load_or_create_secret(instance),
        # Shared PostgreSQL (e.g. Neon on Vercel); unset = local SQLite file
        DATABASE_URL=next((os.environ[k] for k in ("DATABASE_URL", "POSTGRES_URL", "NEON_DATABASE_URL",
                                                   "NEON_POSTGRES_URL") if os.environ.get(k)), ""),
        DATABASE=os.path.join(app.instance_path, "interview.sqlite3"),
        UPLOAD_FOLDER=os.path.join(app.instance_path, "uploads"),
        MAX_CONTENT_LENGTH=60 * 1024 * 1024,  # video answers can be large
        QUESTIONS_PER_INTERVIEW=10,
        SECONDS_PER_QUESTION=120,
        MAX_WARNINGS=3,
        # The sign-in page lists the default admin logins only on a local copy that still uses them
        SHOW_DEFAULT_ADMINS=not os.environ.get("VERCEL") and not db.admin_passwords_from_env(),
        CSRF_ENABLED=True,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=bool(os.environ.get("VERCEL")),  # always HTTPS there; local runs use http
        # Resume AI review via OpenRouter (open-weights models); unset = local spaCy analysis only
        OPENROUTER_API_KEY=os.environ.get("OPENROUTER_API_KEY", ""),
        OPENROUTER_MODELS=[m.strip() for m in os.environ.get("OPENROUTER_MODELS", "").split(",") if m.strip()],
    )
    if test_config:
        app.config.update(test_config)

    os.makedirs(app.instance_path, exist_ok=True)
    for sub in ("resumes", "videos"):
        os.makedirs(os.path.join(app.config["UPLOAD_FOLDER"], sub), exist_ok=True)

    db.init_app(app)
    with app.app_context():
        db.init_db()
        if app.config["DATABASE_URL"] and not os.environ.get("SECRET_KEY"):
            app.config["SECRET_KEY"] = db.shared_secret()  # same key on every serverless instance

    from api import bp as api_bp, files_bp

    app.register_blueprint(api_bp)
    app.register_blueprint(files_bp)

    @app.before_request
    def load_user_and_check_csrf():
        if "csrf_token" not in session:
            session["csrf_token"] = secrets.token_urlsafe(32)
        g.user = None
        uid = session.get("user_id")
        if uid is not None:
            g.user = db.get_db().execute("SELECT * FROM users WHERE user_id = ?", (uid,)).fetchone()
            if g.user is not None and g.user["role"] == "admin" and session.get("pw") != db.password_stamp(g.user):
                g.user = None  # the admin password was changed after this sign-in
            if g.user is None:
                session.pop("user_id", None)
        if request.method not in ("GET", "HEAD", "OPTIONS") and app.config["CSRF_ENABLED"]:
            token = request.headers.get("X-CSRF-Token") or request.form.get("csrf_token") or ""
            if not secrets.compare_digest(token, session["csrf_token"]):
                return jsonify(error="Your session expired. Reload the page and try again."), 400

    @app.errorhandler(413)
    def too_large(_err):
        return jsonify(error="That file is too large."), 413

    @app.get("/", defaults={"path": ""})
    @app.get("/<path:path>")
    def spa(path):
        """Serve the React build; unknown paths fall back to index.html for client-side routing."""
        if path and os.path.isfile(os.path.join(DIST_DIR, path)):
            return send_from_directory(DIST_DIR, path)
        if not os.path.isfile(os.path.join(DIST_DIR, "index.html")):
            return ("The React front end has not been built yet. Run `npm install && npm run build` in "
                    "frontend/, or use `npm run dev` and open http://localhost:5173.", 503)
        response = send_from_directory(DIST_DIR, "index.html")
        response.headers["Cache-Control"] = "no-cache"
        return response

    return app


def _load_or_create_secret(folder):
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, "secret_key")
    if not os.path.exists(path):
        with open(path, "w") as f:
            f.write(secrets.token_hex(32))
    with open(path) as f:
        return f.read().strip()


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=int(os.environ.get("PORT", 5050)),
                     debug=os.environ.get("FLASK_DEBUG") == "1")
