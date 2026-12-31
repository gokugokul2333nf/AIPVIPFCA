# AI-Powered Virtual Interview Platform for Candidate Assessment

**Live demo:** https://aipvipfca.vercel.app (Vercel + Neon Postgres)

A React single-page app on a Flask + SQLite JSON API that lets candidates attend timed, proctored text or video interviews,
scores every answer with a rule-based NLP evaluator (clarity, content quality, confidence), gives
personalised feedback, tracks progress over sessions, and gives admins a dashboard to review, select
or reject candidates and manage the question bank.

Built from the project report *AIPVIPFCA* (Python/Flask back end, SQLite database, NumPy evaluator),
with the front end rebuilt in **React 19 + Vite** and a new design.

## Run it

Requires Python 3.10+ and Node 20+.

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m spacy download en_core_web_sm      # English model used by the resume analyser
cd frontend && npm install && npm run build && cd ..
python app.py
```

Optional – AI resume review with an open-weights model on OpenRouter: put your key in a `.env` file next to
`app.py` (it is git-ignored):

```
OPENROUTER_API_KEY=sk-or-v1-...
# optional fallback list, tried in order:
# OPENROUTER_MODELS=nvidia/nemotron-3.5-super-vl:free,nvidia/nemotron-3.5-lightning:free,google/gemma-4-31b-it:free
```

Open <http://127.0.0.1:5050>. Flask serves the built React app from `frontend/dist` and the API under `/api`.
(Port 5000 is used by AirPlay on macOS; set `PORT=5000` to change it.)

### Developing the front end

Run the API and the Vite dev server side by side (hot reload; `/api` and `/files` are proxied to Flask):

```bash
python app.py                      # terminal 1 – API on :5050
cd frontend && npm run dev         # terminal 2 – open http://localhost:5173
```
The database `instance/interview.sqlite3` is created and seeded on first start. To start over, delete the
`instance/` folder.

Use **Google Chrome** for the video interview: it supports camera recording, text-to-speech and
speech-to-text (Web Speech API). Camera/mic only work on `localhost`/`127.0.0.1` or over HTTPS.

### Default admin accounts

| Username | Password | Priority | Can do |
|---|---|---|---|
| admin1 | admin123 | 3 (highest) | everything, including deleting questions, interviews and candidates |
| admin2 | admin456 | 2 | view, add/edit questions, select/reject candidates |
| admin3 | admin789 | 1 (lowest) | view only |

These passwords are public. Before putting the app online, set your own in the environment (or `.env`):
`ADMIN1_PASSWORD`, `ADMIN2_PASSWORD` and `ADMIN3_PASSWORD`. They are applied when the app starts, also to an
existing database, and sign out anyone using the old password. An admin without a variable keeps its password.
The sign-in page lists the default logins only on a local copy that still uses them.

## Tests

```bash
pytest -q
```

26 tests cover the testing chapters of the report: authentication, CSRF, candidate profile, interview
module (text and video), AI evaluation, feedback, performance tracking, admin priority levels, database
operations, proctoring, resume parsing (PDF/DOCX/TXT, mocked AI review) and validation/error handling.

## Modules (report §4.1)

| Module | Where |
|---|---|
| Virtual Interview | `/app/start` → `/interview/:id` (`frontend/src/pages/candidate/InterviewRoom.jsx`); API `/api/interviews/*` |
| AI Evaluation | `evaluator.py` – rule-based NLP with NumPy |
| Feedback | per-question tips, keyword chips, model answers on `/app/results/:id`; platform feedback form on `/app/submitted/:id` |
| Performance Tracking | candidate `/app` (score trend, skill radar, domain averages), `/app/history`; admin `/admin` |

Admin console: `/admin` overview, `/admin/interviews` (filters, search, report + select/reject),
`/admin/selected`, `/admin/candidates`, `/admin/questions` (add/edit drawer), `/admin/feedback`.

### How answers are scored

* **Content quality** – share of the question's expected keywords the answer covers (with light stemming and
  synonyms) plus cosine similarity to the model answer.
* **Clarity** – sentence length, filler words (“um”, “basically”), repetition, and structure words (“first”,
  “because”, “for example”).
* **Confidence** – hedging (“I think”, “maybe”) vs assertive language and answer length; in video mode the
  candidate's self-rated confidence slider counts for 20%.
* **Overall** = 50% content + 25% clarity + 25% confidence. An interview **passes at 60**.

### Interview session features

* Domain (5) × difficulty (Easy/Medium/Hard) question selection, 10 questions, 2 minutes each
  (`QUESTIONS_PER_INTERVIEW`, `SECONDS_PER_QUESTION` in `app.py`).
* Previous/Next navigation, question jump bar, autosave, resume an unfinished interview.
* Proctoring: fullscreen, tab-switch / fullscreen-exit warnings, auto-submit at 3 warnings, paste blocked.
* Text mode: read question aloud, voice typing.
* Video mode: animated AI interviewer that asks each question aloud, webcam preview, per-answer video
  recording (viewable by the candidate and admins), speech-to-text, hints, confidence slider.

## Deploying on Vercel

`index.py` exposes the Flask app and `vercel.json` routes every path to it; the built React app in
`frontend/dist` is committed so no Node build step is needed. Vercel runs several server instances at once,
so local SQLite files don't work there: connect a **Neon** Postgres database to the project (Vercel → Storage)
and the app picks up `DATABASE_URL` (or the `NEON_`-prefixed variant) automatically. With it set, all data, uploaded resumes/videos and the
session secret live in Postgres, so every instance shares them. Run the tests against Postgres with
`TEST_DATABASE_URL=postgresql://... pytest`. Vercel limits request bodies to 4.5 MB, which caps video answers.

## Resume analysis

When a candidate uploads a resume (PDF, DOCX or TXT) it is analysed in two layers:

1. **Local, always on** (`resume_parser.py`): pypdf / python-docx extract the text; spaCy `en_core_web_sm`
   finds the name, employers and locations; a skill vocabulary of ~100 skills (aliases such as `reactjs`,
   `k8s`, `C++` handled) is matched; work-history date ranges are merged into total experience; education,
   CGPA, certifications, contact details and links are extracted. A resume-quality score with tips is computed,
   and NumPy cosine similarity against each domain's question bank plus skill coverage gives a **0–100 fit per
   interview domain** and a suggested first interview.
2. **AI review, optional** (`resume_ai.py`): if `OPENROUTER_API_KEY` is set, the text is sent to an open-weights
   model on OpenRouter (default: NVIDIA Nemotron 3.5 free tier, falling back to Gemma 4) which returns a
   recruiter-style read – headline, strengths, gaps, red flags, topics to probe and three interview questions
   tailored to the resume. If the call fails or is rate-limited, the local analysis is kept.

Candidates see the insights on **Profile** (with *Fill profile from resume*) and get the best-fit domain and
difficulty preselected on **New interview**. Recruiters see them on the candidate page next to the actual
interview scores per domain, a fit snapshot on each interview report, and a *Resume fit* column on Candidates.

Privacy: with the key set, resume text leaves the server and goes to OpenRouter and the model provider; free
models may log prompts. Leave the key unset to keep everything local.

## Database (report §4.3)

`users`, `candidate_profiles`, `interviews`, `questions`, `answers`, `results` keep the documented columns;
extra columns were added where features need them (e.g. `username`, `priority`, per-parameter scores).
`candidate_profiles.resume_analysis` stores the resume analysis as JSON. Two support tables: `interview_questions` (which questions an interview drew, in order) and
`attender_feedback` (the post-interview platform feedback form). Schema: `db.py`.

## Project layout

```
app.py            Flask app factory, CSRF check, serves the React build (SPA fallback)
api.py            JSON API: auth, candidate, interview, admin routes + protected file downloads
services.py       queries and business logic shared by the routes (stats, reports, finalising interviews)
evaluator.py      NLP rule-based scoring
resume_parser.py  local resume analysis (pypdf, python-docx, spaCy, NumPy)
resume_ai.py      optional OpenRouter open-model resume review
db.py             SQLite schema + seeding
seed_data.py      default admins + 60 starter questions
frontend/         React app (Vite)
  src/lib/          API client (CSRF header), auth context, hooks, formatting
  src/components/   design-system UI, charts, app shell, shared report
  src/pages/        landing, auth, candidate/* and admin/* pages
tests/            pytest API tests
instance/         SQLite DB, uploads, secret key (created at runtime, git-ignored)
```

## Security notes

Passwords are hashed (Werkzeug PBKDF2), every non-GET API request must carry the session's CSRF token (`X-CSRF-Token`), all SQL is
parameterised, uploaded resumes and videos are only served to their owner or admins, and the session
cookie is HttpOnly/SameSite=Lax.
