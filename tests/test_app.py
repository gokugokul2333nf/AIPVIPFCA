"""System tests for the JSON API (auth, profile, interview, evaluation, feedback, tracking,
admin roles, validation) plus unit tests for the evaluator."""
import io
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import evaluator  # noqa: E402
import resume_ai  # noqa: E402
import resume_parser  # noqa: E402
from app import create_app  # noqa: E402
from db import get_db  # noqa: E402


@pytest.fixture
def app(tmp_path):
    if os.environ.get("TEST_DATABASE_URL"):  # fresh schema per test, like a new SQLite file
        import psycopg
        with psycopg.connect(os.environ["TEST_DATABASE_URL"], autocommit=True) as conn:
            conn.execute("DROP SCHEMA public CASCADE")
            conn.execute("CREATE SCHEMA public")
    app = create_app({
        "TESTING": True,
        "DATABASE": str(tmp_path / "test.sqlite3"),
        "UPLOAD_FOLDER": str(tmp_path / "uploads"),
        "SECRET_KEY": "test",
        "QUESTIONS_PER_INTERVIEW": 5,
        "OPENROUTER_API_KEY": "",  # never call the network from tests; the AI layer is mocked below
        "DATABASE_URL": os.environ.get("TEST_DATABASE_URL", ""),  # set to run the suite on PostgreSQL
    })
    os.makedirs(tmp_path / "uploads" / "resumes", exist_ok=True)
    os.makedirs(tmp_path / "uploads" / "videos", exist_ok=True)
    return app


class Api:
    """Test client that sends the CSRF header the React app sends."""

    def __init__(self, client):
        self.c = client
        self.token = client.get("/api/session").get_json()["csrf"]

    def get(self, url):
        return self.c.get(url)

    def _send(self, method, url, json=None, data=None):
        kw = {"headers": {"X-CSRF-Token": self.token}}
        if data is not None:
            kw.update(data=data, content_type="multipart/form-data")
        elif json is not None:
            kw["json"] = json
        return getattr(self.c, method)(url, **kw)

    def post(self, url, json=None, data=None):
        return self._send("post", url, json, data)

    def put(self, url, json=None):
        return self._send("put", url, json)

    def delete(self, url):
        return self._send("delete", url)


@pytest.fixture
def api(app):
    return Api(app.test_client())


def new_api(app):
    return Api(app.test_client())


def register(api, username="tarun", email="tarun@example.com", password="secret12"):
    return api.post("/api/auth/register", json={"name": "Tarun Kumar", "username": username, "email": email,
                                                "password": password, "confirm": password})


def admin_login(api, username="admin1", password="admin123"):
    return api.post("/api/auth/login", json={"username": username, "password": password, "role": "admin"})


def make_app(tmp_path):
    return create_app({"TESTING": True, "DATABASE": str(tmp_path / "admins.sqlite3"), "DATABASE_URL": "",
                       "UPLOAD_FOLDER": str(tmp_path / "uploads"), "SECRET_KEY": "test"})


def test_admin_passwords_from_environment(tmp_path, monkeypatch):
    for n in (1, 2, 3):
        monkeypatch.delenv(f"ADMIN{n}_PASSWORD", raising=False)
    monkeypatch.delenv("VERCEL", raising=False)
    old = new_api(make_app(tmp_path))
    assert old.get("/api/session").get_json()["show_default_admins"] is True
    assert admin_login(old).status_code == 200
    assert old.get("/api/admin/dashboard").status_code == 200

    monkeypatch.setenv("ADMIN1_PASSWORD", "chosen-by-owner")
    changed = make_app(tmp_path)  # restart on the same database
    api = new_api(changed)
    assert api.get("/api/session").get_json()["show_default_admins"] is False
    assert admin_login(api).status_code == 401
    assert admin_login(api, password="chosen-by-owner").status_code == 200
    assert api.get("/api/admin/dashboard").status_code == 200
    assert old.get("/api/admin/dashboard").status_code == 401  # signed in with the old password
    assert admin_login(new_api(changed), "admin2", "admin456").status_code == 200  # not set: unchanged

    again = new_api(make_app(tmp_path))  # a restart keeps the new password and its sessions
    assert admin_login(again, password="chosen-by-owner").status_code == 200
    assert api.get("/api/admin/dashboard").status_code == 200


