"""Rule-based NLP evaluation of interview answers (report section 4.1 / 4.4).

Each answer is scored 0-100 on three parameters:

* content    - coverage of the question's expected keywords plus cosine similarity
               of the answer to the model answer (bag of stemmed words, NumPy).
* clarity    - sentence length, filler words, repetition and use of structure words.
* confidence - hedging vs assertive language and answer length; in video mode the
               candidate's self-rated confidence slider is blended in.

overall = 50% content + 25% clarity + 25% confidence.
"""
import re
from collections import Counter

import numpy as np

PASS_MARK = 60.0
WEIGHTS = np.array([0.50, 0.25, 0.25])  # content, clarity, confidence

STOPWORDS = set("""
a an the and or but if then so of to in on at by for with from as is are was were be been being
it its this that these those i me my we our you your he she they them their his her
do does did done have has had having not no yes can could would should will shall may might must
there here what which who whom when where why how all any each some such very just also than too
into about over under again further once more most other only own same both few out up down off
""".split())

FILLERS = ["um", "uh", "erm", "hmm", "like", "basically", "actually", "literally", "you know",
           "i mean", "sort of", "kind of", "stuff", "things"]
HEDGES = ["maybe", "perhaps", "i think", "i guess", "i suppose", "not sure", "probably", "might be",
          "i don't know", "i dont know", "no idea", "possibly", "kind of", "sort of", "hopefully"]
ASSERTIVE = ["definitely", "clearly", "certainly", "i am confident", "i'm confident", "i have",
             "i built", "i developed", "i led", "i designed", "i implemented", "in my experience",
             "for example", "for instance", "specifically", "i achieved", "i improved", "i managed"]
STRUCTURE = ["first", "firstly", "second", "secondly", "finally", "because", "therefore", "however",
             "for example", "for instance", "such as", "in addition", "as a result", "on the other hand",
             "overall", "in summary", "this means"]

WORD_RE = re.compile(r"[a-z0-9@+#][a-z0-9@+#\-'/_.]*")


def stem(word):
    word = word.strip("'.-/")
    for suffix in ("ational", "ization", "isation", "ations", "ation", "ingly", "ments", "ment",
                   "ness", "ings", "ing", "ies", "ied", "ers", "ed", "es", "ly", "er", "s"):
        if word.endswith(suffix) and len(word) - len(suffix) >= 3:
            word = word[: -len(suffix)]
            break
    return word


def tokenize(text):
    return WORD_RE.findall((text or "").lower())


def content_terms(text):
    return [stem(t) for t in tokenize(text) if t not in STOPWORDS and len(t) > 1]


def count_phrases(text_lower, phrases):
    total = 0
    for p in phrases:
        total += len(re.findall(r"(?<![a-z])" + re.escape(p) + r"(?![a-z])", text_lower))
    return total


def cosine(a_terms, b_terms):
    if not a_terms or not b_terms:
        return 0.0
    vocab = sorted(set(a_terms) | set(b_terms))
    index = {w: i for i, w in enumerate(vocab)}
    va, vb = np.zeros(len(vocab)), np.zeros(len(vocab))
    for w, c in Counter(a_terms).items():
        va[index[w]] = c
    for w, c in Counter(b_terms).items():
        vb[index[w]] = c
    denom = np.linalg.norm(va) * np.linalg.norm(vb)
    return float(va @ vb / denom) if denom else 0.0


def parse_keywords(keywords):
    """'a|b, c' -> [['a', 'b'], ['c']] (each group is one concept)."""
    groups = []
    for chunk in (keywords or "").split(","):
        alts = [a.strip().lower() for a in chunk.split("|") if a.strip()]
        if alts:
            groups.append(alts)
    return groups


def keyword_hits(answer, keywords):
    lower = (answer or "").lower()
    stems = set(content_terms(answer))
    matched, missed = [], []
    for alts in parse_keywords(keywords):
        hit = False
        for alt in alts:
            if " " in alt or not alt.isalnum():
                if alt in lower:
                    hit = True
            elif stem(alt) in stems or alt in stems:
                hit = True
            if hit:
                break
        (matched if hit else missed).append(alts[0])
    return matched, missed


def clamp(x, lo=0.0, hi=100.0):
    return float(max(lo, min(hi, x)))


