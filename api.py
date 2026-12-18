"""JSON API consumed by the React front end (all routes under /api).

Auth is a Flask session cookie. Every non-GET request must send the CSRF token from
GET /api/session in the X-CSRF-Token header (checked in app.py).

Admin priorities: 1 view, 2 also edit questions and select/reject, 3 also delete.
"""
import functools
import os
import re

from flask import Blueprint, current_app, g, jsonify, request, send_from_directory, session
from werkzeug.security import check_password_hash, generate_password_hash

from db import get_db
from seed_data import CATEGORIES, DIFFICULTIES
from services import (DECISIONS, FEEDBACK_OPTIONS, candidate_stats, finalize_interview, get_interview,
                      one, pick_questions, profile_for, public_user, report, rows, session_questions,
                      store_resume_analysis)

bp = Blueprint("api", __name__, url_prefix="/api")
files_bp = Blueprint("files", __name__)

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
USERNAME_RE = re.compile(r"^[A-Za-z0-9_.]{3,30}$")
RESUME_EXTENSIONS = {".pdf", ".doc", ".docx", ".txt"}


class ApiError(Exception):
    def __init__(self, message, status=400, errors=None):
        super().__init__(message)
        self.message, self.status, self.errors = message, status, errors


@bp.errorhandler(ApiError)
def handle_api_error(err):
    body = {"error": err.message}
    if err.errors:
        body["errors"] = err.errors
    return jsonify(body), err.status


def body():
    if request.is_json:
        return request.get_json(silent=True) or {}
    return request.form


def require(role=None, min_priority=0):
    def decorator(view):
        @functools.wraps(view)
        def wrapped(**kwargs):
            if g.user is None:
                raise ApiError("Please log in to continue.", 401)
            if role and g.user["role"] != role:
                raise ApiError("You don't have access to this.", 403)
            if min_priority and g.user["priority"] < min_priority:
                raise ApiError(f"This needs admin priority {min_priority} or higher.", 403)
            return view(**kwargs)
        return wrapped
    return decorator


def owned_interview(interview_id):
    interview = get_interview(interview_id)
    if interview is None:
        raise ApiError("Interview not found.", 404)
    if g.user["role"] != "admin" and interview["user_id"] != g.user["user_id"]:
        raise ApiError("You don't have access to this interview.", 403)
    return interview


def interview_config():
    c = current_app.config
    return {"questions_per_interview": c["QUESTIONS_PER_INTERVIEW"], "seconds_per_question": c["SECONDS_PER_QUESTION"],
            "max_warnings": c["MAX_WARNINGS"], "pass_mark": 60}


# =========================================================================== session & auth

@bp.get("/session")
def get_session():
    return jsonify(user=public_user(g.user), csrf=session["csrf_token"], config=interview_config(),
                   categories=CATEGORIES, difficulties=DIFFICULTIES, feedback_options=FEEDBACK_OPTIONS,
                   show_default_admins=current_app.config["SHOW_DEFAULT_ADMINS"],
                   resume_ai=bool(current_app.config.get("OPENROUTER_API_KEY")))


def _start_session(user):
    csrf = session.get("csrf_token")
    session.clear()
    session["user_id"] = user["user_id"]
    session["csrf_token"] = csrf
    g.user = user


@bp.post("/auth/register")
def register():
    d = body()
    name, username, email = (str(d.get(k) or "").strip() for k in ("name", "username", "email"))
    password, confirm = str(d.get("password") or ""), str(d.get("confirm") or "")
    errors = {}
    if len(name) < 2:
        errors["name"] = "Enter your full name."
    if not USERNAME_RE.match(username):
        errors["username"] = "3-30 letters, numbers, dots or underscores."
    if not EMAIL_RE.match(email):
        errors["email"] = "Enter a valid email address."
    if len(password) < 6:
        errors["password"] = "Use at least 6 characters."
    if password != confirm:
        errors["confirm"] = "Passwords do not match."
    db = get_db()
    if "email" not in errors and db.execute("SELECT 1 FROM users WHERE lower(email) = lower(?)", (email,)).fetchone():
        errors["email"] = "An account with this email already exists."
    if "username" not in errors and db.execute(
            "SELECT 1 FROM users WHERE lower(username) = lower(?)", (username,)).fetchone():
        errors["username"] = "That username is taken."
    if errors:
        raise ApiError("Please fix the highlighted fields.", 422, errors)
    cur = db.execute("INSERT INTO users (name, email, password, role, username) VALUES (?, ?, ?, 'candidate', ?)",
                     (name, email.lower(), generate_password_hash(password), username))
    db.execute("INSERT INTO candidate_profiles (user_id) VALUES (?)", (cur.lastrowid,))
    db.commit()
    user = db.execute("SELECT * FROM users WHERE user_id = ?", (cur.lastrowid,)).fetchone()
    _start_session(user)
    return jsonify(user=public_user(user)), 201


