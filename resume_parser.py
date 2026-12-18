"""Resume analysis built only on open-source tools; nothing leaves the server.

* pypdf / python-docx pull the text out of PDF and DOCX uploads.
* spaCy (``en_core_web_sm``) finds the candidate's name, the organisations and places
  in the work history, and splits the summary into sentences.
* A skill vocabulary (regex with symbol-aware word boundaries, so C++ / Node.js / C# work)
  maps the text to the platform's five interview domains.
* NumPy cosine similarity against the question bank (via ``evaluator``) and skill coverage
  give a 0-100 fit per domain and a suggested first interview.

``analyse(path, domain_corpus)`` returns a JSON-serialisable dict; ``extract_text`` and
``analyse_text`` are exposed separately for tests.
"""
import datetime as dt
import os
import re
from functools import lru_cache

import numpy as np

import evaluator

PARSER_VERSION = 1

# --------------------------------------------------------------------------- vocabulary
# canonical skill -> (domains it counts towards, extra aliases)
SCI = "Science & Technology"
PY = "Python Programming"
WEB = "Web Development"
DS = "Data Science & AI"
HR = "HR & Behavioral"

SKILLS = {
    # Python Programming
    "Python": ([PY, DS], ["python3", "python 3"]),
    "Django": ([PY, WEB], []),
    "Flask": ([PY, WEB], []),
    "FastAPI": ([PY, WEB], ["fast api"]),
    "Pytest": ([PY], ["unittest"]),
    "OOP": ([PY, SCI], ["object oriented programming", "object-oriented programming", "object oriented"]),
    "Asyncio": ([PY], ["async/await"]),
    "Data Structures": ([PY, SCI], ["data structures and algorithms", "dsa"]),
    "Algorithms": ([PY, SCI], []),
    "Scripting": ([PY], ["automation scripts", "shell scripting"]),
    "Selenium": ([PY, WEB], []),
    "Celery": ([PY], []),
    # Web Development
    "HTML": ([WEB], ["html5"]),
    "CSS": ([WEB], ["css3"]),
    "JavaScript": ([WEB], ["javascript", "js", "es6"]),
    "TypeScript": ([WEB], ["ts"]),
    "React": ([WEB], ["react.js", "reactjs", "react js"]),
    "Next.js": ([WEB], ["nextjs", "next js"]),
    "Angular": ([WEB], ["angularjs"]),
    "Vue": ([WEB], ["vue.js", "vuejs"]),
    "Node.js": ([WEB], ["nodejs", "node js", "node"]),
    "Express": ([WEB], ["express.js", "expressjs"]),
    "REST APIs": ([WEB, PY], ["rest api", "restful", "rest apis", "api development"]),
    "GraphQL": ([WEB], []),
    "Bootstrap": ([WEB], []),
    "Tailwind CSS": ([WEB], ["tailwind", "tailwindcss"]),
    "jQuery": ([WEB], []),
    "PHP": ([WEB], ["laravel"]),
    "MongoDB": ([WEB, DS], ["mongo"]),
    "MySQL": ([WEB, DS], []),
    "PostgreSQL": ([WEB, DS], ["postgres"]),
    "SQL": ([DS, WEB], ["sql server", "plsql", "pl/sql"]),
    "Redux": ([WEB], []),
    "Responsive Design": ([WEB], ["responsive web design", "mobile-first"]),
    "Web Security": ([WEB, SCI], ["owasp", "xss", "csrf"]),
    # Data Science & AI
    "Machine Learning": ([DS], ["ml", "machine-learning"]),
    "Deep Learning": ([DS], ["neural networks", "neural network", "cnn", "rnn", "lstm"]),
    "NLP": ([DS], ["natural language processing", "text mining"]),
    "Computer Vision": ([DS], ["image processing", "opencv"]),
    "Generative AI": ([DS], ["llm", "llms", "large language models", "genai", "prompt engineering", "rag"]),
    "TensorFlow": ([DS], ["tensorflow"]),
    "PyTorch": ([DS], ["torch"]),
    "Keras": ([DS], []),
    "scikit-learn": ([DS], ["sklearn", "scikit learn"]),
    "Pandas": ([DS, PY], []),
    "NumPy": ([DS, PY], ["numpy"]),
    "Matplotlib": ([DS], ["seaborn", "plotly"]),
    "Statistics": ([DS], ["statistical analysis", "probability", "hypothesis testing"]),
    "Data Analysis": ([DS], ["data analytics", "data analyst", "exploratory data analysis", "eda"]),
    "Data Visualization": ([DS], ["data visualisation", "dashboards"]),
    "Power BI": ([DS], ["powerbi"]),
    "Tableau": ([DS], []),
    "Excel": ([DS, HR], ["ms excel", "microsoft excel", "advanced excel"]),
    "Big Data": ([DS, SCI], ["hadoop", "spark", "pyspark"]),
    "Jupyter": ([DS, PY], ["jupyter notebook"]),
    # Science & Technology
    "Cloud Computing": ([SCI], ["cloud"]),
    "AWS": ([SCI, WEB], ["amazon web services", "ec2", "s3", "lambda"]),
    "Azure": ([SCI], ["microsoft azure"]),
    "Google Cloud": ([SCI], ["gcp", "google cloud platform"]),
    "Docker": ([SCI, WEB], ["containers", "containerization"]),
    "Kubernetes": ([SCI], ["k8s"]),
    "Linux": ([SCI], ["unix", "ubuntu", "bash"]),
    "Networking": ([SCI], ["computer networks", "tcp/ip", "dns", "http"]),
    "Cybersecurity": ([SCI], ["cyber security", "information security", "network security", "encryption"]),
    "IoT": ([SCI], ["internet of things", "arduino", "raspberry pi"]),
    "Embedded Systems": ([SCI], ["embedded", "microcontrollers"]),
    "Blockchain": ([SCI], ["ethereum", "solidity", "smart contracts"]),
    "Operating Systems": ([SCI], ["operating system"]),
    "DBMS": ([SCI, WEB], ["database management", "databases", "database"]),
    "Git": ([SCI, WEB, PY], ["github", "gitlab", "version control"]),
    "CI/CD": ([SCI, WEB], ["jenkins", "github actions", "devops"]),
    "Java": ([SCI], ["spring boot", "spring"]),
    "C++": ([SCI], ["cpp"]),
    "C": ([SCI], []),
    "C#": ([SCI, WEB], [".net", "dotnet", "asp.net"]),
    "Kotlin": ([SCI], ["android"]),
    "Renewable Energy": ([SCI], ["solar energy", "wind energy"]),
    "5G": ([SCI], ["wireless communication"]),
    # HR & Behavioral (soft skills)
    "Communication": ([HR], ["communication skills", "verbal communication", "written communication"]),
    "Leadership": ([HR], ["team lead", "led a team", "leading teams"]),
    "Teamwork": ([HR], ["team player", "collaboration", "collaborative"]),
    "Problem Solving": ([HR, PY], ["problem-solving", "analytical skills", "analytical thinking"]),
    "Time Management": ([HR], ["prioritization", "prioritisation"]),
    "Project Management": ([HR], ["project planning", "jira"]),
    "Agile": ([HR, WEB], ["scrum", "kanban", "sprint"]),
    "Critical Thinking": ([HR], []),
    "Adaptability": ([HR], ["flexible", "quick learner", "fast learner"]),
    "Presentation": ([HR], ["public speaking", "presentation skills"]),
    "Mentoring": ([HR], ["mentored", "coaching", "training juniors"]),
    "Conflict Resolution": ([HR], ["negotiation"]),
    "Customer Service": ([HR], ["client handling", "stakeholder management"]),
}