def evaluate_answer(answer, keywords="", ideal_answer="", self_confidence=None):
    """Score one answer. Returns a dict with score, clarity, content, confidence, feedback."""
    text = (answer or "").strip()
    words = tokenize(text)
    n = len(words)
    if n == 0:
        return {"score": 0.0, "clarity": 0.0, "content": 0.0, "confidence": 0.0,
                "matched": [], "missed": [g[0] for g in parse_keywords(keywords)],
                "feedback": "No answer was given. Even a short, honest attempt scores better than skipping."}

    lower = text.lower()
    tips, praise = [], []

    # ---- content -------------------------------------------------------
    matched, missed = keyword_hits(text, keywords)
    total_kw = len(matched) + len(missed)
    coverage = len(matched) / total_kw if total_kw else 0.5
    similarity = cosine(content_terms(text), content_terms(ideal_answer))
    content = 100 * (0.70 * coverage + 0.30 * min(1.0, similarity * 1.8))
    if n < 8:
        content *= 0.5
    elif n < 20:
        content *= 0.8
    content = clamp(content)
    if coverage >= 0.6:
        praise.append("covered the key concepts well")
    elif missed:
        tips.append("mention key ideas such as " + ", ".join(missed[:3]))

    # ---- clarity -------------------------------------------------------
    sentences = [s for s in re.split(r"[.!?]+", text) if s.strip()]
    avg_len = n / max(1, len(sentences))
    clarity = 80.0
    if avg_len > 30:
        clarity -= min(25, (avg_len - 30) * 1.2)
        tips.append("break long sentences into shorter ones")
    elif avg_len < 5 and n > 5:
        clarity -= 10
    filler_rate = count_phrases(lower, FILLERS) / n
    clarity -= min(30, filler_rate * 300)
    if filler_rate > 0.03:
        tips.append("cut filler words like 'basically' or 'um'")
    diversity = len(set(words)) / n
    if n >= 20 and diversity < 0.45:
        clarity -= 15
        tips.append("avoid repeating the same words")
    structure = count_phrases(lower, STRUCTURE)
    clarity += min(20, structure * 6)
    if structure >= 2:
        praise.append("structured the answer clearly")
    elif n >= 25:
        tips.append("use linking words (first, because, for example) to structure the answer")
    if n < 8:
        clarity = min(clarity, 40)
    clarity = clamp(clarity)

    # ---- confidence ----------------------------------------------------
    hedges = count_phrases(lower, HEDGES)
    assertive = count_phrases(lower, ASSERTIVE)
    confidence = 65.0 + min(20, assertive * 7) - min(40, hedges * 10)
    confidence += 10 if n >= 40 else (0 if n >= 15 else -20)
    if hedges >= 2:
        tips.append("sound more decisive and avoid phrases like 'I think' or 'maybe'")
    if assertive >= 1:
        praise.append("spoke with conviction and examples")
    if self_confidence is not None:
        confidence = 0.8 * confidence + 0.2 * (clamp(float(self_confidence), 0, 10) * 10)
    confidence = clamp(confidence)

    if n < 20:
        tips.append("give a fuller answer with an example")

    score = float(np.round(WEIGHTS @ np.array([content, clarity, confidence]), 1))
    parts = []
    if praise:
        parts.append("Good: you " + "; ".join(praise) + ".")
    if tips:
        parts.append("Improve: " + "; ".join(dict.fromkeys(tips)) + ".")
    return {"score": score, "clarity": round(clarity, 1), "content": round(content, 1),
            "confidence": round(confidence, 1), "matched": matched, "missed": missed,
            "feedback": " ".join(parts) or "Solid answer."}


def summarize(answer_scores):
    """Aggregate per-answer scores into a result row.

    answer_scores: list of dicts with keys score, clarity, content, confidence.
    """
    if not answer_scores:
        return {"total_score": 0.0, "clarity": 0.0, "content": 0.0, "confidence": 0.0,
                "result_status": "Fail", "strengths": "", "improvements": "Answer the questions to get a score.",
                "remarks": "No answers were submitted."}
    m = np.array([[a["score"], a["clarity"], a["content"], a["confidence"]] for a in answer_scores], dtype=float)
    total, clarity, content, confidence = (float(np.round(v, 1)) for v in m.mean(axis=0))
    dims = {"Clarity": clarity, "Content quality": content, "Confidence": confidence}

    strengths = [f"{k} ({v:.0f}/100)" for k, v in dims.items() if v >= 65]
    improvements = []
    if content < 65:
        improvements.append("Content quality: study the core concepts of the domain and cover the key terms each question asks about.")
    if clarity < 65:
        improvements.append("Clarity: answer in short, structured sentences (point, reason, example) and avoid filler words.")
    if confidence < 65:
        improvements.append("Confidence: avoid hedging ('I think', 'maybe'); state your answer directly and back it with an example.")
    unanswered = sum(1 for a in answer_scores if a["score"] == 0)
    if unanswered:
        improvements.append(f"Attempt every question: {unanswered} question(s) were left unanswered.")
    if not strengths:
        best = max(dims, key=dims.get)
        strengths.append(f"Your strongest area was {best.lower()} ({dims[best]:.0f}/100).")

    status = "Pass" if total >= PASS_MARK else "Fail"
    if total >= 80:
        remarks = "Excellent performance. Strong, well-structured answers - ready for real interviews."
    elif total >= PASS_MARK:
        remarks = "Good performance. A few areas to polish before real interviews."
    elif total >= 40:
        remarks = "Average performance. Work on the improvement areas and practise again."
    else:
        remarks = "Needs significant improvement. Review the fundamentals and retry the interview."
    return {"total_score": total, "clarity": clarity, "content": content, "confidence": confidence,
            "result_status": status, "strengths": "\n".join(strengths),
            "improvements": "\n".join(improvements), "remarks": remarks}
