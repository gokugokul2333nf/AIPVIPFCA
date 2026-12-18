"""LLM resume review through OpenRouter, using open-weights models (NVIDIA Nemotron, Google Gemma).

The local spaCy parser (``resume_parser``) always runs first; this layer adds what rules can't
do well - a recruiter-style read of the resume (strengths, gaps, red flags, tailored interview
questions) and a second opinion on skills and experience. If the key is missing, the network is
down or every model is rate-limited, the caller simply keeps the local analysis.

Configuration (environment or ``.env``):
    OPENROUTER_API_KEY   required to enable the AI review
    OPENROUTER_MODELS    comma-separated fallback list (OpenRouter tries them in order)
"""
import datetime as dt
import json
import re
import time
import urllib.error
import urllib.request

ENDPOINT = "https://openrouter.ai/api/v1/chat/completions"
DEFAULT_MODELS = ["nvidia/nemotron-3.5-super-vl:free", "nvidia/nemotron-3.5-lightning:free",
                  "google/gemma-4-31b-it:free"]
SENIORITY = ["Fresher", "Junior", "Mid-level", "Senior", "Lead"]

SYSTEM_PROMPT = """You are an experienced technical recruiter reviewing a candidate's resume for an interview-practice platform.
Read the resume text and reply with ONE JSON object only (no markdown), using exactly these keys:
{
  "name": string or null,
  "headline": one sentence (max 30 words) summarising who the candidate is,
  "current_role": string or null,
  "total_experience_years": number (paid work + internships, 0 for students/freshers),
  "seniority": one of "Fresher", "Junior", "Mid-level", "Senior", "Lead",
  "technical_skills": [up to 25 short skill names],
  "soft_skills": [up to 8],
  "experience": [up to 5 objects {"title": string, "company": string, "period": string, "highlight": one short sentence}],
  "education": [up to 3 objects {"degree": string, "institution": string, "year": string or null, "score": string or null}],
  "certifications": [up to 6 strings],
  "strengths": [3 to 5 short sentences],
  "gaps": [2 to 4 short sentences about missing skills or weak areas],
  "red_flags": [0 to 3 short sentences, e.g. unexplained employment gaps or inconsistent dates; [] if none],
  "recommended_domain": one of DOMAINS,
  "domain_reason": one sentence,
  "interview_focus": [3 to 5 topics an interviewer should probe],
  "suggested_questions": [3 interview questions tailored to this resume]
}
DOMAINS = %s
Today's date is %s - use it for "Present"/"Current" roles when counting experience.
Only use facts present in the resume. Do not invent employers, dates or degrees."""


class ResumeAIError(RuntimeError):
    pass


def _strings(value, limit, max_len=200):
    if not isinstance(value, list):
        return []
    out = []
    for v in value:
        if isinstance(v, (str, int, float)) and str(v).strip():
            s = re.sub(r"\s+", " ", str(v)).strip()[:max_len]
            if s not in out:
                out.append(s)
    return out[:limit]


def _objects(value, keys, limit):
    if not isinstance(value, list):
        return []
    out = []
    for v in value:
        if isinstance(v, dict):
            item = {k: (re.sub(r"\s+", " ", str(v.get(k))).strip()[:160] if v.get(k) not in (None, "") else None)
                    for k in keys}
            if any(item.values()):
                out.append(item)
    return out[:limit]


def _text(value, max_len=300):
    return re.sub(r"\s+", " ", str(value)).strip()[:max_len] if isinstance(value, (str, int, float)) and str(value).strip() else None


def clean(raw, domains):
    """Validate and normalise the model's JSON so the front end can trust every field."""
    try:
        years = float(raw.get("total_experience_years") or 0)
    except (TypeError, ValueError):
        years = 0.0
    seniority = raw.get("seniority") if raw.get("seniority") in SENIORITY else None
    domain = raw.get("recommended_domain") if raw.get("recommended_domain") in domains else None
    return {
        "name": _text(raw.get("name"), 80),
        "headline": _text(raw.get("headline"), 260),
        "current_role": _text(raw.get("current_role"), 100),
        "total_experience_years": round(min(max(years, 0.0), 50.0), 1),
        "seniority": seniority,
        "technical_skills": _strings(raw.get("technical_skills"), 25, 60),
        "soft_skills": _strings(raw.get("soft_skills"), 8, 60),
        "experience": _objects(raw.get("experience"), ("title", "company", "period", "highlight"), 5),
        "education": _objects(raw.get("education"), ("degree", "institution", "year", "score"), 3),
        "certifications": _strings(raw.get("certifications"), 6, 140),
        "strengths": _strings(raw.get("strengths"), 5),
        "gaps": _strings(raw.get("gaps"), 4),
        "red_flags": _strings(raw.get("red_flags"), 3),
        "recommended_domain": domain,
        "domain_reason": _text(raw.get("domain_reason"), 260),
        "interview_focus": _strings(raw.get("interview_focus"), 5, 120),
        "suggested_questions": _strings(raw.get("suggested_questions"), 3, 240),
    }


def parse_json(content):
    if not content:
        raise ResumeAIError("The model returned an empty reply.")
    content = re.sub(r"^```(?:json)?\s*|\s*```$", "", content.strip())
    start, end = content.find("{"), content.rfind("}")
    if start < 0 or end <= start:
        raise ResumeAIError("The model did not return JSON.")
    try:
        return json.loads(content[start:end + 1])
    except json.JSONDecodeError as exc:
        raise ResumeAIError("The model returned malformed JSON.") from exc


def review(text, domains, api_key, models=None, timeout=45, attempts=2):
    """Ask OpenRouter for a structured review. Returns (cleaned_dict, model_id, seconds)."""
    if not api_key:
        raise ResumeAIError("OPENROUTER_API_KEY is not set.")
    body = {
        "models": models or DEFAULT_MODELS,
        "messages": [{"role": "system", "content": SYSTEM_PROMPT % (json.dumps(list(domains)), dt.date.today().isoformat())},
                     {"role": "user", "content": "RESUME:\n" + text[:14000]}],
        "response_format": {"type": "json_object"},
        "reasoning": {"enabled": False},
        "temperature": 0.1,
        "max_tokens": 2500,
    }
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json",
               "X-Title": "AI Virtual Interviewer"}
    last = None
    started = time.monotonic()
    for attempt in range(attempts):
        req = urllib.request.Request(ENDPOINT, data=json.dumps(body).encode(), headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = json.load(resp)
            if data.get("error"):
                raise ResumeAIError(str(data["error"].get("message", "OpenRouter error"))[:200])
            content = data["choices"][0]["message"].get("content")
            return clean(parse_json(content), domains), data.get("model"), round(time.monotonic() - started, 1)
        except urllib.error.HTTPError as exc:
            detail = exc.read()[:300].decode("utf-8", "ignore")
            last = ResumeAIError(f"OpenRouter HTTP {exc.code}: {detail}")
            if exc.code in (401, 402, 403):
                break  # bad key / no credit: retrying won't help
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last = ResumeAIError(f"Couldn't reach OpenRouter ({exc.__class__.__name__}).")
        except (ResumeAIError, KeyError, IndexError, TypeError, ValueError) as exc:
            last = exc if isinstance(exc, ResumeAIError) else ResumeAIError("Unexpected OpenRouter response.")
        if attempt + 1 < attempts:
            time.sleep(2)
    raise last or ResumeAIError("OpenRouter review failed.")