# short aliases that are too ambiguous unless written in capitals / as given
CASE_SENSITIVE = {"C", "ts", "ml", "js", "node", "cloud", "spring", "embedded", "http", "rag", "dsa"}

SECTION_HEADS = {
    "summary": r"summary|profile|objective|about me|professional summary|career objective",
    "experience": r"(work |professional )?experience|employment( history)?|work history|internships?|career history",
    "education": r"education|academic (background|qualifications?|details)|qualifications?",
    "skills": r"(technical |key |core )?skills|technologies|tech stack|competencies|tools",
    "projects": r"(academic |personal |key )?projects",
    "certifications": r"certifications?|certificates?|courses|licenses",
    "achievements": r"achievements|awards|accomplishments|honou?rs",
}
HEAD_RE = {k: re.compile(rf"^\s*(?:{v})\s*:?\s*$", re.I) for k, v in SECTION_HEADS.items()}

MONTHS = {m: i + 1 for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct",
                                          "nov", "dec"])}
MONTH_RE = r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?"
def _date_re(p):
    return (rf"(?:(?P<{p}m>{MONTH_RE})\s*['’]?\s*|(?P<{p}n>\d{{1,2}})\s*[/\-.]\s*)?"
            rf"(?P<{p}y>(?:19|20)\d{{2}})")