@bp.post("/auth/login")
def login():
    d = body()
    role = "admin" if d.get("role") == "admin" else "candidate"
    ident = str(d.get("username") or "").strip()
    user = get_db().execute(
        "SELECT * FROM users WHERE (lower(username) = lower(?) OR lower(email) = lower(?)) AND role = ?",
        (ident, ident, role)).fetchone()
    if not user or not check_password_hash(user["password"], str(d.get("password") or "")):
        raise ApiError("Invalid admin credentials." if role == "admin" else "Invalid username or password.", 401)
    _start_session(user)
    return jsonify(user=public_user(user))


@bp.post("/auth/logout")
def logout():
    csrf = session.get("csrf_token")
    session.clear()
    session["csrf_token"] = csrf
    return jsonify(ok=True)


# =========================================================================== candidate

@bp.get("/dashboard")
@require("candidate")
def dashboard():
    db = get_db()
    uid = g.user["user_id"]
    done, stats, dims = candidate_stats(uid)
    active = one(db.execute("SELECT * FROM interviews WHERE user_id = ? AND status = 'in_progress' "
                            "ORDER BY interview_id DESC LIMIT 1", (uid,)).fetchone())
    profile = profile_for(uid)
    by_category = rows(db.execute(
        "SELECT category, COUNT(*) AS n, ROUND(AVG(score), 1) AS avg FROM interviews "
        "WHERE user_id = ? AND status = 'completed' GROUP BY category ORDER BY avg DESC", (uid,)))
    return jsonify(stats=stats, dims=dims, history=done[-12:], recent=list(reversed(done))[:6], active=active,
                   by_category=by_category, profile_complete=bool(profile["phone"] and profile["skills"]))


@bp.get("/profile")
@require("candidate")
def get_profile():
    return jsonify(profile=profile_for(g.user["user_id"]), user=public_user(g.user))


@bp.post("/profile")
@require("candidate")
def save_profile():
    uid = g.user["user_id"]
    prof = profile_for(uid)
    f = request.form
    name = (f.get("name") or "").strip()
    phone = (f.get("phone") or "").strip()
    skills = (f.get("skills") or "").strip()
    experience = (f.get("experience") or "").strip()
    errors = {}
    if len(name) < 2:
        errors["name"] = "Name cannot be empty."
    digits = "".join(ch for ch in phone if ch.isdigit())
    if phone and not 7 <= len(digits) <= 15:
        errors["phone"] = "Enter a valid phone number (7-15 digits)."
    resume = prof["resume"]
    file = request.files.get("resume")
    if file and file.filename:
        ext = os.path.splitext(file.filename)[1].lower()
        if ext not in RESUME_EXTENSIONS:
            errors["resume"] = "Resume must be a PDF, DOC, DOCX or TXT file."
        else:
            resume = f"user{uid}_resume{ext}"
            file.save(os.path.join(current_app.config["UPLOAD_FOLDER"], "resumes", resume))
    if errors:
        raise ApiError("Please fix the highlighted fields.", 422, errors)
    db = get_db()
    db.execute("UPDATE users SET name = ? WHERE user_id = ?", (name, uid))
    db.execute("UPDATE candidate_profiles SET phone = ?, resume = ?, skills = ?, experience = ?, "
               "updated_at = CURRENT_TIMESTAMP WHERE user_id = ?", (phone, resume, skills, experience, uid))
    db.commit()
    warning = None
    if file and file.filename:  # new resume uploaded: analyse it (local spaCy + optional OpenRouter review)
        _, warning = store_resume_analysis(uid, resume)
    return jsonify(profile=profile_for(uid), resume_warning=warning)