def test_hosted_copy_hides_default_logins_and_uses_secure_cookie(tmp_path, monkeypatch):
    monkeypatch.setenv("VERCEL", "1")
    app = make_app(tmp_path)
    r = app.test_client().get("/api/session", base_url="https://example.test")
    assert r.get_json()["show_default_admins"] is False
    assert "Secure" in r.headers["Set-Cookie"]


def start(api, category="Python Programming", difficulty="Easy", mode="text"):
    r = api.post("/api/interviews", json={"category": category, "difficulty": difficulty, "mode": mode})
    assert r.status_code == 201, r.get_json()
    return r.get_json()["interview_id"]


def test_register_login_logout(api):
    r = register(api)
    assert r.status_code == 201 and r.get_json()["user"]["username"] == "tarun"
    assert api.get("/api/session").get_json()["user"]["role"] == "candidate"
    assert api.post("/api/auth/logout").status_code == 200
    assert api.get("/api/session").get_json()["user"] is None
    assert api.post("/api/auth/login", json={"username": "tarun", "password": "wrong"}).status_code == 401
    r = api.post("/api/auth/login", json={"username": "tarun@example.com", "password": "secret12"})
    assert r.status_code == 200 and r.get_json()["user"]["name"] == "Tarun Kumar"


def test_duplicate_email_rejected(api):
    register(api)
    api.post("/api/auth/logout")
    r = register(api, username="other", email="TARUN@example.com")
    assert r.status_code == 422 and "email" in r.get_json()["errors"]


def test_register_validation(api):
    r = api.post("/api/auth/register", json={"name": "", "username": "x", "email": "bad", "password": "1",
                                             "confirm": "2"})
    assert r.status_code == 422
    assert set(r.get_json()["errors"]) == {"name", "username", "email", "password", "confirm"}


def test_csrf_required(app):
    c = app.test_client()
    c.get("/api/session")
    r = c.post("/api/auth/login", json={"username": "admin1", "password": "admin123", "role": "admin"})
    assert r.status_code == 400


def test_endpoints_require_login(api):
    for url in ("/api/dashboard", "/api/profile", "/api/interviews", "/api/admin/dashboard"):
        r = api.get(url)
        assert r.status_code == 401 and r.get_json()["error"]
    assert api.get("/api/does-not-exist").status_code == 404


def test_admin_login_and_role_separation(app, api):
    assert admin_login(api, password="nope").status_code == 401
    assert api.post("/api/auth/login", json={"username": "admin1", "password": "admin123"}).status_code == 401
    assert admin_login(api).status_code == 200
    assert api.get("/api/admin/dashboard").status_code == 200
    assert api.get("/api/dashboard").status_code == 403
    cand = new_api(app)
    register(cand)
    assert cand.get("/api/admin/dashboard").status_code == 403


def test_profile_saves_and_resume_upload(app, api):
    register(api)
    r = api.post("/api/profile", data={"name": "Tarun K", "phone": "+91 98765 43210", "skills": "Python, Flask",
                                       "experience": "Fresher",
                                       "resume": (io.BytesIO(b"%PDF-1.4 test"), "cv.pdf")})
    assert r.status_code == 200
    prof = r.get_json()["profile"]
    assert prof["skills"] == "Python, Flask" and prof["resume"].endswith(".pdf")
    uid = api.get("/api/session").get_json()["user"]["user_id"]
    assert api.get(f"/files/resume/{uid}").status_code == 200
    assert api.get("/api/dashboard").get_json()["profile_complete"] is True
    assert new_api(app).get(f"/files/resume/{uid}").status_code == 403