RANGE_RE = re.compile(
    _date_re("a") + r"\s*(?:-|–|—|to|till|until)\s*(?:(?P<now>present|current|now|date|ongoing)|"
    + _date_re("b") + ")", re.I)
YEARS_CLAIM_RE = re.compile(r"(\d{1,2}(?:\.\d)?)\s*\+?\s*(?:years?|yrs?)(?:\s+of)?(?:\s+\w+){0,3}?\s+experience", re.I)
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PHONE_RE = re.compile(r"(?<![\d])(?:\+?\d{1,3}[\s-]?)?(?:\(?\d{3,5}\)?[\s-]?)?\d{3,5}[\s-]?\d{4,5}(?![\d])")
URL_RE = re.compile(r"(?<![@\w.])(?:https?://)?(?:www\.)?(?:linkedin\.com/in/[\w\-%]+|github\.com/[\w\-]+|[\w-]+\.(?:dev|io|me|site|vercel\.app|netlify\.app)(?:/[\w\-./]*)?)(?![\w@])", re.I)
DEGREE_RE = re.compile(
    r"\b(ph\.?\s?d|doctorate|m\.?\s?tech|m\.?\s?e\b|m\.?\s?sc|m\.?\s?s\b|mca|mba|master(?:'?s)?|b\.?\s?tech|b\.?\s?e\b|"
    r"b\.?\s?sc|bca|b\.?\s?com|bba|b\.?\s?a\b|bachelor(?:'?s)?|diploma|hsc|higher secondary|sslc|ssc|12th|10th|"
    r"class (?:xii|x)\b)", re.I)
GPA_RE = re.compile(r"(?:cgpa|gpa|cpi)\s*[:\-]?\s*(\d{1,2}(?:\.\d{1,2})?)(?:\s*/\s*(\d{1,2}))?|(\d{1,2}\.\d{1,2})\s*(?:/\s*10)?\s*(?:cgpa|gpa)|(\d{2}(?:\.\d{1,2})?)\s*%", re.I)
DEGREE_RANK = [("ph", "Doctorate"), ("doctor", "Doctorate"), ("m", "Postgraduate"), ("b", "Graduate"),
               ("diploma", "Diploma"), ("hsc", "Higher secondary"), ("higher", "Higher secondary"),
               ("12", "Higher secondary"), ("class xii", "Higher secondary"), ("sslc", "Secondary"),
               ("ssc", "Secondary"), ("10", "Secondary"), ("class x", "Secondary")]
JOB_WORDS = re.compile(r"\b(engineer|developer|intern|manager|analyst|lead|designer|consultant|architect|"
                       r"specialist|associate|scientist|executive|officer|trainee|api|apis)\b", re.I)
