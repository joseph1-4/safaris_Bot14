# SafariBot

Tourism & Hotel Assistant Chatbot — a rule-based (weighted keyword matching)
conversational information system for tourism and hotel enquiries.

All accommodation, pricing and contact details in this repository are
**sample data for demonstration purposes only**, not real hotel offers.

## Stack

- **Backend:** Python 3 + FastAPI (serves the frontend's HTML/CSS/JS directly)
- **Frontend:** HTML5 + CSS3 + vanilla JavaScript
- **Knowledge storage:** PostgreSQL (schema added in Phase 2)
- **Testing:** `pytest`

## Project status

Phase 1 (project setup) only: a runnable FastAPI app, the module skeleton,
and the chat UI shell. Intent recognition and the weighted decision engine
are stubbed to always return the fallback response until Phase 2–5 land.

## Project structure

Backend and frontend are kept as separate top-level concerns so either can
be developed, tested, or eventually deployed independently:

```
SafariBot/
├── backend/
│   ├── app/
│   │   ├── main.py              FastAPI app, routes, static/template mounting
│   │   └── database/
│   │       └── connection.py    SQLAlchemy engine/session (PostgreSQL)
│   ├── chatbot/                 Preprocessing, intent recognition, decision engine, response generation
│   ├── tests/                   pytest test suite
│   ├── requirements.txt
│   ├── .env.example
│   └── pytest.ini
├── frontend/
│   ├── templates/               Chat UI (index.html)
│   └── static/                  CSS and JS for the chat UI
├── docker-compose.yml           Local PostgreSQL for development
└── README.md
```

The backend serves the frontend's templates/static files directly (no
separate frontend build step or dev server) — `backend/app/main.py`
resolves `frontend/` by an absolute path, so it works regardless of which
directory you run `uvicorn` from.

## Setup

```powershell
cd C:\Projects\SafariBot\backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

Start a local PostgreSQL instance (used from Phase 2 onward):

```powershell
cd C:\Projects\SafariBot
docker compose up -d
```

Run the app (from `backend/`):

```powershell
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000 in a browser.

Run tests (from `backend/`):

```powershell
pytest
```