def test_profile_rejects_bad_input(api):
    register(api)
    r = api.post("/api/profile", data={"name": "", "phone": "12", "skills": "", "experience": "",
                                       "resume": (io.BytesIO(b"MZ"), "virus.exe")})
    assert r.status_code == 422
    assert set(r.get_json()["errors"]) == {"name", "phone", "resume"}


def test_full_interview_flow(app, api):
    register(api)
    assert api.post("/api/interviews", json={"category": "Nope", "difficulty": "Easy"}).status_code == 400
    iid = start(api)
    sess = api.get(f"/api/interviews/{iid}/session").get_json()
    qs = sess["questions"]
    assert len(qs) == 5 and "keywords" not in qs[0] and sess["config"]["questions_per_interview"] == 5
    assert api.get("/api/dashboard").get_json()["active"]["interview_id"] == iid

    with app.app_context():
        kw = get_db().execute("SELECT keywords, ideal_answer FROM questions WHERE question_id = ?",
                              (qs[0]["id"],)).fetchone()
    good = f"{kw['ideal_answer']} For example, this clearly matters because it is the standard approach."
    assert api.post(f"/api/interviews/{iid}/answer", data={"question_id": qs[0]["id"], "answer_text": good,
                                                          "time_taken": "40"}).status_code == 200
    api.post(f"/api/interviews/{iid}/answer", data={"question_id": qs[1]["id"], "answer_text": "um i dont know"})
    assert api.post(f"/api/interviews/{iid}/answer", data={"question_id": 99999, "answer_text": "x"}).status_code == 400
    assert api.get(f"/api/interviews/{iid}/report").status_code == 409

    assert api.post(f"/api/interviews/{iid}/submit").get_json()["ok"] is True
    assert api.get(f"/api/interviews/{iid}/session").status_code == 409
    rep = api.get(f"/api/interviews/{iid}/report").get_json()
    q1, q2, q3 = rep["questions"][:3]
    assert q1["score"] > q2["score"] > q3["score"] == 0
    assert q1["matched"] and "keywords" in q1 and q1["time_taken"] == 40
    assert rep["result"]["result_status"] in ("Pass", "Fail") and rep["result"]["strengths"]
    assert rep["interview"]["status"] == "completed"

    r = api.post(f"/api/interviews/{iid}/feedback", json={"relevance": "Relevant"})
    assert r.status_code == 422 and "av_quality" in r.get_json()["errors"]
    r = api.post(f"/api/interviews/{iid}/feedback", json={"relevance": "Relevant", "av_quality": "Good",
                                                          "easy_to_use": "Yes", "ai_accuracy": "Partially",
                                                          "comments": "Nice"})
    assert r.status_code == 201
    assert len(api.get(f"/api/interviews/{iid}/report").get_json()["feedback"]) == 1

    dash = api.get("/api/dashboard").get_json()
    assert dash["stats"]["count"] == 1 and dash["active"] is None and dash["history"][0]["interview_id"] == iid
    assert api.get("/api/interviews").get_json()["interviews"][0]["result_status"] == rep["result"]["result_status"]


def test_starting_new_interview_abandons_old(api):
    register(api)
    first = start(api)
    second = start(api, mode="video")
    statuses = {i["interview_id"]: i["status"] for i in api.get("/api/interviews").get_json()["interviews"]}
    assert statuses == {first: "abandoned", second: "in_progress"}
    assert api.post(f"/api/interviews/{first}/submit").status_code == 409