ORG_SUFFIX_RE = re.compile(r"\b(?:[A-Z][\w&.'-]*\s+){1,3}(?:Limited|Ltd\.?|Corporation|Corp\.?|Inc\.?|LLP|LLC|"
                           r"Technologies|Solutions|Pvt\.?\s*Ltd\.?|Private Limited|Labs|Systems|Software|Services|"
                           r"Consulting|Infotech|Bank|Group)\b")
ACTION_VERBS = ["built", "developed", "designed", "led", "implemented", "created", "improved", "reduced", "increased",
                "launched", "managed", "automated", "optimised", "optimized", "delivered", "architected", "deployed",
                "analysed", "analyzed", "migrated", "mentored", "owned", "trained", "cleaned", "wrote", "tested",
                "integrated", "refactored", "scaled", "established", "organised", "organized", "presented"]


# --------------------------------------------------------------------------- text extraction
class ResumeReadError(ValueError):
    pass


def extract_text(path):
    ext = os.path.splitext(path)[1].lower()
    try:
        if ext == ".pdf":
            from pypdf import PdfReader
            reader = PdfReader(path)
            text = "\n".join((page.extract_text() or "") for page in reader.pages[:10])
        elif ext == ".docx":
            import docx
            d = docx.Document(path)
            parts = [p.text for p in d.paragraphs]
            for table in d.tables:
                for row in table.rows:
                    parts.append("  ".join(c.text for c in row.cells))
            text = "\n".join(parts)
        elif ext == ".txt":
            with open(path, encoding="utf-8", errors="ignore") as fh:
                text = fh.read()
        elif ext == ".doc":
            raise ResumeReadError("Old .doc files can't be analysed - save the resume as PDF or DOCX.")
        else:
            raise ResumeReadError("Unsupported file type.")
    except ResumeReadError:
        raise
    except Exception as exc:  # corrupt / encrypted files
        raise ResumeReadError(f"Couldn't read the resume ({exc.__class__.__name__}).") from exc
    text = text.replace("\r", "\n").replace(" ", " ").replace("•", "\n• ").replace("", "\n• ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n\s*\n+", "\n\n", text).strip()
    if len(text) < 40:
        raise ResumeReadError("No readable text found - is the resume a scanned image? Upload a text-based PDF or DOCX.")
    return text


# --------------------------------------------------------------------------- spaCy
@lru_cache(maxsize=1)
def nlp():
    """The spaCy pipeline, or None when the model isn't installed (the rest still works)."""
    try:
        import spacy
        return spacy.load("en_core_web_sm", disable=["lemmatizer"])
    except Exception:  # pragma: no cover - model missing
        return None


# --------------------------------------------------------------------------- helpers
@lru_cache(maxsize=1)
def _skill_patterns():
    pats = []
    for canon, (domains, aliases) in SKILLS.items():
        for alias in {canon, *aliases}:
            flags = 0 if alias in CASE_SENSITIVE else re.I
            body = re.escape(alias).replace(r"\ ", r"[\s\-]?")
            pats.append((canon, re.compile(rf"(?<![A-Za-z0-9+#.]){body}(?![A-Za-z0-9+#]|\.[A-Za-z])", flags)))
    return pats


def find_skills(text):
    counts = {}
    for canon, pat in _skill_patterns():
        n = len(pat.findall(text))
        if n:
            counts[canon] = counts.get(canon, 0) + n
    # "C" alone is very noisy: keep it only when written as a language in a list ("C, C++", "C programming")
    if "C" in counts and not re.search(r"(?<![A-Za-z])C(?:\s*,|\s+programming|\s*/\s*C\+\+)", text):
        counts.pop("C")
    return counts


