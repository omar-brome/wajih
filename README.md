# Wajih — وجيه

**Bilingual (Arabic + English) job interview prep for the MENA market.**

*Wajih* (وجيه) means "distinguished / of standing" — and shares a root with *wajh* (وجه, face): you face the interview, and you walk in distinguished.

Generic interview apps ignore how hiring actually works in Beirut, Riyadh, Dubai, and Cairo: interviews that come *after* a referral, CVs with photos and nationality, salary talk that feels culturally rude, and candidates who interview in English but think in Arabic. Wajih is built around those realities.

## See it in action

> **📌 Note: everything below was captured in demo mode — no Anthropic API key was used.** With no key configured, the backend streams realistic *canned sample coaching* (see [`backend/app/ai/mock.py`](backend/app/ai/mock.py)) with the same pacing and UI as production. The coaching text shown is illustrative demo content, **not live AI output**. Set `ANTHROPIC_API_KEY` for real coaching.

The streaming coach — typing indicator, score, then the coaching note renders *before* the rest finishes generating ([MP4 version](docs/media/streaming-coach-demo.mp4), also demo mode, no API key):

![Streaming answer coaching — demo mode, no API key](docs/media/streaming-coach-demo.gif)

| | |
|---|---|
| ![Dashboard — demo mode](docs/media/02-dashboard.png) | ![Answer feedback — demo mode](docs/media/03-interview-feedback.png) |
| *Dashboard: readiness ring, streak, weak-area practice (demo data)* | *Coach feedback: quotes your words, flags "we vs I" (canned demo)* |
| ![Session debrief — demo mode](docs/media/04-debrief.png) | ![Arabic RTL question bank](docs/media/06-questions-ar-rtl.png) |
| *Post-session debrief with honest verdict (canned demo)* | *Arabic mode: true RTL + Arabic typography — seeded questions are real* |
| ![Salary intelligence](docs/media/05-salary.png) | ![Login](docs/media/01-login.png) |
| *Salary intel: seeded estimates, clearly labeled* | *وجيه — walk in distinguished* |

## What's inside

- **AI mock interviews** tailored to a real job description — in English, Modern Standard Arabic, or French — with streamed, brutally-specific coaching after every answer
- **JD analyzer** that reads a posting like a MENA recruiter: likely rounds, red flags, CV gaps, Vision-2030 / nationalization context
- **Salary negotiation coach** that knows about lollars in Lebanon, GOSI + housing allowances in KSA, gratuity in the UAE, and EGP inflation indexing
- **Question bank**: 205 seeded questions (93 with Arabic translations) across behavioral / technical / situational / cultural / salary, filterable by industry and 20 major MENA employers
- **Salary intelligence**: 180 seeded estimate rows (15 roles × 4 countries × 3 bands) + anonymous crowdsourced reports
- **Progress tracking**: readiness score, streaks, strongest/weakest category, post-session debrief reports

## Stack

| Layer | Tech |
|---|---|
| Frontend | React 18 · TypeScript · Vite · Tailwind CSS · TanStack Query · Zustand · i18next (full RTL) · pdf.js · Web Speech API |
| Backend | FastAPI · SQLAlchemy 2.0 async · Alembic · PostgreSQL 16 |
| AI | Anthropic Claude API (`claude-sonnet-4-6` by default) — streaming + structured outputs on every call |
| Dev | Docker Compose |

## Quick start (Docker)

```bash
docker compose up --build       # no .env needed — boots in AI demo mode
```

- Frontend: http://localhost:5173
- API + docs: http://localhost:8000/docs

On first boot the backend runs `alembic upgrade head`, then seeds the question bank, job descriptions, and salary data (idempotent — it skips anything already present).

### Demo mode (no API key)

With no `ANTHROPIC_API_KEY` set (or `DEMO_MODE=true`), every AI flow — JD analysis, question generation, streamed answer coaching in English **and Arabic**, salary coaching, debrief — serves realistic canned responses from [`backend/app/ai/mock.py`](backend/app/ai/mock.py), streamed token-by-token with the same pacing as production. The whole UI is capturable for screenshots/GIFs/videos with zero key and zero cost. `GET /health` reports `"ai": "demo"` vs `"live"` so you always know which mode you're in.

Demo coaching is **canned sample content** — it adapts lightly (quotes your actual words, follows the session language) but it is not real evaluation. For real coaching:

```bash
cp .env.example .env            # put your ANTHROPIC_API_KEY in .env
docker compose up -d            # recreates the backend in live mode
```

## Running without Docker

```bash
# 1. Postgres
docker run -d -p 5432:5432 -e POSTGRES_USER=wajih -e POSTGRES_PASSWORD=wajih -e POSTGRES_DB=wajih postgres:16-alpine

# 2. Backend (Python 3.11+)
cd backend
pip install -r requirements.txt
set ANTHROPIC_API_KEY=sk-ant-...          # export on macOS/Linux
alembic upgrade head
python -m app.seed
uvicorn app.main:app --reload

# 3. Frontend (Node 18+)
cd frontend
npm install
npm run dev
```

## Environment variables

| Variable | Default | Purpose |
|---|---|---|
| `ANTHROPIC_API_KEY` | empty → **demo mode** | Claude API key; leave empty for canned-response demo mode |
| `DEMO_MODE` | `false` | Force demo mode even when a key is set |
| `ANTHROPIC_MODEL` | `claude-sonnet-4-6` | Any current Claude model ID |
| `DATABASE_URL` | `postgresql+asyncpg://wajih:wajih@localhost:5432/wajih` | Async Postgres DSN |
| `JWT_SECRET` | `dev-secret-change-me` | **Change in production** |
| `FREE_TIER_DAILY_AI_CALLS` | `20` | Per-user daily AI quota (429 beyond it) |
| `CORS_ORIGINS` | `http://localhost:5173` | Comma-separated allowed origins |
| `VITE_API_URL` (frontend) | `http://localhost:8000` | API base URL |

