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

Phase 1 (project setup) and Phase 2 (PostgreSQL connection) are done: a
runnable FastAPI app, the module skeleton, the chat UI shell, and a verified
connection to a local PostgreSQL database. Intent recognition and the
weighted decision engine are still stubbed to always return the fallback
response — that's Phase 3+ (Knowledge Base, intent scoring).

## Project structure

Backend and frontend are kept as separate top-level concerns so either can
be developed, tested, or eventually deployed independently:

```
SafariBot/
├── backend/
│   ├── app/
│   │   ├── main.py              FastAPI app, routes, static/template mounting
│   │   └── database/
│   │       └── connection.py    SQLAlchemy engine/session + get_db() (PostgreSQL)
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