def split_sections(lines):
    sections, current = {"header": []}, "header"
    for line in lines:
        stripped = line.strip("•-–*:| \t")
        if 2 < len(stripped) < 40:
            head = next((k for k, rx in HEAD_RE.items() if rx.match(stripped)), None)
            if head:
                current = head
                sections.setdefault(current, [])
                continue
        sections.setdefault(current, []).append(line)
    return sections


def _month(name, num):
    if name:
        return MONTHS.get(name[:3].lower(), 1)
    if num and 1 <= int(num) <= 12:
        return int(num)
    return None


def experience_months(text, today=None):
    """Total months covered by date ranges (overlaps merged)."""
    today = today or dt.date.today()
    spans = []
    for m in RANGE_RE.finditer(text):
        ay, am = int(m["ay"]), _month(m["am"], m["an"])
        if m["now"]:
            by, bm = today.year, today.month
        else:
            by, bm = int(m["by"]), _month(m["bm"], m["bn"])
        start = ay * 12 + (am or 1) - 1
        end = by * 12 + (bm or (12 if am is None else 1)) - 1
        if 0 <= end - start <= 12 * 45 and ay >= 1970:
            spans.append((start, end + 1))
    spans.sort()
    total, cur = 0, None
    for s, e in spans:
        if cur and s <= cur[1]:
            cur = (cur[0], max(cur[1], e))
        else:
            if cur:
                total += cur[1] - cur[0]
            cur = (s, e)
    if cur:
        total += cur[1] - cur[0]
    return total


def level_for(years, fresher):
    if fresher or years < 1:
        return "Fresher / entry level"
    if years < 3:
        return "Junior"
    if years < 6:
        return "Mid-level"
    if years < 10:
        return "Senior"
    return "Lead / principal"


def _clean_line(line, limit=140):
    line = re.sub(r"\s+", " ", line.strip("•-–*| \t"))
    return line[:limit].rstrip(" ,;")


def _guess_name(lines, doc):
    head = [ln.strip() for ln in lines[:6] if ln.strip()]
    if doc is not None:
        first_block = "\n".join(head)
        for ent in doc.ents:
            name = ent.text.strip().split("\n")[0].strip()
            if ent.label_ == "PERSON" and ent.start_char < len(first_block) + 5 and 1 < len(name.split()) <= 4:
                return name
    for ln in head[:3]:
        words = ln.split()
        if 1 < len(words) <= 4 and not re.search(r"[\d@/:]", ln) and all(w[:1].isupper() for w in words):
            return ln
    return None


def domain_fit(skills, text_terms, domain_corpus):
    """0-100 fit per interview domain: skill coverage (70%) + text similarity to that domain's question bank (30%)."""
    fit = {}
    for domain, corpus_terms in domain_corpus.items():
        hits = [s for s in skills if domain in SKILLS[s][0]]
        coverage = min(1.0, len(hits) / 6.0)
        sim = evaluator.cosine(text_terms, corpus_terms) if corpus_terms else 0.0
        score = 100 * (0.7 * coverage + 0.3 * min(1.0, sim / 0.22))
        fit[domain] = {"score": round(float(np.clip(score, 0, 100)), 1), "skills": hits}
    return fit


def resume_quality(text, words, info):
    checks = [
        ("contact", bool(info["email"] and info["phone"]), "Add both an email address and a phone number at the top."),
        ("links", bool(info["links"]), "Add a LinkedIn or GitHub link so recruiters can see more of your work."),
        ("skills", len(info["skills"]) >= 6, "List at least 6 specific technical and soft skills."),
        ("sections", {"education", "skills"} <= set(info["sections"]), "Use clear headings such as Education, Skills, Experience and Projects."),
        ("projects", "projects" in info["sections"] or "experience" in info["sections"], "Add projects or internships to show what you have built."),
        ("numbers", len(re.findall(r"\d+\s*%|\b\d+[kKx+]\b|\b\d{2,}\s+(?:users|customers|requests|students|people)", text)) >= 2,
         "Quantify your impact (e.g. 'cut load time by 40%', 'served 5k users')."),
        ("verbs", sum(text.lower().count(v) for v in ACTION_VERBS) >= 4, "Start bullet points with action verbs such as built, led, improved."),
        ("length", 200 <= words <= 1200, "Keep the resume to 1-2 pages (roughly 200-1200 words)." if words > 1200 else "The resume is very short - add more detail about projects and skills."),
    ]
    score = round(100 * sum(ok for _, ok, _ in checks) / len(checks))
    return score, [tip for _, ok, tip in checks if not ok]


