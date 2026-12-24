# SyncX Coaching Chatbot: Backend

REST API for a multi-institute coaching-centre chatbot. It answers questions about courses, fees,
timings, admissions and contacts in English, Roman Urdu and (for common questions) Urdu script,
using only what is stored for that institute. No paid AI service is needed.

The demo data comes from the SYNCX Coaching Centre handbook, which is fictional demonstration data.

## Technology
Python 3.11+, FastAPI, SQLAlchemy 2.0, Alembic, Pydantic v2, PostgreSQL (SQLite for development),
JWT (PyJWT), Argon2id password hashing, RapidFuzz, Pytest.

## Project structure
```
app/
  main.py                 app factory, CORS, logging, error safety net
  core/                   settings, security, errors, rate limit, auth dependencies
  database/               engine, sessions, declarative base
  models/                 SQLAlchemy models
  schemas/                request and response validation
  api/v1/                 public, auth and admin routes
  services/
    chatbot_service.py    decides how to answer; session context
    knowledge_service.py  loads ONE institute's data
    retrieval_service.py  FAQ and knowledge matching
    responses.py          English / Roman Urdu / Urdu templates
  utils/text.py           normalisation, synonyms, spelling correction
migrations/               Alembic
scripts/                  extract_pdf, import_data, create_admin, generate_docs, curation
data/institutes/          handbook PDF and the structured syncx.json
tests/
docs/                     API.md, openapi.json, syncx-client.js
```

## Run it locally (SQLite)
**1. Virtual environment and dependencies**
```bash
python -m venv .venv
source .venv/bin/activate          # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
```
**2. Settings**
```bash
cp .env.example .env               # Windows: copy .env.example .env
python -c "import secrets; print(secrets.token_urlsafe(48))"
```
Paste the printed value after `JWT_SECRET=` in `.env`.

**3. Database, data, admin**
```bash
alembic upgrade head
python -m scripts.import_data
python -m scripts.create_admin --institute demo-coaching --email you@example.com --name "Your Name"
```
**4. Start**
```bash
uvicorn app.main:app --reload
```
Open http://localhost:8000/docs, or check http://localhost:8000/health.

**Tests:** `pytest`

## PostgreSQL
```sql
CREATE USER syncx WITH PASSWORD 'choose-a-strong-password';
CREATE DATABASE syncx OWNER syncx;
```
Set `DATABASE_URL=postgresql://syncx:PASSWORD@localhost:5432/syncx` in `.env`, then run step 3.
To run the tests on PostgreSQL, set `TEST_DATABASE_URL` to a **separate, disposable** database
(the tests drop every table in it).

## Environment variables
| Variable | Default | Purpose |
|---|---|---|
| `JWT_SECRET` | required | Signs admin tokens, 32+ characters |
| `DATABASE_URL` | `sqlite:///./syncx.db` | SQLite or PostgreSQL URL |
| `APP_ENV` | `development` | `production` refuses SQLite and `*` CORS |
| `CORS_ORIGINS` | localhost 3000, 5173 | Exact frontend origins, comma-separated |
| `ACCESS_TOKEN_MINUTES` | 60 | Admin token lifetime |
| `CHAT_RATE_LIMIT_PER_MINUTE` | 30 | Per client IP |
| `PUBLIC_RATE_LIMIT_PER_MINUTE` | 120 | Per client IP |
| `LOGIN_RATE_LIMIT_PER_MINUTE` | 5 | Per client IP |
| `TIMEZONE` | `Asia/Karachi` | Decides which intake is "next" |
| `LOG_LEVEL` | `INFO` | |
| `ENABLE_DOCS` | `true` | `/docs` and `/openapi.json` |

## Database
| Table | Holds | Notes |
|---|---|---|
| `institutes` | name, slug, address, contacts, hours | slug unique |
| `courses` | fees, duration, eligibility, syllabus, timetable, intakes, aliases | unique (institute, code) |
| `batches` | days, times, start date, seats, status | composite FK: same institute as its course |
| `faqs` | question, answer, keywords, alternatives, source | optional course link, same-institute FK |
| `knowledge_entries` | title, content, source page | |
| `chat_sessions` | random session id, follow-up context | |
| `chat_messages` | question, reply, matched source, confidence, time | composite FK to session |
| `admins` | name, email, Argon2 hash, role | `admin` or `viewer` |

Migrations: `alembic upgrade head` to apply; after changing models,
`alembic revision --autogenerate -m "..."` and review the file.

## Importing data
`python -m scripts.import_data [file.json] [--update]` runs in one transaction. Re-running adds only
missing rows. `--update` overwrites imported rows with the file's values, **including admin edits**.
Rows deleted by an admin are re-created by a later import.

`python -m scripts.extract_pdf` rebuilds `syncx.json` from the handbook and re-checks fee totals.
It only understands this handbook's layout.

### Adding another institute
Write a JSON file shaped like `data/institutes/syncx.json` (`institute`, `courses`, `faqs`,
`knowledge`) with a new `slug`, import it, and create its admin. No engine changes. Give courses
`aliases`, and `facets` (`grade`, `stream`, `level`) so "class 9 science" style questions work.

## How the chatbot answers
1. Normalises the message (Roman Urdu and Urdu words, synonyms, typos).
2. Finds the course by name, alias, grade or stream. Several matches: it asks which one.
3. Fees, timings, duration, eligibility and dates are read from the course and batch tables.
4. Everything else is matched against FAQs, then knowledge entries.
5. Otherwise it says it is not sure and gives the institute's contacts.

Course-fee FAQs are never used to answer: the course rows are the only source for prices. When an
admin changes a course, FAQs linked to it are switched off and others to review are listed.

**Limits of this MVP**
- It matches words, not meaning. Unusual wording can get a fallback or, less often, a wrong FAQ.
  Review `recent_unanswered` in `/admin/stats` and add alternative phrasings.
- Urdu script covers common words only. FAQ and policy answers are in English.
- It does not calculate discounts; it states the rules.
- It does not confirm seats, take admissions or payments.

The retrieval step is where an optional LLM re-ranker could be added later.

## API and frontend integration
See [docs/API.md](docs/API.md) (every endpoint, bodies, errors, `fetch()` examples),
[docs/syncx-client.js](docs/syncx-client.js) and [docs/openapi.json](docs/openapi.json).

## Deployment
Any host that runs Docker or Python with managed PostgreSQL will do. The included `Dockerfile`
applies migrations and starts the server.

1. Set `APP_ENV=production`, `DATABASE_URL`, `JWT_SECRET`, `CORS_ORIGINS`, `ENABLE_DOCS=false`.
2. Deploy, then run once: `python -m scripts.import_data` and `python -m scripts.create_admin ...`.
3. Serve over HTTPS only.
4. Set `FORWARDED_ALLOW_IPS` to your proxy's address (see your host's documentation). Without it,
   all visitors can appear as one IP and share one rate limit.

Before going live with real students:
- Replace the fictional handbook data.
- Rate limits are per process. For several workers or instances, use a shared limiter.
- Chat messages are kept indefinitely (ID-card and card numbers are masked). Decide a retention period.
- Back up the database.
- Limit request body size at your proxy too; the app only checks the `Content-Length` header.
- There is no password-change or token-revocation endpoint. Re-run `create_admin` to reset a
  password; existing tokens last until they expire.