def test_video_mode_and_upload(app, api):
    register(api)
    iid = start(api, category="Web Development", mode="video")
    qid = api.get(f"/api/interviews/{iid}/session").get_json()["questions"][0]["id"]
    r = api.post(f"/api/interviews/{iid}/answer", data={
        "question_id": qid, "answer_text": "HTML structures the page and CSS styles it.", "self_confidence": "8",
        "video": (io.BytesIO(b"\x1aE\xdf\xa3" + b"0" * 3000), "answer.webm")})
    assert r.status_code == 200
    assert api.get(f"/api/interviews/{iid}/session").get_json()["questions"][0]["has_video"] is True
    api.post(f"/api/interviews/{iid}/submit")
    q = api.get(f"/api/interviews/{iid}/report").get_json()["questions"][0]
    assert q["has_video"] and q["self_confidence"] == 8
    assert api.get(f"/files/video/{q['answer_id']}").status_code == 200
    assert new_api(app).get(f"/files/video/{q['answer_id']}").status_code == 403


def test_proctoring_warnings_terminate(api):
    register(api)
    iid = start(api)
    r1 = api.post(f"/api/interviews/{iid}/warning").get_json()
    api.post(f"/api/interviews/{iid}/warning")
    r3 = api.post(f"/api/interviews/{iid}/warning").get_json()
    assert r1 == {"warnings": 1, "terminate": False} and r3 == {"warnings": 3, "terminate": True}
    api.post(f"/api/interviews/{iid}/submit")
    assert api.get(f"/api/interviews/{iid}/report").get_json()["interview"]["warnings"] == 3


def test_other_candidate_cannot_see_results(app, api):
    register(api)
    iid = start(api)
    api.post(f"/api/interviews/{iid}/submit")
    other = new_api(app)
    register(other, username="priya", email="priya@example.com")
    assert other.get(f"/api/interviews/{iid}/report").status_code == 403
    assert other.get(f"/api/interviews/{iid}/session").status_code == 403
    assert other.post(f"/api/interviews/{iid}/warning").status_code == 403


def test_admin_questions_and_decisions(app, api):
    register(api)
    iid = start(api)
    api.post(f"/api/interviews/{iid}/submit")
    uid = api.get("/api/session").get_json()["user"]["user_id"]

    viewer = new_api(app)
    admin_login(viewer, "admin3", "admin789")  # priority 1: view only
    assert viewer.get(f"/api/admin/interviews/{iid}").status_code == 200
    assert viewer.post(f"/api/admin/interviews/{iid}/decision", json={"decision": "selected"}).status_code == 403
    assert viewer.post("/api/admin/questions", json={}).status_code == 403

    editor = new_api(app)
    admin_login(editor, "admin2", "admin456")  # priority 2: edit + decide, no delete
    bad = editor.post("/api/admin/questions", json={"question_text": "short"})
    assert bad.status_code == 422 and {"question_text", "category", "keywords"} <= set(bad.get_json()["errors"])
    new_q = editor.post("/api/admin/questions", json={
        "question_text": "What is a Python decorator used for?", "category": "Python Programming",
        "difficulty": "Medium", "keywords": "function, wrapper, @", "ideal_answer": "A function that wraps another.",
        "hint": "Think @"})
    assert new_q.status_code == 201
    qid = new_q.get_json()["question_id"]
    assert editor.put(f"/api/admin/questions/{qid}", json={
        "question_text": "What is a Python decorator used for, with an example?", "category": "Python Programming",
        "difficulty": "Hard", "keywords": "function, wrapper", "ideal_answer": "", "hint": ""}).status_code == 200
    found = editor.get("/api/admin/questions?q=decorator&difficulty=Hard").get_json()["questions"]
    assert [q["question_id"] for q in found] == [qid]
    assert editor.delete(f"/api/admin/questions/{qid}").status_code == 403
    r = editor.post(f"/api/admin/interviews/{iid}/decision", json={"decision": "selected", "remarks": "Strong."})
    assert r.status_code == 200
    assert api.get(f"/api/interviews/{iid}/report").get_json()["result"]["remarks"] == "Strong."
    sel = editor.get("/api/admin/interviews?decision=selected").get_json()["interviews"]
    assert [i["interview_id"] for i in sel] == [iid]

    full = new_api(app)
    admin_login(full)  # priority 3
    assert full.delete(f"/api/admin/questions/{qid}").status_code == 200
    used_qid = api.get(f"/api/interviews/{iid}/report").get_json()["questions"][0]["question_id"]
    assert full.delete(f"/api/admin/questions/{used_qid}").status_code == 409
    dash = full.get("/api/admin/dashboard").get_json()
    assert dash["totals"]["users"] == 1 and dash["totals"]["selected"] == 1
    detail = full.get(f"/api/admin/users/{uid}").get_json()
    assert detail["stats"]["count"] == 1 and detail["interviews"][0]["decision"] == "selected"
    assert full.delete(f"/api/admin/users/{uid}").status_code == 200
    assert full.get(f"/api/admin/interviews/{iid}").status_code == 404


