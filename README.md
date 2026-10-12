# JobWayFinder: find jobs that fit, apply with a tailored CV

JobWayFinder helps you find your way to the right job. An AI job application assistant: it reads your resume, finds live jobs that fit, and prepares a tailored CV and cover letter for each one.

Production-structured job application assistant for Windows/local development. AI runs through **Ollama** (no paid LLM APIs). Phases are delivered incrementally; **Phase 9** adds Celery task boundaries, analytics, security hardening, and full verification on top of the Phase 1–8 foundation.

## Quick start (exact commands — Windows PowerShell)

**One-time setup** (from project root `jobagent`):

```powershell
cd C:\Users\Siri Nenta\OneDrive\Desktop\jobagent
copy .env.example .env
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
cd backend
python manage.py migrate
cd ..\frontend
npm install
cd ..
```

**Run all Phase 1 tests** (backend + frontend):

```powershell
cd C:\Users\Siri Nenta\OneDrive\Desktop\jobagent
.\scripts\verify-phase1.ps1
```

Or manually:

```powershell
.\.venv\Scripts\Activate.ps1
python backend\manage.py check
python backend\manage.py test accounts candidates
cd frontend
npm run test
```

**Run the application** (two terminals):

Terminal 1 — API:

```powershell
cd C:\Users\Siri Nenta\OneDrive\Desktop\jobagent
.\.venv\Scripts\Activate.ps1
cd backend
python manage.py runserver 127.0.0.1:8000
```

Terminal 2 — UI:

```powershell
cd C:\Users\Siri Nenta\OneDrive\Desktop\jobagent\frontend
npm run dev
```

Open **http://localhost:5173** → Register → Analytics.

Optional admin user:

```powershell
cd C:\Users\Siri Nenta\OneDrive\Desktop\jobagent\backend
..\.venv\Scripts\python manage.py createsuperuser
```

Admin site: http://127.0.0.1:8000/admin/

## Prerequisites