@bp.post("/profile/resume/analyse")
@require("candidate")
def reanalyse_my_resume():
    prof = profile_for(g.user["user_id"])
    if not prof["resume"]:
        raise ApiError("Upload a resume first.", 404)
    _, warning = store_resume_analysis(g.user["user_id"], prof["resume"])
    if warning:
        raise ApiError(warning, 422)
    return jsonify(profile=profile_for(g.user["user_id"]))


@bp.get("/question-counts")
@require()
def question_counts():
    counts = rows(get_db().execute(
        "SELECT category, difficulty, COUNT(*) AS n FROM questions GROUP BY category, difficulty"))
    return jsonify(counts=counts)


@bp.get("/interviews")
@require("candidate")
def my_interviews():
    return jsonify(interviews=rows(get_db().execute(
        "SELECT i.*, r.result_status FROM interviews i LEFT JOIN results r ON r.interview_id = i.interview_id "
        "WHERE i.user_id = ? ORDER BY i.interview_id DESC", (g.user["user_id"],))))


@bp.post("/interviews")
@require("candidate")
def create_interview():
    d = body()
    category, difficulty, mode = d.get("category"), d.get("difficulty"), d.get("mode", "text")
    if category not in CATEGORIES or difficulty not in DIFFICULTIES or mode not in ("text", "video"):
        raise ApiError("Choose a domain, difficulty and interview mode.")
    qids = pick_questions(category, difficulty, current_app.config["QUESTIONS_PER_INTERVIEW"])
    if not qids:
        raise ApiError("No questions are available for that domain yet.")
    db = get_db()
    db.execute("UPDATE interviews SET status = 'abandoned' WHERE user_id = ? AND status = 'in_progress'",
               (g.user["user_id"],))
    cur = db.execute("INSERT INTO interviews (user_id, category, difficulty, mode) VALUES (?, ?, ?, ?)",
                     (g.user["user_id"], category, difficulty, mode))
    for pos, qid in enumerate(qids):
        db.execute("INSERT INTO interview_questions (interview_id, question_id, position) VALUES (?, ?, ?)",
                   (cur.lastrowid, qid, pos))
    db.commit()
    return jsonify(interview_id=cur.lastrowid, mode=mode), 201


@bp.get("/interviews/<int:interview_id>/session")
@require("candidate")
def interview_session(interview_id):
    interview = owned_interview(interview_id)
    if interview["status"] != "in_progress":
        raise ApiError("This interview is already finished.", 409)
    return jsonify(interview=interview, questions=session_questions(interview_id), config=interview_config())


@bp.post("/interviews/<int:interview_id>/answer")
@require("candidate")
def save_answer(interview_id):
    interview = owned_interview(interview_id)
    if interview["status"] != "in_progress":
        raise ApiError("Interview already submitted.", 409)
    qid = request.form.get("question_id", type=int)
    db = get_db()
    if not db.execute("SELECT 1 FROM interview_questions WHERE interview_id = ? AND question_id = ?",
                      (interview_id, qid)).fetchone():
        raise ApiError("Question is not part of this interview.")
    video_name = None
    video = request.files.get("video")
    if video and video.filename:
        video_name = f"interview{interview_id}_q{qid}.webm"
        video.save(os.path.join(current_app.config["UPLOAD_FOLDER"], "videos", video_name))
    db.execute(
        "INSERT INTO answers (interview_id, question_id, answer_text, time_taken, self_confidence, video_path) "
        "VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT(interview_id, question_id) DO UPDATE SET "
        "answer_text = excluded.answer_text, time_taken = COALESCE(excluded.time_taken, answers.time_taken), "
        "self_confidence = COALESCE(excluded.self_confidence, answers.self_confidence), "
        "video_path = COALESCE(excluded.video_path, answers.video_path)",
        (interview_id, qid, (request.form.get("answer_text") or "")[:10000], request.form.get("time_taken", type=int),
         request.form.get("self_confidence", type=int), video_name))
    db.commit()
    return jsonify(ok=True)


