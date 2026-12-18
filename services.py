"""Data and business logic shared by the API routes."""
import json
import os
import random

from flask import current_app

import evaluator
import resume_ai
import resume_parser
from db import get_db

DECISIONS = ("pending", "selected", "rejected")
FEEDBACK_OPTIONS = {
    "relevance": ["Very relevant", "Relevant", "Somewhat relevant", "Not relevant"],
    "av_quality": ["Excellent", "Good", "Fair", "Poor", "Did not use audio/video"],
    "easy_to_use": ["Yes", "No"],
    "ai_accuracy": ["Very accurately", "Mostly accurately", "Partially", "Not accurately"],
}


def rows(cursor):
    return [dict(r) for r in cursor]


def one(row):
    return dict(row) if row is not None else None


def public_user(u):
    if u is None:
        return None
    return {k: u[k] for k in ("user_id", "name", "username", "email", "role", "priority", "created_at")}


def get_interview(interview_id):
    return one(get_db().execute(
        "SELECT i.*, u.name, u.username, u.email FROM interviews i JOIN users u ON u.user_id = i.user_id "
        "WHERE i.interview_id = ?", (interview_id,)).fetchone())


def interview_questions(interview_id):
    return rows(get_db().execute(
        "SELECT q.question_id, q.question_text, q.category, q.difficulty, q.keywords, q.ideal_answer, q.hint, "
        "iq.position, a.answer_id, a.answer_text, a.score, a.clarity, a.content, a.confidence, "
        "a.self_confidence, a.feedback, a.video_path, a.time_taken "
        "FROM interview_questions iq JOIN questions q ON q.question_id = iq.question_id "
        "LEFT JOIN answers a ON a.interview_id = iq.interview_id AND a.question_id = iq.question_id "
        "WHERE iq.interview_id = ? ORDER BY iq.position", (interview_id,)))


def session_questions(interview_id):
    """Questions for a live session - no keywords or model answers leak to the browser."""
    return [{"id": r["question_id"], "text": r["question_text"], "hint": r["hint"] or "",
             "answer": r["answer_text"] or "", "self_confidence": r["self_confidence"],
             "has_video": bool(r["video_path"])} for r in interview_questions(interview_id)]


def report(interview_id):
    interview = get_interview(interview_id)
    result = one(get_db().execute("SELECT * FROM results WHERE interview_id = ?", (interview_id,)).fetchone())
    questions = []
    for r in interview_questions(interview_id):
        matched, missed = evaluator.keyword_hits(r["answer_text"], r["keywords"])
        r = dict(r, matched=matched, missed=missed, has_video=bool(r["video_path"]))
        r.pop("video_path")
        questions.append(r)
    return {"interview": interview, "result": result, "questions": questions}


def pick_questions(category, difficulty, count):
    db = get_db()
    primary = [r["question_id"] for r in db.execute(
        "SELECT question_id FROM questions WHERE category = ? AND difficulty = ?", (category, difficulty))]
    random.shuffle(primary)
    chosen = primary[:count]
    if len(chosen) < count:  # top up from the other difficulties of the same domain
        others = [r["question_id"] for r in db.execute(
            "SELECT question_id FROM questions WHERE category = ? AND difficulty != ?", (category, difficulty))]
        random.shuffle(others)
        chosen += others[: count - len(chosen)]
    return chosen


def finalize_interview(interview_id):
    """Evaluate every answer, write the results row and close the interview."""
    db = get_db()
    scored = []
    for r in interview_questions(interview_id):
        res = evaluator.evaluate_answer(r["answer_text"], r["keywords"], r["ideal_answer"], r["self_confidence"])
        db.execute(
            "INSERT INTO answers (interview_id, question_id, answer_text, score, clarity, content, confidence, feedback) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?) "
            "ON CONFLICT(interview_id, question_id) DO UPDATE SET score = excluded.score, clarity = excluded.clarity, "
            "content = excluded.content, confidence = excluded.confidence, feedback = excluded.feedback",
            (interview_id, r["question_id"], r["answer_text"] or "", res["score"], res["clarity"],
             res["content"], res["confidence"], res["feedback"]))
        scored.append(res)
    s = evaluator.summarize(scored)
    db.execute(
        "INSERT INTO results (interview_id, total_score, result_status, remarks, clarity, content, confidence, "
        "strengths, improvements) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?) "
        "ON CONFLICT(interview_id) DO UPDATE SET total_score = excluded.total_score, "
        "result_status = excluded.result_status, remarks = excluded.remarks, clarity = excluded.clarity, "
        "content = excluded.content, confidence = excluded.confidence, strengths = excluded.strengths, "
        "improvements = excluded.improvements",
        (interview_id, s["total_score"], s["result_status"], s["remarks"], s["clarity"], s["content"],
         s["confidence"], s["strengths"], s["improvements"]))
    db.execute("UPDATE interviews SET status = 'completed', score = ?, completed_at = CURRENT_TIMESTAMP "
               "WHERE interview_id = ?", (s["total_score"], interview_id))
    db.commit()
    return s