1. **Python 3.11+** — [python.org](https://www.python.org/downloads/) (check "Add Python to PATH")
2. **Node.js 20+** — [nodejs.org](https://nodejs.org/)
3. **Git** (optional)
4. **Redis** — required from Phase 9 for Celery (optional in Phase 1)
5. **Ollama** — required from Phase 2 for resume parsing ([ollama.com](https://ollama.com/download))

## Project layout

```
jobagent/
  backend/          # Django + DRF
  frontend/         # React + Vite + TypeScript + Tailwind
  .env.example
  requirements.txt
```

## 1. Environment

Copy the example env file at the repo root:

```powershell
cd C:\Users\Siri Nenta\OneDrive\Desktop\jobagent
copy .env.example .env
```

Edit `.env` and set a strong `SECRET_KEY`.

## 2. Python virtual environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## 3. Django setup (Phases 1–8)

```powershell
cd backend
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

API base: `http://127.0.0.1:8000/api/`

| Endpoint | Method | Auth |
|----------|--------|------|
| `/api/auth/register/` | POST | No |
| `/api/auth/login/` | POST | No (returns JWT access + refresh) |
| `/api/auth/me/` | GET | Bearer JWT |
| `/api/candidate/` | GET, PUT | Bearer JWT |
| `/api/resumes/upload/` | POST | Bearer JWT |
| `/api/resumes/` | GET | Bearer JWT |
| `/api/resumes/{id}/parse/` | POST | Bearer JWT |
| `/api/resumes/{id}/file/` | GET | Bearer JWT |
| `/api/jobs/` | GET, POST | Bearer JWT |
| `/api/jobs/discover/` | POST | Bearer JWT; Greenhouse or Lever public board |
| `/api/jobs/{id}/` | GET, PUT, DELETE | Bearer JWT for owned jobs |
| `/api/jobs/preferences/` | GET, PUT | Bearer JWT |
| `/api/matches/` | GET | Bearer JWT |
| `/api/matches/jobs/{id}/` | POST | Bearer JWT |
| `/api/recommendations/` | GET | Bearer JWT |
| `/api/applications/prepare/` | POST | Bearer JWT |
| `/api/applications/` | GET | Bearer JWT |
| `/api/applications/{id}/` | GET, PUT | Bearer JWT |
| `/api/applications/{id}/approve/` | POST | Bearer JWT |
| `/api/applications/{id}/assist/` | POST | Bearer JWT, approved only |
| `/api/analytics/` | GET | Bearer JWT |

## 4. Frontend setup

```powershell
cd ..\frontend
npm install
npm run dev
```

Open `http://localhost:5173` — Vite proxies `/api` to Django.

## 5. SQLite vs PostgreSQL

Default: SQLite (`backend/db.sqlite3`). For PostgreSQL, set in `.env`:

```
DATABASE_URL=postgres://USER:PASSWORD@localhost:5432/jobagent
```

Then run migrations again.

## 6. Redis (later phases)

Install Redis on Windows (WSL, Memurai, or Docker). Default broker URL:

```
REDIS_URL=redis://localhost:6379/0
```

## 7. Ollama and local matching (Phases 2+)

1. Install Ollama for Windows.
2. Start the Ollama app or service.
3. Pull a model (name must match `.env`):

```powershell
ollama pull qwen3
```

Configure in `.env`:

```
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=qwen3
MATCHING_EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
```

If Ollama is not running, AI features will return a clear error with setup steps (no fallback to paid APIs).

### Resume workflow

1. Open **Resume** in the authenticated frontend.
2. Choose a readable PDF or DOCX file up to 10 MB and select **Upload & find jobs**.
3. The text is extracted (PyMuPDF / python-docx), Ollama turns it into a structured profile, and
   `POST /api/resumes/{id}/jobs/` searches live public remote-job feeds (Jobicy, RemoteOK, Remotive)
   for listings similar to your titles and skills, ranked locally by skill overlap + text similarity.
4. Use **Find similar jobs** on an already parsed resume to refresh results without re-parsing.

On CPU-only machines an 8B model takes several minutes per resume. Tune `OLLAMA_TIMEOUT_SECONDS`
(default 900) and `OLLAMA_NUM_CTX` (default 8192), or use a smaller model such as `qwen3:4b`.
If the Sentence Transformer cannot load (e.g. Windows Application Control blocks scipy DLLs),
matching falls back to a built-in TF-IDF similarity.

Scanned image-only PDFs are reported clearly and are not sent to the model. Parsed data is validated before it updates the candidate profile; missing information remains empty and is never invented.

### Live job search (Find jobs)

Open **Find jobs**, type any role or keyword (e.g. `Strategic Finance Analyst`) and a location
(e.g. `Hyderabad, India`). `POST /api/jobs/search/` queries every enabled source in parallel,
de-duplicates, prefers roles open to that location, and ranks them against your parsed resume.

| Source | Key in `.env` | Covers |
|--------|---------------|--------|
| JSearch (RapidAPI) | `JSEARCH_API_KEY` | Google for Jobs: LinkedIn, Indeed, Glassdoor, company sites |
| Adzuna | `ADZUNA_APP_ID`, `ADZUNA_APP_KEY` | Job boards in India, UK, US and more |
| Jooble | `JOOBLE_API_KEY` | Naukri, Indeed, Monster and 70+ boards |
| Himalayas, Jobicy, RemoteOK, Remotive | none | Remote roles |

All have free tiers. Without keys only remote roles are searched. LinkedIn, Indeed and Naukri have
no public job API and forbid scraping, so every search also returns prefilled search links to them.

### Matching workflow

1. Upload and parse a resume, then set job preferences.
2. Save a permitted job listing in **Jobs**.
3. Select **Calculate match** to compute skill (35%), experience (20%), location (15%), salary (10%), and semantic (20%) scores.

The first semantic match downloads or loads the configured open-source Sentence Transformer model locally. No paid API is used. If the model is unavailable, the API returns a setup error instead of silently falling back to a hosted service.

### Recommendations workflow

1. Calculate matches for saved jobs from the **Jobs** page.
2. Open **Recommended** to see persisted matches ranked by overall score.
3. Filter by minimum score, remote-only roles, title, company, or description.

Recommendations default to matches at or above 70% and exclude companies listed in job preferences.

## 8. Application preparation workflow

1. Select **Prepare application** from a saved or recommended job.
2. Optionally provide application questions, one per line.
3. Ollama generates a cover letter, resume suggestions, relevant projects, skills to highlight, and draft answers using only the candidate profile and parsed resume.
4. Edit the cover letter and answers in **Applications**.
5. Select **Approve & continue** only after review.

Approval changes the draft status only. No application is submitted automatically, and the application never falls back to a paid API.

## 9. Application tracking workflow

1. Open **Applications** to search drafts by role, company, or notes.
2. Filter the list by status, then update status inline as the application progresses.
3. Mark an application **Applied** after manual submission; the API records the applied timestamp.
4. Use **Review** to edit the preparation draft and candidate answers.

Tracking is private to the authenticated candidate. Status changes only update local records; no external job site is contacted.

## 10. Phase 3 job workflow

1. Open **Preferences** and save desired roles, locations, skills, salary, experience, and work arrangement.
2. Open **Jobs** and paste a permitted public listing or LinkedIn URL with its description.
3. Search saved jobs by title, company, or description.

LinkedIn remains user-assisted only: the application does not bypass login, CAPTCHA, anti-bot controls, or rate limits, and it does not submit applications automatically.

### Dynamic public-source discovery

On the **Jobs** page, use **Discover jobs** with a public Greenhouse board identifier or Lever site identifier. Examples:

```text
Greenhouse: stripe
Greenhouse URL: https://boards.greenhouse.io/stripe
Lever: stripe
```

The discovery task imports public listings, deduplicates by listing URL, and queues profile matching through Celery. After matches are ready, use **Recommended** and **Prepare application**.

Automatic submission is not generic across ATS providers. It requires a source-specific authorized submission API and employer permission; this implementation does not claim to submit Greenhouse or Lever applications without those permissions.

## 11. Playwright-assisted workflow

Install the local Chromium browser once after installing Python dependencies:

```powershell
playwright install chromium
```

After approving an application, select **Open listing for manual submission**. Phase 8 only opens the public HTTP(S) listing in a visible local browser and displays a manual-submission warning. It does not log in, bypass CAPTCHA or anti-bot controls, fill forms, click submit, scrape protected content, or evade rate limits.

## 12. Background processing and analytics

Run Redis locally, then start a Celery worker from `backend/`:

```powershell
redis-server
```

In another terminal:

```powershell
celery -A config worker -l info
```

Long-running resume parsing, hybrid matching, and application preparation are exposed as registered Celery tasks. Development tests do not require Redis; set `CELERY_TASK_ALWAYS_EAGER=True` for local synchronous task execution.

Open **Analytics** to see candidate-scoped jobs, matches, application pipeline counts, response rate, interview rate, rejections, and selected applications.

Run the full local verification script:

```powershell
.\scripts\verify-phase9.ps1
```

## 13. Production security

Set `DEBUG=False`, a strong `SECRET_KEY`, `ALLOWED_HOSTS`, and `CSRF_TRUSTED_ORIGINS` in `.env`. Production mode enables HTTPS redirect, secure session/CSRF cookies, HSTS, `X-Frame-Options: DENY`, content-type sniffing protection, and same-origin referrer policy.

## Troubleshooting

| Issue | Fix |
|-------|-----|
| CORS errors | Ensure `CORS_ALLOWED_ORIGINS` includes `http://localhost:5173` |
| 401 on `/api/candidate/` | Log in again; JWT may have expired |
| `ModuleNotFoundError: django` | Activate `.venv` and reinstall requirements |
| Port 8000 in use | `python manage.py runserver 8001` and update Vite proxy |
| Registration email duplicate | Use a different email |

## Roadmap

- **Phase 1** — Auth + candidate profile
- **Phase 2** — Resume upload, PDF/DOCX extraction, Ollama parser
- **Phase 3** — Jobs, ingestion, preferences
- **Phase 4** — Hybrid matching + embeddings
- **Phase 5** — Recommended jobs UI
- **Phase 6** — Application preparation
- **Phase 7** — Application tracking
- **Phase 8** — Permitted Playwright workflows + human approval
- **Phase 9** — Celery, analytics, hardening (current)

## LinkedIn note

LinkedIn is supported only via **user-provided URLs/descriptions** and manual final submission. No CAPTCHA/login bypass or prohibited scraping.

The app does not claim to connect to a LinkedIn account or auto-submit LinkedIn applications. LinkedIn account automation requires an official permitted integration and user authorization; without that, the local workflow is: paste the public URL and description, calculate matches, prepare the application, open the listing after approval, and submit manually.

## License

Local development project — add your license as needed.