@bp.post("/interviews/<int:interview_id>/warning")
@require("candidate")
def add_warning(interview_id):
    interview = owned_interview(interview_id)
    if interview["status"] != "in_progress":
        raise ApiError("Interview already submitted.", 409)
    db = get_db()
    db.execute("UPDATE interviews SET warnings = warnings + 1 WHERE interview_id = ?", (interview_id,))
    db.commit()
    warnings = db.execute("SELECT warnings FROM interviews WHERE interview_id = ?", (interview_id,)).fetchone()[0]
    return jsonify(warnings=warnings, terminate=warnings >= current_app.config["MAX_WARNINGS"])


@bp.post("/interviews/<int:interview_id>/submit")
@require("candidate")
def submit_interview(interview_id):
    interview = owned_interview(interview_id)
    if interview["status"] == "in_progress":
        finalize_interview(interview_id)
    elif interview["status"] != "completed":
        raise ApiError("This interview was abandoned.", 409)
    return jsonify(ok=True, interview_id=interview_id)


@bp.get("/interviews/<int:interview_id>/report")
@require()
def interview_report(interview_id):
    owned_interview(interview_id)
    data = report(interview_id)
    if data["result"] is None:
        raise ApiError("This interview has not been submitted yet.", 409)
    data["feedback"] = rows(get_db().execute(
        "SELECT * FROM attender_feedback WHERE interview_id = ? ORDER BY feedback_id DESC", (interview_id,)))
    if g.user["role"] == "admin":
        data["profile"] = profile_for(data["interview"]["user_id"])
    return jsonify(data)


@bp.post("/interviews/<int:interview_id>/feedback")
@require("candidate")
def platform_feedback(interview_id):
    owned_interview(interview_id)
    d = body()
    values = {k: d.get(k) for k in FEEDBACK_OPTIONS}
    bad = [k for k, v in values.items() if v not in FEEDBACK_OPTIONS[k]]
    if bad:
        raise ApiError("Please answer all required questions.", 422, {k: "Required" for k in bad})
    db = get_db()
    db.execute("INSERT INTO attender_feedback (interview_id, user_id, relevance, av_quality, easy_to_use, "
               "ai_accuracy, comments) VALUES (?, ?, ?, ?, ?, ?, ?)",
               (interview_id, g.user["user_id"], values["relevance"], values["av_quality"], values["easy_to_use"],
                values["ai_accuracy"], str(d.get("comments") or "").strip()[:2000]))
    db.commit()
    return jsonify(ok=True), 201


# =========================================================================== admin

@bp.get("/admin/dashboard")
@require("admin")
def admin_dashboard():
    db = get_db()
    totals = one(db.execute(
        "SELECT (SELECT COUNT(*) FROM users WHERE role = 'candidate') AS users, "
        "(SELECT COUNT(*) FROM interviews WHERE status = 'completed') AS interviews, "
        "(SELECT ROUND(AVG(score), 1) FROM interviews WHERE status = 'completed') AS avg_score, "
        "(SELECT COUNT(*) FROM results WHERE result_status = 'Pass') AS passed, "
        "(SELECT COUNT(*) FROM interviews WHERE decision = 'selected') AS selected, "
        "(SELECT COUNT(*) FROM interviews WHERE status = 'in_progress') AS live, "
        "(SELECT COUNT(*) FROM questions) AS questions").fetchone())
    totals["pass_rate"] = round(100 * totals["passed"] / totals["interviews"], 1) if totals["interviews"] else 0.0
    return jsonify(
        totals=totals,
        recent_users=rows(db.execute("SELECT user_id, name, username, email, created_at FROM users "
                                     "WHERE role = 'candidate' ORDER BY user_id DESC LIMIT 6")),
        recent_interviews=rows(db.execute(
            "SELECT i.interview_id, i.category, i.difficulty, i.score, i.interview_date, i.decision, u.username, u.name "
            "FROM interviews i JOIN users u ON u.user_id = i.user_id WHERE i.status = 'completed' "
            "ORDER BY i.interview_id DESC LIMIT 6")),
        leaderboard=rows(db.execute(
            "SELECT u.user_id, u.username, u.name, COUNT(i.interview_id) AS interviews, ROUND(AVG(i.score), 1) AS avg_score, "
            "MAX(i.score) AS best, MIN(i.score) AS worst FROM users u "
            "LEFT JOIN interviews i ON i.user_id = u.user_id AND i.status = 'completed' WHERE u.role = 'candidate' "
            "GROUP BY u.user_id ORDER BY avg_score DESC NULLS LAST, u.username LIMIT 10")),
        difficulty=rows(db.execute(
            "SELECT q.difficulty, COUNT(DISTINCT q.question_id) AS questions, COUNT(a.answer_id) AS answered, "
            "ROUND(AVG(a.score), 1) AS avg_score FROM questions q "
            "LEFT JOIN answers a ON a.question_id = q.question_id AND a.score IS NOT NULL GROUP BY q.difficulty "
            "ORDER BY CASE q.difficulty WHEN 'Easy' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END")),
        domains=rows(db.execute(
            "SELECT category, COUNT(*) AS n, ROUND(AVG(score), 1) AS avg_score FROM interviews "
            "WHERE status = 'completed' GROUP BY category ORDER BY n DESC")),
        trend=rows(db.execute(
            "SELECT * FROM (SELECT date(interview_date) AS day, ROUND(AVG(score), 1) AS avg, COUNT(*) AS n "
            "FROM interviews WHERE status = 'completed' GROUP BY day ORDER BY day DESC LIMIT 14) ORDER BY day")),
    )


