# SafariBot

Tourism & Hotel Assistant Chatbot — a rule-based (weighted keyword matching)
conversational information system for tourism and hotel enquiries.

All accommodation, pricing and contact details in this repository are
**sample data for demonstration purposes only**, not real hotel offers.

## Stack

- **Backend:** Python 3 + FastAPI (serves the frontend's HTML/CSS/JS directly)
- **Frontend:** HTML5 + CSS3 + vanilla JavaScript
- **Knowledge storage:** PostgreSQL, connected via SQLAlchemy + psycopg3
- **Testing:** `pytest`

## Project status

Phases 1-7 are done: project setup, PostgreSQL connection, the Knowledge
Base and its Phase 3B bilingual vocabulary enhancement, Intent Recognition,
the weighted Decision Engine, Phase 6 (Testing, QA and Hardening), and
Phase 7 (public site skeleton for **Arusha Tourist Hotel**, branded but
still carrying placeholder room/facility/contact content -- see
**Phase 7 status** below before treating anything on the page as real).
`/chat` loads the active keyword vocabulary from PostgreSQL on every
request, finds every keyword/phrase present in the message, sums each
matched intent's keyword weights, and returns the response of whichever
intent scored highest. If nothing matched, or two or more intents are
genuinely tied for the top score, it returns the fallback response rather
than guessing. See **Reliability & limits** below for Phase 6's input
validation, error handling and rate limiting.

## Project structure

Backend and frontend are kept as separate top-level concerns so either can
be developed, tested, or eventually deployed independently:

```
SafariBot/
├── backend/
│   ├── app/
│   │   ├── main.py              FastAPI app, routes, static/template mounting
│   │   ├── config.py            MAX_MESSAGE_LENGTH / rate-limit settings (env-configurable)
│   │   ├── rate_limit.py         Per-client in-memory request limiter
│   │   └── database/
│   │       ├── connection.py    SQLAlchemy engine/session + get_db() (PostgreSQL)
│   │       ├── models.py        Intent / Keyword ORM models
│   │       ├── seed.py          The 10 intents + weighted, bilingual keywords + responses
│   │       ├── migrate_phase3b.py  Additive migration: keyword matching metadata
│   │       └── queries.py       get_all_intents() for the decision engine
│   ├── chatbot/                 Preprocessing, intent recognition, decision engine, response generation
│   ├── tests/                   pytest test suite (includes a live DB connectivity test)
│   ├── requirements.txt
│   ├── .env.example
│   ├── .env                     Real DATABASE_URL (gitignored, not committed)
│   └── pytest.ini
├── frontend/
│   ├── templates/               Chat UI (index.html)
│   └── static/                  CSS and JS for the chat UI
└── README.md
```

The backend serves the frontend's templates/static files directly (no
separate frontend build step or dev server) — `backend/app/main.py`
resolves `frontend/` by an absolute path, so it works regardless of which
directory you run `uvicorn` from.

## Database

SafariBot connects to a **PostgreSQL server you run yourself** — there is no
bundled/Dockerized database. `backend/app/database/connection.py` reads
`DATABASE_URL` from `backend/.env` (loaded via `python-dotenv`), using a
dedicated, non-superuser role rather than the Postgres admin account.

One-time setup against your own PostgreSQL server:

```sql
CREATE USER safaribot_user WITH PASSWORD '<your own password>';
CREATE DATABASE safaribot_db OWNER safaribot_user;
```

Then set `backend/.env` (copy `backend/.env.example` as a starting point):

```
DATABASE_URL=postgresql+psycopg://safaribot_user:<password>@localhost:5432/safaribot_db
```

## Knowledge base

The 10 intents (code, name, response, weighted, bilingual keywords) live
in `backend/app/database/seed.py` as plain Python data — this is the
single source of truth; the database tables are just where it's stored and
queried from. Creates the tables if needed and upserts them by intent
`code` / keyword `text` (safe to run repeatedly — it updates existing rows
in place rather than deleting and recreating them, so ids and relationships
survive a reseed):

```powershell
python -m app.database.seed
```

Keyword weights follow the spec's own worked example: intent-specific
keywords score higher (3), words shared across several intents (e.g.
"hotel", "room") score lower (1). Only a few weights were given in the
spec itself; the rest are this project's own extension of that scale.
These weights are what `chatbot/decision_engine.py`'s Phase 5 scoring now
sums per intent, so tuning a weight directly changes how messages
containing that keyword are decided.

Each keyword also carries (added in Phase 3B, additive migration in
`migrate_phase3b.py`, run once against an existing database before
reseeding with the expanded vocabulary):