def candidate_stats(user_id):
    db = get_db()
    done = rows(db.execute(
        "SELECT i.interview_id, i.interview_date, i.category, i.difficulty, i.mode, i.score, i.decision, "
        "r.result_status, r.clarity, r.content, r.confidence FROM interviews i "
        "LEFT JOIN results r ON r.interview_id = i.interview_id "
        "WHERE i.user_id = ? AND i.status = 'completed' ORDER BY i.interview_date, i.interview_id", (user_id,)))
    scores = [r["score"] or 0 for r in done]
    stats = {
        "count": len(done),
        "avg": round(sum(scores) / len(scores), 1) if scores else None,
        "best": max(scores) if scores else None,
        "last": scores[-1] if scores else None,
        "trend": round(scores[-1] - scores[-2], 1) if len(scores) >= 2 else None,
        "passed": sum(1 for r in done if r["result_status"] == "Pass"),
    }
    dims = {}
    for key in ("clarity", "content", "confidence"):
        vals = [r[key] for r in done if r[key] is not None]
        dims[key] = round(sum(vals) / len(vals), 1) if vals else None
    return done, stats, dims


def profile_for(user_id):
    db = get_db()
    p = db.execute("SELECT * FROM candidate_profiles WHERE user_id = ?", (user_id,)).fetchone()
    if p is None:
        db.execute("INSERT INTO candidate_profiles (user_id) VALUES (?)", (user_id,))
        db.commit()
        p = db.execute("SELECT * FROM candidate_profiles WHERE user_id = ?", (user_id,)).fetchone()
    p = dict(p)
    try:
        p["resume_analysis"] = json.loads(p["resume_analysis"]) if p.get("resume_analysis") else None
    except ValueError:
        p["resume_analysis"] = None
    return p


# --------------------------------------------------------------------------- resume analysis
def domain_corpus():
    """Content terms of each domain's question bank, used to score resume/domain similarity."""
    texts = {}
    for r in get_db().execute("SELECT category, question_text, keywords, ideal_answer FROM questions"):
        texts.setdefault(r["category"], []).append(
            " ".join(filter(None, [r["question_text"], (r["keywords"] or "").replace("|", " "), r["ideal_answer"]])))
    return {cat: evaluator.content_terms(" ".join(parts)) for cat, parts in texts.items()}


def merge_ai(info, ai, text, corpus):
    """Fold the LLM review into the local analysis (local NumPy scoring stays the source of domain fit)."""
    extra = resume_parser.find_skills(", ".join(ai["technical_skills"] + ai["soft_skills"]))
    skills = info["skills"] + [s for s in extra if s not in info["skills"]]
    known = {s.lower() for s in skills}
    info["skills"] = skills
    info["other_skills"] = [s for s in ai["technical_skills"] if s.lower() not in known
                            and not resume_parser.find_skills(s)][:12]
    info["domain_fit"] = resume_parser.domain_fit(skills, evaluator.content_terms(text), corpus)
    ranked = sorted(info["domain_fit"], key=lambda d: -info["domain_fit"][d]["score"])
    info["suggested_domain"] = ranked[0] if ranked else None
    exp = info["experience"]
    if exp["months"] == 0 and ai["total_experience_years"] and ai["total_experience_years"] > exp["years"]:
        exp["years"] = ai["total_experience_years"]
        exp["source"] = "ai"
    if ai["seniority"]:
        exp["level"] = ai["seniority"] if ai["seniority"] != "Fresher" else "Fresher / entry level"
    if not exp["organisations"]:
        exp["organisations"] = [e["company"] for e in ai["experience"] if e.get("company")][:6]
    info["name"] = ai["name"] or info["name"]
    if not info["certifications"] and ai["certifications"]:
        info["certifications"] = ai["certifications"]
    return info


def analyse_resume(path):
    """Local spaCy analysis, then (when a key is configured) an OpenRouter open-model review."""
    cfg = current_app.config
    text = resume_parser.extract_text(path)  # raises ResumeReadError
    corpus = domain_corpus()
    info = resume_parser.analyse_text(text, corpus)
    info["characters"] = len(text)
    key = cfg.get("OPENROUTER_API_KEY")
    if not key:
        info["ai"] = {"status": "disabled", "message": "Set OPENROUTER_API_KEY to add the AI review."}
    else:
        try:
            ai, model, seconds = resume_ai.review(text, list(corpus) or [], key, cfg.get("OPENROUTER_MODELS") or None)
            info = merge_ai(info, ai, text, corpus)
            info["ai"] = {"status": "ok", "model": model, "seconds": seconds, **ai}
        except resume_ai.ResumeAIError as exc:
            current_app.logger.warning("Resume AI review failed: %s", exc)
            info["ai"] = {"status": "error", "message": "The AI review is unavailable right now (the free "
                          "models may be rate-limited). Showing the local analysis; try Re-analyse later."}
    info["suggestions"] = resume_parser.profile_suggestions(info)
    return info


def store_resume_analysis(user_id, filename):
    """Analyse the stored resume and save the result. Returns (analysis or None, error or None)."""
    import storage
    path = storage.local_path("resumes", filename)
    try:
        if path is None:
            raise resume_parser.ResumeReadError("The resume file is missing — please upload it again.")
        info, error = analyse_resume(path), None
    except resume_parser.ResumeReadError as exc:
        info, error = {"error": str(exc)}, str(exc)
    db = get_db()
    db.execute("UPDATE candidate_profiles SET resume_analysis = ?, resume_analysed_at = CURRENT_TIMESTAMP "
               "WHERE user_id = ?", (json.dumps(info), user_id))
    db.commit()
    return info, error