@bp.get("/admin/users")
@require("admin")
def admin_users():
    return jsonify(users=rows(get_db().execute(
        "SELECT u.user_id, u.name, u.username, u.email, u.created_at, p.phone, p.skills, p.resume, "
        "json_extract(p.resume_analysis, '$.suggested_domain') AS resume_domain, "
        "json_extract(p.resume_analysis, '$.experience.years') AS resume_years, "
        "json_extract(p.resume_analysis, '$.quality') AS resume_quality, "
        "COUNT(i.interview_id) AS interviews, ROUND(AVG(i.score), 1) AS avg_score FROM users u "
        "LEFT JOIN candidate_profiles p ON p.user_id = u.user_id "
        "LEFT JOIN interviews i ON i.user_id = u.user_id AND i.status = 'completed' "
        "WHERE u.role = 'candidate' GROUP BY u.user_id ORDER BY u.user_id DESC")))


def _candidate(user_id):
    user = get_db().execute("SELECT * FROM users WHERE user_id = ? AND role = 'candidate'", (user_id,)).fetchone()
    if user is None:
        raise ApiError("Candidate not found.", 404)
    return user


@bp.get("/admin/users/<int:user_id>")
@require("admin")
def admin_user(user_id):
    user = _candidate(user_id)
    done, stats, dims = candidate_stats(user_id)
    return jsonify(user=public_user(user), profile=profile_for(user_id), stats=stats, dims=dims,
                   history=done[-12:],
                   interviews=rows(get_db().execute(
                       "SELECT * FROM interviews WHERE user_id = ? ORDER BY interview_id DESC", (user_id,))))


def _unlink(path):
    try:
        os.remove(path)
    except OSError:
        pass


def _remove_videos(interview_ids):
    folder = os.path.join(current_app.config["UPLOAD_FOLDER"], "videos")
    for iid in interview_ids:
        for a in get_db().execute("SELECT video_path FROM answers WHERE interview_id = ? AND video_path IS NOT NULL",
                                  (iid,)):
            _unlink(os.path.join(folder, a["video_path"]))


@bp.post("/admin/users/<int:user_id>/resume/analyse")
@require("admin", 2)
def admin_reanalyse_resume(user_id):
    _candidate(user_id)
    prof = profile_for(user_id)
    if not prof["resume"]:
        raise ApiError("This candidate hasn't uploaded a resume.", 404)
    _, warning = store_resume_analysis(user_id, prof["resume"])
    if warning:
        raise ApiError(warning, 422)
    return jsonify(profile=profile_for(user_id))


@bp.delete("/admin/users/<int:user_id>")
@require("admin", 3)
def admin_delete_user(user_id):
    _candidate(user_id)
    db = get_db()
    _remove_videos([r["interview_id"] for r in db.execute("SELECT interview_id FROM interviews WHERE user_id = ?",
                                                         (user_id,))])
    prof = profile_for(user_id)
    if prof["resume"]:
        _unlink(os.path.join(current_app.config["UPLOAD_FOLDER"], "resumes", prof["resume"]))
    db.execute("DELETE FROM users WHERE user_id = ?", (user_id,))
    db.commit()
    return jsonify(ok=True)