- `normalized_text` / `match_type` ("token" or "phrase") — precomputed
  with the same `normalize()` used on incoming messages, so Phase 4 can
  match single words and multi-word phrases ("how much", "swimming pool")
  the same way.
- `language` ("en", "sw" or "mixed") — English, Kiswahili, or a common
  code-switched expression like "bei ya room".
- `is_active` — lets a keyword be retired without deleting its row.

## Setup

```powershell
cd C:\Projects\SafariBot\backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

Edit `.env` with your real database credentials (see **Database** above),
then run the app (from `backend/`):

```powershell
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000 in a browser.

Run tests (from `backend/`; requires the database from the **Database**
section to be reachable, since one test verifies the live connection):

```powershell
pytest
```

## Reliability & limits

Phase 6 hardened `/chat` against bad input, backend failures and abusive
traffic, without changing the 10 intents, their codes, or scoring behaviour.
All three limits below are read from `backend/.env` (defaults shown; see
`.env.example`) so they can be tuned per-deployment without a code change:

| Setting | Default | Behaviour when exceeded |
|---|---|---|
| `MAX_MESSAGE_LENGTH` | 500 chars | `422` — message too long |
| (built-in) | — | `422` — empty or whitespace-only message |
| `RATE_LIMIT_MAX_REQUESTS` / `RATE_LIMIT_WINDOW_SECONDS` | 20 per 60s, per client IP | `429` once the window's limit is hit |

The rate limiter (`app/rate_limit.py`) is a small in-memory, per-process
dict rather than a third-party package (e.g. `slowapi`) — this app runs as
a single process with no shared cache, so that's the correct scope for
what's actually deployed; it would need revisiting before running more
than one worker process.

If the database is unreachable, `/chat` returns `503` with a generic
message; any other unexpected server error returns a generic `500`.
Neither ever includes exception text, query details, or `DATABASE_URL` in
the response — verified in `tests/test_api_reliability.py` by overriding
the database dependency to fail, rather than by actually stopping
Postgres.

Test coverage added in this phase: `test_api_validation.py` (empty/
whitespace/oversized/malformed messages), `test_api_reliability.py` (DB
failure and unexpected-exception responses), `test_rate_limiting.py`
(within-limit, over-limit, and window-reset behaviour), and
`test_edge_cases.py` (very long input, numeric/symbolic-only input, a
message matching nearly every intent at once, and a basic response-time
check). Run just these with:

```powershell
pytest tests/test_api_validation.py tests/test_api_reliability.py tests/test_rate_limiting.py tests/test_edge_cases.py
```

## Phase 7 status: Arusha Tourist Hotel public site

`frontend/` is now branded for **Arusha Tourist Hotel** rather than generic
SafariBot copy, with the floating chat widget repositioned as the hotel's
AI concierge. No backend code changed in this phase -- `/chat`'s contract,
validation, rate limiting and error handling are exactly as Phase 6 left
them.

An **About** section gives the page a clear, honest introduction, but it
deliberately stays at a general, verifiable level (Arusha's location as
the northern-safari-circuit gateway) rather than asserting specific,
unconfirmed facts about the property itself (ratings, exact amenities,
room counts).

Per approval, every room/facility/contact detail that was a bracketed
`[TBC]` placeholder is now filled with **demo data** instead -- 3 sample
room types with rates, a sample facilities list, and sample phone/email/
WhatsApp/address (`+255 700 000 000`, `info@arushatouristhotel.example`,
etc. -- the `.example` domain is IANA-reserved for exactly this, so it
can never resolve to a real mailbox). None of it is asserted as the
hotel's real information: a green "Demo" tag sits next to every such
fact on the page, the top banner and footer both say the content is
demo/sample, and room photos are real stock images (not blank boxes)
each carrying an "Illustrative photo — not the actual property" label.
The 10 seeded responses in `app/database/seed.py` were updated to match
-- e.g. asking about price now gets "Demo rates: Garden View Room from
$90/night..." instead of a generic deflection -- with the same "(demo)"
labeling inline. Intent codes, keywords and weights are completely
untouched, so scoring behaviour is unchanged (verified: all 101 tests
still pass, including the id-preservation and keyword-count regression
checks, and all 10 intents were live-tested through `/chat`).

This makes the chatbot and page fully functional for demonstration, but
it is still **not** real Arusha Tourist Hotel information. Before this
can be called a finished public site, every demo value above needs
replacing with the hotel's actual confirmed:

- Room types, descriptions and rates
- Facilities list
- Contact details (phone, email, address)
- Photos, to replace the stock images
