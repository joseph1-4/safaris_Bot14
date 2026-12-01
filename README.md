# SafariBot

Tourism & Hotel Assistant Chatbot — a rule-based (weighted keyword matching)
conversational information system for tourism and hotel enquiries.

**Arusha Tourist Hotel is a fictional property invented for this project**,
not a real business. All accommodation, pricing and contact details in this
repository are invented for this individual project/showcase.

## Stack

- **Backend:** Python 3 + FastAPI (serves the frontend's HTML/CSS/JS directly)
- **Frontend:** HTML5 + CSS3 + vanilla JavaScript
- **Knowledge storage:** PostgreSQL, connected via SQLAlchemy + psycopg3
- **Testing:** `pytest`

## Project status

Phases 1-8A are done: project setup, PostgreSQL connection, the Knowledge
Base and its Phase 3B bilingual vocabulary enhancement, Intent Recognition,
the weighted Decision Engine, Phase 6 (Testing, QA and Hardening), Phase 7
(a complete public site for the fictional **Arusha Tourist Hotel** -- see
**Phase 7 status** below), and Phase 8A (controlled plural/alternate-form
normalization -- see **Phase 8A status** below). `/chat` loads the active
keyword vocabulary from PostgreSQL on every request, finds every keyword/
phrase present in the message, sums each matched intent's keyword weights,
and returns the response of whichever intent scored highest. If nothing
matched, or two or more intents are genuinely tied for the top score, it
returns the fallback response rather than guessing. See **Reliability &
limits** below for Phase 6's input validation, error handling and rate
limiting.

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

`frontend/` is a complete public site for **Arusha Tourist Hotel** -- a
**fictional property invented for this individual project**, confirmed
not to be a real business. Because of that, the page is written and
styled to read as a finished, professional hotel site (room types and
rates, a facilities list, contact details, an About section) with no
"demo"/"placeholder" labeling on the page itself -- that labeling was
removed once the fictional status was confirmed, since there's no real
organization or property being represented. No backend code changed in
this phase -- `/chat`'s contract, validation, rate limiting and error
handling are exactly as Phase 6 left them.

The invented specifics (`+255 700 000 000`, `info@arushatouristhotel.example`,
room rates, the facilities list) still use values deliberately chosen to
never collide with anything real: `.example` is an IANA-reserved domain
that can never resolve to a real mailbox, and the phone/WhatsApp numbers
follow the all-zeros placeholder convention. The 10 seeded responses in
`app/database/seed.py` state these facts directly and confidently (e.g.
asking about price gets "Our room rates are: Garden View Room from
$90/night..."). Intent codes, keywords and weights are completely
untouched, so scoring behaviour is unchanged (verified: all 101 tests
still pass, including the id-preservation and keyword-count regression
checks, and all 10 intents were live-tested through `/chat`).

If this project is ever repurposed for an actual hotel, every invented
value above (room types/rates, facilities, contact details, photos)
would need replacing with that business's real, confirmed information.

## Phase 8A status: controlled plural/alternate-form normalization

A guest shouldn't need to know the exact singular/plural form seeded in
the knowledge base -- "What attractions are nearby?" should work the same
as "What attraction is nearby?". `chatbot/preprocessing.py` now has a
second curated word map, `_PLURAL_CORRECTIONS`, applied alongside the
existing misspelling map:

- Deliberately **not** a general stemmer: every entry is a specific,
  reviewed word pair tied to an existing keyword (e.g. `"attractions" ->
  "attraction"`), so it can never merge two unrelated words together --
  the risk with a blanket "strip trailing s" rule, which would also
  corrupt an already-correct singular like `"address"` into `"addres"`.
- Covers both directions: most entries are plural-guest-word ->
  singular-keyword, but `"facility" -> "facilities"` goes the other way,
  since that keyword is itself seeded in its plural form.
- One Kiswahili entry (`"hoteli" -> "hotel"`), added because it's a
  well-known, verifiable loanword -- not a guess at Bantu plural
  morphology, which this phase deliberately didn't attempt beyond that.
- `chatbot/response_generator.py` now logs (at DEBUG level) the original
  message alongside the normalized form and matched intents on every
  request, so a future recognition gap can be diagnosed from logs instead
  of having to reproduce it first.

Intent codes, keyword weights and the scoring algorithm are completely
untouched. New test coverage: `tests/test_plural_normalization.py` (7
singular/plural/Kiswahili pairs, checked both for matching the same
intent and producing the identical final response, plus an explicit
false-positive guard using an unrelated word that happens to end in "s"),
plus new unit tests in `tests/test_preprocessing.py`. The previously
documented "attractions" limitation in
`tests/test_keyword_coverage_dataset.py` is now asserted as fixed rather
than as a known gap. All 121 tests pass (up from 101), and the fix was
verified live through both `/chat` directly and the browser widget.

## Phase 8B status: QA and deployment-readiness pass

A full QA pass (functional/language, API/security, frontend/accessibility/
performance) found a small number of genuine, reviewed gaps; two vocabulary
gaps and one frontend layout bug were fixed, each verified live before being
recorded here. Everything below is a change that was actually made and
re-verified, not a restatement of every finding from the QA pass.

- **Two vocabulary gaps closed in `app/database/seed.py`**, each mirroring
  an existing keyword's weight/intent placement rather than inventing a new
  scoring rule: `"chumba"` (Kiswahili for "room", weight 1, INT03 — mirrors
  "room") and the casual English greetings `"yo"` / `"sup"` (weight 3,
  INT01 — mirrors "hi"/"hello"). Whole-token matching means neither
  false-matches inside an unrelated word ("yoga", "soup"). Intent codes,
  existing keyword weights and response text are unchanged. Keyword count:
  98 → 101.
- **Fixed: the chat widget was visible on every page load.**
  `frontend/templates/index.html`'s `#chatWidget` div was missing the
  `hidden` class it's served with, so first-time visitors saw the widget
  overlapping the hero section until they manually closed it, even though
  `chatbot.js`'s open/close logic was already correct. One-line markup fix
  (`class="chat-widget hidden"`), confirmed live at desktop/tablet/mobile
  widths: hero renders clean on load, and opening/closing the widget still
  works via click and keyboard.
- Two further frontend findings were confirmed real but **left unfixed** as
  design/UX decisions rather than QA defaults: the brand colour `#2e8bc0`
  fails WCAG AA contrast (3.77:1) as white-on-blue text in three places
  (hero CTA, room price labels, user chat-bubble text), and `/chat`'s 422
  (too-long), 429 (rate-limited) and 500/503 (server error) responses all
  surface the same generic "couldn't reach the concierge" message in the
  widget. Both are safe (no internals leaked) but worth a deliberate
  decision before a public launch.

Test coverage added: `test_phase8b2_language_qa.py` (conversational/
mixed-language scenarios, scoring-aggregation and no-semantic-understanding
checks), `test_vocabulary_gap_closure.py` (positive + false-positive guard
for each addition above), and `test_phase8b3_api_security.py` (malformed
JSON, `/health`, no-reflected-input, SQL-injection-style input, rate-limiter
header-spoofing resistance, no CORS policy granted). All 150 tests pass (up
from 121); nothing was committed or pushed as part of this QA pass pending
review.