def test_spa_fallback(app):
    c = app.test_client()
    r = c.get("/admin/questions")
    # serves the built React index.html, or a 503 hint when the front end has not been built
    assert r.status_code in (200, 503)


def test_evaluator_ranks_answers():
    kw = "mutable, immutable, brackets|parentheses, performance|faster, hashable|dictionary key"
    ideal = "A list is mutable and uses square brackets; a tuple is immutable and uses parentheses."
    strong = evaluator.evaluate_answer(
        "A list is mutable, so I can change it after creation, and it uses square brackets. A tuple is immutable "
        "and uses parentheses. Because tuples are immutable they are hashable, so they can be a dictionary key, "
        "and they are slightly faster. For example, I use tuples for fixed coordinates.", kw, ideal)
    weak = evaluator.evaluate_answer("um i think maybe a list is like basically a tuple i guess", kw, ideal)
    empty = evaluator.evaluate_answer("", kw, ideal)
    assert strong["score"] > 65 > weak["score"] > empty["score"] == 0
    assert strong["content"] > weak["content"] and strong["confidence"] > weak["confidence"]
    assert "Improve" in weak["feedback"]


def test_summary_pass_fail():
    good = [{"score": 80, "clarity": 80, "content": 80, "confidence": 80}] * 3
    bad = [{"score": 0, "clarity": 0, "content": 0, "confidence": 0}] * 3
    assert evaluator.summarize(good)["result_status"] == "Pass"
    s = evaluator.summarize(bad)
    assert s["result_status"] == "Fail" and "unanswered" in s["improvements"]


# --------------------------------------------------------------------------- resume analysis
SAMPLE_RESUME = """Arjun Mehta
Chennai | arjun.mehta@example.com | +91 98765 43210
linkedin.com/in/arjun-mehta | github.com/arjunm

SUMMARY
Full-stack developer building React and Node.js web apps.

EXPERIENCE
Software Engineer, Infosys Limited
Jun 2022 - Present
• Built a React and TypeScript dashboard used by 12000 users
• Reduced API latency by 35% with Express services
Web Developer Intern, Zoho Corporation
Jan 2021 - Jun 2021

EDUCATION
B.Tech in Computer Science, Anna University, 2018 - 2022, CGPA: 8.4/10

SKILLS
JavaScript, TypeScript, React, Next.js, Node.js, Express, HTML, CSS, MongoDB, Git, Docker, AWS, Communication, Teamwork

CERTIFICATIONS
AWS Certified Cloud Practitioner
"""


def make_docx(text):
    import docx
    d = docx.Document()
    for line in text.split("\n"):
        d.add_paragraph(line)
    buf = io.BytesIO()
    d.save(buf)
    buf.seek(0)
    return buf