@bp.get("/admin/interviews")
@require("admin")
def admin_interviews():
    sql = ("SELECT i.*, u.username, u.name, r.result_status FROM interviews i JOIN users u ON u.user_id = i.user_id "
           "LEFT JOIN results r ON r.interview_id = i.interview_id WHERE 1 = 1")
    args = []
    status, decision, category = (request.args.get(k, "") for k in ("status", "decision", "category"))
    q = request.args.get("q", "").strip()
    if status in ("completed", "in_progress", "abandoned"):
        sql += " AND i.status = ?"
        args.append(status)
    if decision in DECISIONS:
        sql += " AND i.decision = ?"
        args.append(decision)
    if category in CATEGORIES:
        sql += " AND i.category = ?"
        args.append(category)
    if q:
        sql += " AND (u.name LIKE ? OR u.username LIKE ? OR u.email LIKE ?)"
        args += [f"%{q}%"] * 3
    return jsonify(interviews=rows(get_db().execute(sql + " ORDER BY i.interview_id DESC", args)))


@bp.get("/admin/interviews/<int:interview_id>")
@require("admin")
def admin_interview(interview_id):
    owned_interview(interview_id)
    data = report(interview_id)
    data["profile"] = profile_for(data["interview"]["user_id"])
    data["feedback"] = rows(get_db().execute(
        "SELECT * FROM attender_feedback WHERE interview_id = ? ORDER BY feedback_id DESC", (interview_id,)))
    return jsonify(data)


@bp.post("/admin/interviews/<int:interview_id>/decision")
@require("admin", 2)
def admin_decision(interview_id):
    interview = owned_interview(interview_id)
    d = body()
    decision = d.get("decision")
    if decision not in DECISIONS:
        raise ApiError("Unknown decision.")
    if interview["status"] != "completed" and decision != "pending":
        raise ApiError("Only completed interviews can be selected or rejected.", 409)
    db = get_db()
    db.execute("UPDATE interviews SET decision = ? WHERE interview_id = ?", (decision, interview_id))
    remarks = str(d.get("remarks") or "").strip()
    if remarks:
        db.execute("UPDATE results SET remarks = ? WHERE interview_id = ?", (remarks[:2000], interview_id))
    db.commit()
    return jsonify(ok=True, decision=decision)


@bp.delete("/admin/interviews/<int:interview_id>")
@require("admin", 3)
def admin_delete_interview(interview_id):
    owned_interview(interview_id)
    _remove_videos([interview_id])
    db = get_db()
    db.execute("DELETE FROM interviews WHERE interview_id = ?", (interview_id,))
    db.commit()
    return jsonify(ok=True)


def _question_payload():
    d = body()
    data = {k: str(d.get(k) or "").strip()
            for k in ("question_text", "category", "difficulty", "keywords", "ideal_answer", "hint")}
    errors = {}
    if len(data["question_text"]) < 10:
        errors["question_text"] = "At least 10 characters."
    if data["category"] not in CATEGORIES:
        errors["category"] = "Choose a domain."
    if data["difficulty"] not in DIFFICULTIES:
        errors["difficulty"] = "Choose a difficulty."
    if not data["keywords"]:
        errors["keywords"] = "Add at least one keyword so answers can be scored."
    if errors:
        raise ApiError("Please fix the highlighted fields.", 422, errors)
    return data


@bp.get("/admin/questions")
@require("admin")
def admin_questions():
    sql = ("SELECT q.*, COUNT(a.answer_id) AS answered, ROUND(AVG(a.score), 1) AS avg_score, "
           "(SELECT COUNT(*) FROM interview_questions iq WHERE iq.question_id = q.question_id) AS used "
           "FROM questions q LEFT JOIN answers a ON a.question_id = q.question_id AND a.score IS NOT NULL WHERE 1 = 1")
    args = []
    category, difficulty, q = (request.args.get(k, "").strip() for k in ("category", "difficulty", "q"))
    if category in CATEGORIES:
        sql += " AND q.category = ?"
        args.append(category)
    if difficulty in DIFFICULTIES:
        sql += " AND q.difficulty = ?"
        args.append(difficulty)
    if q:
        sql += " AND (q.question_text LIKE ? OR q.keywords LIKE ?)"
        args += [f"%{q}%"] * 2
    sql += (" GROUP BY q.question_id ORDER BY q.category, "
            "CASE q.difficulty WHEN 'Easy' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END, q.question_id")
    return jsonify(questions=rows(get_db().execute(sql, args)))


