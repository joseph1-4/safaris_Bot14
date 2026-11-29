# SafariBot

Tourism & Hotel Assistant Chatbot — a rule-based (weighted keyword matching)
conversational information system for tourism and hotel enquiries.

All accommodation, pricing and contact details in this repository are
**sample data for demonstration purposes only**, not real hotel offers.

## Stack

- **Backend:** Python 3 + FastAPI
- **Frontend:** HTML5 + CSS3 + vanilla JavaScript
- **Knowledge storage:** PostgreSQL (schema added in Phase 2)
- **Testing:** `pytest`

## Project status

Phase 1 (project setup) only: a runnable FastAPI app, the module skeleton,
and the chat UI shell. Intent recognition and the weighted decision engine
are stubbed to always return the fallback response until Phase 2–5 land.

## Setup

```powershell
cd C:\Projects\SafariBot
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

Start a local PostgreSQL instance (used from Phase 2 onward):

```powershell
docker compose up -d
```

Run the app:

```powershell
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000 in a browser.

Run tests:

```powershell
pytest
```

## Project structure

```
SafariBot/
├── app/
│   ├── main.py              FastAPI app and routes
│   └── database/
│       └── connection.py    SQLAlchemy engine/session (PostgreSQL)
├── chatbot/                 Preprocessing, intent recognition, decision engine, response generation
├── templates/               Chat UI (index.html)
├── static/                  CSS and JS for the chat UI
├── tests/                   pytest test suite
├── requirements.txt
└── docker-compose.yml        Local PostgreSQL for development
```