def make_pdf(lines):
    """A tiny valid text PDF (Helvetica, one line per Td) without extra dependencies."""
    ops = "BT /F1 11 Tf 50 780 Td 14 TL " + " ".join(
        "(" + ln.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)") + ") Tj T*" for ln in lines) + " ET"
    objs = ["<< /Type /Catalog /Pages 2 0 R >>", "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
            f"<< /Length {len(ops)} >>\nstream\n{ops}\nendstream",
            "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    out, offsets = b"%PDF-1.4\n", []
    for i, o in enumerate(objs, 1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n{o}\nendobj\n".encode()
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode()
    out += "".join(f"{o:010d} 00000 n \n" for o in offsets).encode()
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF".encode()
    return io.BytesIO(out)


def corpus():
    return {"Web Development": evaluator.content_terms("html css javascript react rest api browser http"),
            "Data Science & AI": evaluator.content_terms("machine learning model data training features"),
            "HR & Behavioral": evaluator.content_terms("team conflict leadership communication goals")}


def test_resume_parser_extracts_fields():
    import datetime as dt
    info = resume_parser.analyse_text(SAMPLE_RESUME, corpus(), today=dt.date(2026, 12, 1))
    assert info["name"] == "Arjun Mehta"
    assert info["email"] == "arjun.mehta@example.com" and info["phone"].endswith("43210")
    assert "github.com/arjunm" in info["links"] and not any("arjun.me" == l for l in info["links"])
    assert {"React", "Node.js", "TypeScript", "Docker", "Communication"} <= set(info["skills"])
    assert info["experience"]["months"] == 55 + 6  # Jun 2022-Dec 2026 + Jan-Jun 2021, inclusive and info["experience"]["level"] == "Mid-level"
    assert "Infosys Limited" in info["experience"]["organisations"]
    assert info["education"]["highest"] == "Graduate" and info["education"]["score"] == "8.4/10"
    assert info["certifications"] == ["AWS Certified Cloud Practitioner"]
    assert info["suggested_domain"] == "Web Development"
    assert info["domain_fit"]["Web Development"]["score"] > info["domain_fit"]["Data Science & AI"]["score"]
    sug = resume_parser.profile_suggestions(info)
    assert "React" in sug["skills"] and "years of experience" in sug["experience"]


def test_resume_text_extraction_pdf_and_docx(tmp_path):
    pdf = tmp_path / "cv.pdf"
    pdf.write_bytes(make_pdf(["Priya Nair", "SKILLS", "Python, Pandas, Machine Learning, SQL, TensorFlow"]).read())
    assert "Machine Learning" in resume_parser.extract_text(str(pdf))
    docx_path = tmp_path / "cv.docx"
    docx_path.write_bytes(make_docx(SAMPLE_RESUME).read())
    assert "Infosys Limited" in resume_parser.extract_text(str(docx_path))
    bad = tmp_path / "scan.pdf"
    bad.write_bytes(b"%PDF-1.4 not really")
    with pytest.raises(resume_parser.ResumeReadError):
        resume_parser.extract_text(str(bad))


def test_resume_upload_is_analysed_locally(app, api):
    register(api)
    r = api.post("/api/profile", data={"name": "Arjun Mehta", "phone": "", "skills": "", "experience": "",
                                       "resume": (make_docx(SAMPLE_RESUME), "arjun.docx")})
    body = r.get_json()
    assert r.status_code == 200 and body["resume_warning"] is None
    a = body["profile"]["resume_analysis"]
    assert a["suggested_domain"] == "Web Development" and a["ai"]["status"] == "disabled"
    assert set(a["domain_fit"]) == {"Science & Technology", "Python Programming", "Web Development",
                                    "Data Science & AI", "HR & Behavioral"}
    assert a["suggestions"]["phone"] and a["quality"] > 50
    admin = new_api(app)
    admin_login(admin)
    row = admin.get("/api/admin/users").get_json()["users"][0]
    assert row["resume_domain"] == "Web Development" and row["resume_years"] > 1


def test_unreadable_resume_warns_but_saves(api):
    register(api)
    r = api.post("/api/profile", data={"name": "Tarun Kumar", "phone": "", "skills": "", "experience": "",
                                       "resume": (io.BytesIO(b"%PDF-1.4 scanned image only"), "cv.pdf")})
    body = r.get_json()
    assert r.status_code == 200 and body["profile"]["resume"].endswith(".pdf")
    assert body["resume_warning"] and body["profile"]["resume_analysis"]["error"]
    assert api.post("/api/profile/resume/analyse").status_code == 422


def test_ai_review_is_merged(app, api, monkeypatch):
    app.config["OPENROUTER_API_KEY"] = "test-key"
    calls = []

    def fake_review(text, domains, key, models=None):
        calls.append((key, sorted(domains)))
        return resume_ai.clean({
            "name": "Arjun Mehta", "headline": "Full-stack engineer.", "total_experience_years": 4,
            "seniority": "Mid-level", "technical_skills": ["React", "Redis", "Kafka"], "soft_skills": ["Leadership"],
            "experience": [{"title": "Software Engineer", "company": "Infosys", "period": "2022-now", "highlight": "Dashboards"}],
            "strengths": ["Ships fast"], "gaps": ["No testing"], "red_flags": [], "recommended_domain": "Web Development",
            "domain_reason": "Web stack.", "interview_focus": ["React state"], "suggested_questions": ["How did you cache?"],
        }, domains), "nvidia/test-model:free", 1.2

    monkeypatch.setattr(resume_ai, "review", fake_review)
    register(api)
    assert api.get("/api/session").get_json()["resume_ai"] is True
    r = api.post("/api/profile", data={"name": "Arjun Mehta", "phone": "", "skills": "", "experience": "",
                                       "resume": (io.BytesIO(SAMPLE_RESUME.encode()), "cv.txt")})
    a = r.get_json()["profile"]["resume_analysis"]
    assert calls and calls[0][0] == "test-key"
    assert a["ai"]["status"] == "ok" and a["ai"]["model"] == "nvidia/test-model:free"
    assert a["ai"]["suggested_questions"] == ["How did you cache?"]
    assert "Leadership" in a["skills"] and {"Redis", "Kafka"} <= set(a["other_skills"])

    def failing(*_a, **_k):
        raise resume_ai.ResumeAIError("429 rate limited")
    monkeypatch.setattr(resume_ai, "review", failing)
    a = api.post("/api/profile/resume/analyse").get_json()["profile"]["resume_analysis"]
    assert a["ai"]["status"] == "error" and a["suggested_domain"] == "Web Development"


def test_resume_ai_clean_and_parse():
    raw = resume_ai.parse_json('```json\n{"total_experience_years": "99", "seniority": "Wizard", '
                               '"recommended_domain": "Cooking", "technical_skills": ["A", "A", "", 5], "gaps": "x"}\n```')
    c = resume_ai.clean(raw, ["Web Development"])
    assert c["total_experience_years"] == 50.0 and c["seniority"] is None and c["recommended_domain"] is None
    assert c["technical_skills"] == ["A", "5"] and c["gaps"] == []
    with pytest.raises(resume_ai.ResumeAIError):
        resume_ai.parse_json("sorry, I can't")
    with pytest.raises(resume_ai.ResumeAIError):
        resume_ai.review("text", ["Web Development"], "")


def test_resume_reanalyse_permissions(app, api):
    register(api)
    assert api.post("/api/profile/resume/analyse").status_code == 404
    uid = api.get("/api/session").get_json()["user"]["user_id"]
    viewer = new_api(app)
    admin_login(viewer, "admin3", "admin789")
    assert viewer.post(f"/api/admin/users/{uid}/resume/analyse").status_code == 403
    editor = new_api(app)
    admin_login(editor, "admin2", "admin456")
    assert editor.post(f"/api/admin/users/{uid}/resume/analyse").status_code == 404