@bp.post("/admin/questions")
@require("admin", 2)
def admin_add_question():
    data = _question_payload()
    db = get_db()
    cur = db.execute("INSERT INTO questions (question_text, category, difficulty, keywords, ideal_answer, hint) "
                     "VALUES (:question_text, :category, :difficulty, :keywords, :ideal_answer, :hint)", data)
    db.commit()
    return jsonify(question_id=cur.lastrowid), 201


@bp.put("/admin/questions/<int:question_id>")
@require("admin", 2)
def admin_edit_question(question_id):
    db = get_db()
    if not db.execute("SELECT 1 FROM questions WHERE question_id = ?", (question_id,)).fetchone():
        raise ApiError("Question not found.", 404)
    data = dict(_question_payload(), question_id=question_id)
    db.execute("UPDATE questions SET question_text = :question_text, category = :category, difficulty = :difficulty, "
               "keywords = :keywords, ideal_answer = :ideal_answer, hint = :hint WHERE question_id = :question_id", data)
    db.commit()
    return jsonify(ok=True)


@bp.delete("/admin/questions/<int:question_id>")
@require("admin", 3)
def admin_delete_question(question_id):
    db = get_db()
    used = db.execute("SELECT COUNT(*) FROM interview_questions WHERE question_id = ?", (question_id,)).fetchone()[0]
    if used:
        raise ApiError(f"This question is part of {used} interview(s), so it is kept to preserve their reports. "
                       "Edit it instead.", 409)
    db.execute("DELETE FROM questions WHERE question_id = ?", (question_id,))
    db.commit()
    return jsonify(ok=True)


@bp.get("/admin/feedback")
@require("admin")
def admin_feedback():
    db = get_db()
    summary = {f: rows(db.execute(f"SELECT {f} AS value, COUNT(*) AS n FROM attender_feedback "
                                  f"GROUP BY {f} ORDER BY n DESC")) for f in FEEDBACK_OPTIONS}
    return jsonify(summary=summary, feedback=rows(db.execute(
        "SELECT f.*, u.username, u.name, i.category FROM attender_feedback f JOIN users u ON u.user_id = f.user_id "
        "LEFT JOIN interviews i ON i.interview_id = f.interview_id ORDER BY f.feedback_id DESC")))


@bp.route("/<path:_unused>", methods=["GET", "POST", "PUT", "DELETE"])
def api_not_found(_unused):
    raise ApiError("Not found.", 404)


# =========================================================================== protected files

@files_bp.get("/files/resume/<int:user_id>")
def resume_file(user_id):
    if g.user is None or (g.user["role"] != "admin" and g.user["user_id"] != user_id):
        return jsonify(error="Forbidden"), 403
    prof = get_db().execute("SELECT resume FROM candidate_profiles WHERE user_id = ?", (user_id,)).fetchone()
    if not prof or not prof["resume"]:
        return jsonify(error="No resume uploaded."), 404
    return send_from_directory(os.path.join(current_app.config["UPLOAD_FOLDER"], "resumes"), prof["resume"],
                               as_attachment=True)


@files_bp.get("/files/video/<int:answer_id>")
def answer_video(answer_id):
    row = get_db().execute(
        "SELECT a.video_path, i.user_id FROM answers a JOIN interviews i ON i.interview_id = a.interview_id "
        "WHERE a.answer_id = ?", (answer_id,)).fetchone()
    if row is None or not row["video_path"]:
        return jsonify(error="Not found"), 404
    if g.user is None or (g.user["role"] != "admin" and g.user["user_id"] != row["user_id"]):
        return jsonify(error="Forbidden"), 403
    return send_from_directory(os.path.join(current_app.config["UPLOAD_FOLDER"], "videos"), row["video_path"],
                               mimetype="video/webm")