# --------------------------------------------------------------------------- main entry points
def analyse_text(text, domain_corpus, today=None):
    lines = [ln for ln in text.split("\n")]
    sections = split_sections(lines)
    sec_text = {k: "\n".join(v) for k, v in sections.items()}
    doc = nlp()(text[:20000]) if nlp() else None

    email = (EMAIL_RE.search(text) or [None])[0]
    phone = None
    for m in PHONE_RE.finditer(text):
        digits = re.sub(r"\D", "", m.group(0))
        if 10 <= len(digits) <= 13 and not re.fullmatch(r"(19|20)\d{2}(19|20)\d{2}", digits):
            phone = m.group(0).strip()
            break
    links = sorted({u.lower().removeprefix("https://").removeprefix("http://").removeprefix("www.")
                    for u in URL_RE.findall(text)})[:4]

    skill_counts = find_skills(text)
    skills = sorted(skill_counts, key=lambda s: (-skill_counts[s], s))

    # experience: ranges only inside experience-like sections so education years don't count
    exp_source = sec_text.get("experience", "")
    months = experience_months(exp_source, today) if exp_source else 0
    claims = [float(x) for x in YEARS_CLAIM_RE.findall(text) if float(x) < 45]
    years = round(max(months / 12, max(claims, default=0)), 1)
    fresher = bool(re.search(r"\bfresher\b|\bfresh graduate\b|\bentry[- ]level\b", text, re.I)) and years < 1

    orgs, places = [], []
    if doc is not None:
        exp_start = text.find(exp_source[:60]) if exp_source else -1
        exp_end = exp_start + len(exp_source) if exp_start >= 0 else -1
        skill_names = {s.lower() for s in SKILLS} | {a.lower() for _, a in SKILLS.values() for a in a}
        for ent in doc.ents:
            t = ent.text.strip(" ,.-|\n")
            if "\n" in t or t[:1] in "•*-" or t.lower() in skill_names:
                continue
            if ent.label_ == "ORG" and exp_start <= ent.start_char < exp_end and 2 < len(t) < 60 \
                    and not JOB_WORDS.search(t) and not re.search(r"\d{4}", t) and t not in orgs:
                orgs.append(t)
            elif ent.label_ == "GPE" and t not in places and len(places) < 3 and len(t) < 40 \
                    and not re.search(r"school|college|university|institute|academy", t, re.I):
                places.append(t)
    for m in ORG_SUFFIX_RE.finditer(exp_source):
        t = m.group(0).strip()
        if t not in orgs and not JOB_WORDS.search(t) and not any(t in o or o in t for o in orgs):
            orgs.append(t)
    orgs = orgs[:6]

    edu_lines = sections.get("education") or lines
    education = []
    for ln in edu_lines:
        if DEGREE_RE.search(ln) and len(education) < 4:
            c = _clean_line(ln)
            if c and c not in education:
                education.append(c)
    highest = None
    for e in education:
        key = DEGREE_RE.search(e).group(1).lower().replace(".", "").replace(" ", "")
        for prefix, label in DEGREE_RANK:
            if key.startswith(prefix.replace(" ", "")):
                order = [lbl for _, lbl in DEGREE_RANK]
                if highest is None or order.index(label) < order.index(highest):
                    highest = label
                break
    gpa = None
    m = GPA_RE.search(sec_text.get("education", "") or text)
    if m:
        if m.group(1):
            gpa = f"{m.group(1)}/{m.group(2) or ('10' if float(m.group(1)) <= 10 else '100')}"
        elif m.group(3):
            gpa = f"{m.group(3)}/10"
        elif m.group(4) and 35 <= float(m.group(4)) <= 100:
            gpa = f"{m.group(4)}%"

    cert_src = sections.get("certifications") or [ln for ln in lines if re.search(r"certif", ln, re.I)]
    certifications = []
    for ln in cert_src:
        c = _clean_line(ln, 110)
        if len(c) > 4 and c not in certifications and not HEAD_RE["certifications"].match(c):
            certifications.append(c)
    certifications = certifications[:6]

    projects = [ln for ln in sections.get("projects", []) if ln.strip().startswith(("•", "-", "*")) or
                (3 <= len(ln.split()) <= 10 and not ln.strip().endswith("."))]

    summary_src = sec_text.get("summary", "").strip()
    summary_text = None
    if summary_src:
        if doc is not None:
            sents = [s.text.strip() for s in nlp()(summary_src[:1500]).sents]
            summary_text = " ".join(sents[:2])
        else:
            summary_text = summary_src[:300]

    words = len(text.split())
    text_terms = evaluator.content_terms(text)
    fit = domain_fit(skills, text_terms, domain_corpus)
    ranked = sorted(fit, key=lambda d: -fit[d]["score"])
    suggested = ranked[0] if ranked and fit[ranked[0]]["score"] > 0 else None

    info = {
        "name": _guess_name(lines, doc),
        "email": email,
        "phone": phone,
        "links": links,
        "locations": places,
        "skills": skills,
        "skill_counts": skill_counts,
        "soft_skills": [s for s in skills if SKILLS[s][0] == [HR] or HR == SKILLS[s][0][0]],
        "experience": {"years": years, "months": months, "level": level_for(years, fresher), "fresher": fresher,
                       "organisations": orgs},
        "education": {"entries": education, "highest": highest, "score": gpa},
        "certifications": certifications,
        "projects_count": len(projects),
        "sections": sorted(k for k in sections if k != "header" and sections[k]),
        "summary_text": summary_text,
        "domain_fit": fit,
        "suggested_domain": suggested,
        "word_count": words,
        "engine": "spaCy en_core_web_sm + pypdf/python-docx" if doc is not None else "rules only (spaCy model missing)",
        "version": PARSER_VERSION,
    }
    info["quality"], info["tips"] = resume_quality(text, words, info)
    top = ", ".join(skills[:3]) if skills else "no recognised skills"
    exp = "fresher" if info["experience"]["level"].startswith("Fresher") else f"{years:g} years' experience"
    info["headline"] = (f"{info['experience']['level'].split(' /')[0]} candidate ({exp})"
                        + (f", strongest fit for {suggested}" if suggested else "") + f" — top skills: {top}.")
    return info


def analyse(path, domain_corpus, today=None):
    text = extract_text(path)
    result = analyse_text(text, domain_corpus, today)
    result["characters"] = len(text)
    return result


def profile_suggestions(info):
    """Values the candidate can copy into their profile form."""
    exp = info["experience"]
    parts = []
    if exp["years"] >= 1:
        parts.append(f"{exp['years']:g} years of experience")
    elif exp["fresher"] or exp["years"] < 1:
        parts.append("Fresher")
    if exp["organisations"]:
        parts.append("Worked at " + ", ".join(exp["organisations"][:4]))
    if info["education"]["entries"]:
        edu, score = info["education"]["entries"][0], info["education"]["score"]
        parts.append(edu + (f" ({score})" if score and score not in edu else ""))
    if info["certifications"]:
        parts.append("Certifications: " + "; ".join(info["certifications"][:3]))
    return {"skills": ", ".join(info["skills"][:20]), "phone": info["phone"] or "", "experience": " · ".join(parts)}