> The original spec referenced `claude-sonnet-4-20250514`, which is deprecated (retires June 15 2026). The app defaults to its official replacement `claude-sonnet-4-6` — override with `ANTHROPIC_MODEL` if needed.

## The five AI prompts and when each fires

All prompt builders live in [`backend/app/ai/prompts.py`](backend/app/ai/prompts.py); their output shapes are **enforced** via the Claude API's structured outputs (`output_config.format` with JSON Schema, see [`backend/app/ai/json_schemas.py`](backend/app/ai/json_schemas.py)) — no "please respond with valid JSON" hoping. Every call streams.

| # | Prompt | Fires on | Notes |
|---|---|---|---|
| 1 | **JD analyzer** | `POST /jd/analyze` (and `POST /jd/{id}/analyze` for seeded JDs) | Runs once, cached in `job_descriptions.ai_analysis` (JSONB). Uses adaptive thinking for depth. |
| 2 | **Question generator** | `POST /sessions/{id}/questions` | 4–12 questions tailored to JD + candidate. MSA Arabic when session language is `ar`; Vision 2030 question for relevant Saudi roles; always one deliberately uncomfortable question. |
| 3 | **Answer evaluator** | `POST /sessions/{id}/turns` (SSE stream) | Streams as it generates; the schema puts `score` → `coaching_note` first so the client renders the important part early. Flags "we vs I" underselling, missing quantification, robotic Gulf-corporate tone. |
| 4 | **Salary coach** | Same endpoint, when the session type is `salary_negotiation` (or the question category is `salary`) | Injects real rows from `salary_data` + per-country cultural context (lollars, GOSI, gratuity, EGP indexing). `approach_rating` maps to a score (strong 85 / adequate 65 / weak 40) for progress tracking. |
| 5 | **Session debrief** | `POST /sessions/{id}/complete` (SSE stream) | Question-by-question report, top-3 priorities, honest readiness verdict. Cached on the session; recomputes strongest/weakest categories. |

### SSE wire format (turns + debrief)

```
data: {"type":"delta","text":"...json fragment..."}
data: {"type":"complete","turn_id":"...","score":78,"feedback":{...}}
data: [DONE]
```

The frontend progressively parses the partial JSON buffer ([`frontend/src/lib/partialJson.ts`](frontend/src/lib/partialJson.ts)) so coaching renders while the model is still writing — typing indicator first, never a spinner.

## API surface

```
POST  /auth/register        POST  /auth/login         GET/PATCH /auth/me
POST  /jd/analyze           GET   /jd                 GET  /jd/{id}     POST /jd/{id}/analyze
POST  /sessions             GET   /sessions           GET  /sessions/{id}
POST  /sessions/{id}/questions
POST  /sessions/{id}/turns      (SSE)
POST  /sessions/{id}/complete   (SSE)
GET   /salary               GET   /salary/roles       POST /salary/report
GET   /progress             GET   /questions          GET  /questions/{id}
```

Interactive docs at `/docs` (OpenAPI).

## Seeding the question bank

Seed JSON lives in [`backend/app/seed_data/`](backend/app/seed_data/):

- `questions_*.json` — 205 questions: 45 behavioral, 35 situational, 60 technical, 25 cultural, 20 salary, 20 company-specific. 93 have MSA Arabic translations, 15 have French. Company-specific entries are **illustrative, community-style** questions written in each employer's interviewing style — not verbatim leaks.
- `job_descriptions.json` — 20 **synthetic** JDs in the style of major MENA employers (Aramco, STC, Majid Al Futtaim, MEA, Banque Audi, Chalhoub, Alshaya, ADNOC, du, Agility, BLOM, touch, Emirates NBD, Careem, Talabat, Almarai, SABIC, Zain, Orange Egypt, Noon).
- `salary_data.json` — 180 rows of **clearly-labeled estimates** (`source: "seed_estimate"`), monthly figures: USD for Lebanon (post-2019 reality), SAR/AED/EGP elsewhere. User submissions land as `source: "user_report"`.

`python -m app.seed` is idempotent — it skips any table that already has rows. The long-term moat is replacing the estimates with crowdsourced reports: the app prompts for anonymous salary reports and (roadmap) post-interview question contributions.

## Design decisions worth knowing

- **CV privacy**: extracted CV text is stored server-side and excerpted into prompts, but **never returned by any API response** (`UserOut` exposes only `cv_uploaded`). Terminate TLS in front of the API in production.
- **Rate limiting**: every AI endpoint consumes one unit from an atomic per-user daily counter (`ai_usage` table, upsert with `ON CONFLICT`) — 20/day default.
- **RTL**: switching to Arabic flips `dir="rtl"` on `<html>`, swaps to IBM Plex Sans Arabic, and the layout uses logical CSS properties (`ms-`/`me-`/`start`/`end`) rather than mirrored hacks. Arabic question text inside an English UI renders with `unicode-bidi: plaintext`.
- **Session state survives refresh**: the active interview (questions, answers, scores) persists in localStorage via Zustand, and rehydrates from the server on direct navigation.
- **Schema additions vs the spec**: `users.password_hash` + `users.target_companies`, `job_descriptions.ai_analysis`, `interview_sessions.question_set`/`debrief`, `interview_turns.category`, and the `ai_usage` table — each required by a feature the spec asks for.

## Roadmap (the moat features)

- Crowdsourced "they actually asked me this" question submissions after real interviews
- CV localizer (Gulf vs Lebanon vs government formats)
- Wasta-aware networking coach (referral activation + follow-up message drafting)
- Currency display preferences + salary trend charts as report volume grows
