# SafariBot — Phase 8B.1 Report: Test Planning and Baseline

**Scope:** Read-only repository inspection and baseline assessment, per the Phase 8B.1 authorization. No source files, tests, database records, environment variables, or dependencies were modified while producing this report (confirmed at the end of this document).

---

## ⚠️ Scope conflict to resolve before approving later sub-phases

Section 4 ("Scope Boundaries") of the Phase 8B brief states:

> "The current demo hotel data must remain clearly labelled as demo/sample information... Real hotel room rates, contact details, facilities and photographs must not be presented as verified information until confirmed by the hotel."

This does not match the current, intentional state of the repository. Earlier in this project, after you were asked directly and confirmed **"Fictional, made up for this project"** (Arusha Tourist Hotel is not a real business), all demo/placeholder labeling was deliberately removed from the public page and chatbot responses at your explicit instruction ("remove all the demo label... zero disclosure"). This is documented in `README.md`'s own disclaimer and in the Phase 7 status section, and is visible in the current `frontend/templates/index.html` (no "(demo)"/"(sample)" tags anywhere) and in all 10 seeded responses in `backend/app/database/seed.py`.

I have **not** changed anything to reconcile this — Phase 8B.1 is read-only. But Phase 8B.4 in particular ("demo-data labels" is listed as something to verify on the live site) and the final readiness classification in Phase 8B.5 both depend on knowing which policy is actually in force. Please confirm before 8B.4: keep the current zero-disclosure state (consistent with the confirmed-fictional status), or reintroduce visible demo/sample labeling. I'll proceed on whichever you confirm.

---

## 1. Repository and Architecture Summary

Inspected directly from the working tree (`C:\Projects\SafariBot`), not assumed:

```
SafariBot/
├── README.md
├── backend/
│   ├── app/
│   │   ├── main.py                FastAPI app, routes, exception handlers (66 lines)
│   │   ├── config.py               Env-configurable limits (14 lines)
│   │   ├── rate_limit.py           In-memory per-IP limiter (41 lines)
│   │   └── database/
│   │       ├── connection.py       Engine/session/get_db() (25 lines)
│   │       ├── models.py           Intent / Keyword ORM models (43 lines)
│   │       ├── seed.py             10 intents, 98 keywords, upsert seeding (243 lines)
│   │       ├── migrate_phase3b.py  Additive column migration (86 lines)
│   │       └── queries.py          get_all_intents / get_active_keyword_entries (26 lines)
│   ├── chatbot/
│   │   ├── preprocessing.py        normalize(): lowercasing, hyphen fusion, spelling + plural correction (93 lines)
│   │   ├── intent_recognition.py   extract_keyword_matches(): token-subsequence matching (62 lines)
│   │   ├── decision_engine.py      decide(): weighted scoring + tie→fallback (32 lines)
│   │   └── response_generator.py   Orchestration + DEBUG logging (26 lines)
│   ├── tests/ (14 files, 121 tests — see Section 3)
│   ├── requirements.txt, pytest.ini, .env, .env.example
├── frontend/
│   ├── templates/index.html        132 lines — navbar/hero/about/rooms/chat widget/footer
│   └── static/
│       ├── css/style.css           473 lines
│       └── js/chatbot.js           92 lines — fetch-based /chat integration
```

**Architecture is a straight pipeline**, confirmed by reading the actual call chain in `main.py` → `chatbot/response_generator.py`:

`POST /chat` → `get_active_keyword_entries(db)` (loads *all* active keywords fresh from PostgreSQL on every request, no caching) → `normalize(message)` → `extract_keyword_matches()` (whole-token/phrase matching, never raw substring) → `decide()` (sum weights per intent, highest wins, tie or no-match → fallback) → JSON `{"response": "..."}`.

The design deliberately keeps `chatbot/` free of any direct database import — `app/database/queries.py` is the only place that converts ORM rows into the `KeywordEntry` dataclass the chatbot package consumes. This separation is intact and wasn't violated anywhere I checked.

**10 intents / 98 keywords**, verified by reading `seed.py` directly (not taken from README): INT01 Greeting (10 kw), INT02 Accommodation (10), INT03 Pricing (14), INT04 Reservation (8), INT05 Destinations (9), INT06 Facilities (10), INT07 Transport (9), INT08 Payment (10), INT09 Contact (9), INT10 Goodbye (9). All 10 intents have both English and Kiswahili keyword coverage; 3 keywords are tagged `"mixed"` (code-switched: "bei ya room", "book nafasi", "lipa kwa card").

## 2. Git Status and Current Commit

```
Branch:          master (up to date with origin/master)
Working tree:    clean — nothing to commit
HEAD:            c245335b94e46098f6a22abf0541303261cbd57f
```

Last 5 commits:

| Hash | Message |
|---|---|
| `c245335` | feat(phase-8a): controlled plural/alternate-form normalization |
| `6ee0a30` | feat(phase-7): polish site with no demo labels (confirmed fictional hotel) |
| `4c8e263` | feat(phase-7): fill placeholders with clearly-labeled demo data |
| `27b3080` | feat(phase-7): rebrand the 10 seeded intent responses for Arusha Tourist Hotel |
| `097c106` | feat(phase-7): add About section, use labeled stock photos for rooms |

The commit hashes quoted in your brief for intent scoring (`22182af`), API reliability (`37a7304`) and the initial public website (`73b8085`) all match actual commits in this history. The Phase 8A commit you asked to be verified is **`c245335`**, confirmed above as current `HEAD`.

## 3. Existing Test Baseline

Executed directly: `cd backend && .venv\Scripts\python.exe -m pytest -v`.

| Metric | Result |
|---|---|
| Collected | 121 |
| Passed | **121** |
| Failed | 0 |
| Skipped | 0 |
| Duration | 10.99s |
| Warnings | 58 — all `DeprecationWarning` from Starlette/FastAPI's own internals (`asyncio.iscoroutinefunction`), none from project code |
| Matches historical baseline (121)? | **Yes, exactly** |

Test files and what each actually covers (from reading them, not inferred from filenames):

| File | Covers |
|---|---|
| `test_api_validation.py` | Valid message, empty/whitespace/missing/wrong-type message, at-limit and over-limit length, no internals leaked on a validation error |
| `test_api_reliability.py` | DB-unavailable → 503 generic message; unhandled exception → 500 generic message (via dependency override, not a real outage); recovery after |
| `test_rate_limiting.py` | Within-limit success, over-limit 429, window-reset behaviour |
| `test_edge_cases.py` | Long-but-valid input, numeric-only, symbolic-only, a message hitting 9/10 intents resolving decisively, a response-time sanity check (<2s, in-process) |
| `test_db_connection.py` | Live Postgres connectivity |
| `test_decision_engine.py` | Fallback on no match, correct response selection, weight summation, highest-not-first-seen, fallback on genuine tie |
| `test_decision_scoring.py` | 17 parametrized real guest messages → expected intent or `None` (fallback), through the full normalize→match→decide pipeline |
| `test_intents.py` | Unit-level keyword/phrase extraction, including the "see you"-inside-"see your" false-positive guard |
| `test_keyword_coverage_dataset.py` | 38 parametrized messages (English, Kiswahili, mixed, misspellings, multi-intent, negatives) asserting exact matched-intent sets |
| `test_knowledge_base.py` | All 10 intents seeded, pricing keyword weights, idempotent reseeding, ID/relationship preservation across reseed, no duplicate rows, Phase 3B metadata populated |
| `test_migrate_phase3b.py` | Column addition, idempotency, backfill correctness |
| `test_plural_normalization.py` | Phase 8A's 7 singular/plural pairs (match + identical response), 1 Kiswahili loanword, 1 false-positive guard |
| `test_preprocessing.py` | Unit tests for `normalize()`: case/whitespace, hyphen fusion, misspellings, plural correction both directions, Kiswahili loanword |
| `conftest.py` | Shared `client` fixture, autouse rate-limiter reset between tests |

No test was skipped, mocked-away, or deleted to make this baseline pass — this is the suite as currently written, run as-is.

## 4. Functional QA Matrix

Two kinds of rows below: **Existing** (already in the 121-test suite, confirmed passing above — cites the real test) and **Proposed** (new scenarios for Phase 8B.2 authorization, not yet executed — I am not claiming these pass).

| # | Input | Expected | Reason | Status |
|---|---|---|---|---|
| 1 | "Hello" | INT01 | Direct English greeting keyword | Existing — `test_keyword_coverage_dataset.py` |
| 2 | "Habari" | INT01 | Direct Kiswahili greeting keyword | Existing — same file |
| 3 | "Good morning, how are you?" | INT01 | Multi-word phrase keyword ("good morning") | Existing — same file |
| 4 | "Bei ya room ni kiasi gani?" | INT03 | Mixed-language phrase keyword | Existing — same file |
| 5 | "I need accomodation for two nights" | INT02 | Misspelling corrected by `normalize()` | Existing — same file |
| 6 | "What attractions are nearby?" | INT05 | Plural corrected to seeded singular "attraction" | Existing — `test_plural_normalization.py` |
| 7 | "Do you have facilities for meetings?" | INT06 | Reverse-direction correction (singular guest word → seeded plural keyword) | Existing — same file |
| 8 | "How much is a swimming pool?" | INT03 + INT06 both match; INT03 or INT06 wins on weight (not a tie) | Multi-intent message, decisive winner | Existing — `test_keyword_coverage_dataset.py` + `test_decision_scoring.py` |
| 9 | "Hoteli ina huduma gani?" | Fallback (genuine 1–1 tie: "hoteli"→"hotel" weight 1 for INT02 vs "huduma" weight 1 for INT06) | Tests the tie→fallback rule, not a bug | Existing — live-verified this session (see your "test kiswahili and plural fixes" request, above) |
| 10 | "The weather is nice today" | Fallback | No KB vocabulary at all | Existing — `test_keyword_coverage_dataset.py` |
| 11 | "I will see your friend tomorrow" | Fallback | False-positive guard: "see you" must not match inside "see your" | Existing — same file |
| 12 | "yo, what's good" | Fallback (no keyword overlap) | Casual English slang greeting with none of the seeded greeting words | **Proposed** — documents a real coverage gap; casual slang isn't in the greeting vocabulary |
| 13 | "sawa, asante kwa msaada" | Likely fallback or weak INT10 match only on "asante" | Casual Kiswahili ("ok, thanks for the help") — "sawa" and "msaada" aren't seeded | **Proposed** — same kind of gap, Kiswahili side |
| 14 | "Can I get a discount on the room rate?" | INT03 (via "room"/"rate") | Natural guest phrasing, no exact seeded phrase but individual keywords present | **Proposed** |
| 15 | "Is breakfast included in the suite price?" | INT03 (via "price") — "breakfast"/"suite" aren't keywords | Tests whether a real guest question partially outside the vocabulary still resolves on the part that is seeded | **Proposed** |
| 16 | "Mko na gym na pool?" | INT06 (via "gym"; "pool" alone isn't seeded, only "swimming pool" as a phrase) | Natural code-switched guest phrasing | **Proposed** |
| 17 | "Nataka kulipa kwa mpesa, inawezekana?" | INT08 (via "lipa"/"mpesa") | Natural Kiswahili payment question, conversational framing | **Proposed** |

Rows 12–17 are genuinely new scenarios, picked because they're realistic guest phrasing that nothing in the current 121 tests exercises — not because I expect them to fail. Running and recording their actual results is 8B.2 work, not this report.

## 5. API Reliability Matrix

All rows below reflect the **actual implementation**, either from the passing test suite or from a live, read-only request I just sent to the running dev server (`GET /health`, a deliberately truncated JSON body, and a cross-origin `OPTIONS` preflight — no state changed).

| Scenario | Expected / Actual status | Response shape | Verified by |
|---|---|---|---|
| Empty message | 422 | Pydantic validation error | `test_api_validation.py::test_empty_message_is_rejected` |
| Whitespace-only message | 422 | Pydantic validation error | same file, `test_whitespace_only_message_is_rejected` |
| Missing `message` field | 422 | Pydantic validation error | same file, `test_missing_message_field_is_rejected` |
| Wrong type (`message: 12345`) | 422 | Pydantic validation error | same file, `test_wrong_type_message_is_rejected` |
| Oversized message (>500 chars) | 422 | Pydantic validation error | same file, `test_message_over_the_length_limit_is_rejected` |
| **Malformed JSON body** | 422 | `{"detail":[{"type":"json_invalid",...}]}` | **Live-verified just now** (not in the automated suite — gap, see Section 9) |
| DB connection failure | 503 | `{"detail": "SafariBot's knowledge base is temporarily unavailable..."}`, no exception text | `test_api_reliability.py::test_database_unavailable_returns_503_without_internals` |
| Unexpected internal exception | 500 | `{"detail": "Something went wrong. Please try again."}`, no exception text | same file, `test_unexpected_exception_returns_generic_500_without_internals` |
| Rate limit exceeded | 429 | `{"detail": "Too many requests. Please slow down and try again shortly."}` | `test_rate_limiting.py::test_requests_past_the_limit_get_429` |
| Rate limit window reset | 200 again after window elapses | — | same file, `test_limit_resets_once_the_window_has_elapsed` |
| **Health check** | 200 | `{"status":"ok"}` | **Live-verified just now** — `GET /health` exists (`app/main.py:57-59`) but has **no automated test**, and it's a bare liveness probe (doesn't check DB connectivity), not a readiness check |

## 6. Security Assessment

Code-level review only, as scoped — **not** a penetration test.

| Area | Finding | Classification |
|---|---|---|
| SQL injection | All queries go through SQLAlchemy's ORM (`session.query(...).filter_by(...)`); the one raw-SQL usage (`migrate_phase3b.py`) uses static `text()` strings with no user input interpolated. No string-built SQL anywhere. | **Informational** — no vulnerability found |
| XSS in chat rendering | `frontend/static/js/chatbot.js:34` uses `bubbleDiv.textContent = text` for both the guest's own message and the bot's reply — never `innerHTML` for user- or backend-derived text. The only `innerHTML` use (line 29-30) is a hardcoded icon string chosen from a fixed `sender` value ("user"/"bot"), not from message content. | **Informational** — no vulnerability found |
| Input validation | Message length capped at 500 chars and blank-rejected via Pydantic (`main.py:25-33`). However, **the request body itself has no independent size limit** — Starlette/FastAPI reads and JSON-parses the full body before Pydantic's `max_length` check ever runs, so an attacker could send a very large request body and consume parsing resources before the 500-char limit rejects it. | **Low** — not exploitable for data exfiltration or injection, but a resource-consumption vector worth a body-size limit if this is ever exposed beyond a controlled demo |
| Rate limiting | In-memory, per-process, keyed on `request.client.host` directly (`rate_limit.py:26`) — no `X-Forwarded-For` trust, so it cannot be bypassed by spoofing that header, but it also means **every client behind the same reverse proxy/NAT would share one bucket** if ever deployed that way, and the counters reset on every restart. Already documented as a known limitation in the README. | **Low** (documented, by design for current single-process deployment) |
| Reverse-proxy header handling | None configured (no `--proxy-headers`, no trusted-host middleware). Consistent with the rate-limiting note above — this app assumes it is reached directly, not through a proxy that rewrites the client IP. | **Informational** — fine for current deployment, must be revisited before any reverse-proxy deployment |
| CORS | No `CORSMiddleware` is registered. Live-verified: an `OPTIONS` preflight from a cross-origin page gets `405 Method Not Allowed` with no `Access-Control-Allow-Origin` header — browsers will block any cross-origin `fetch` to `/chat`. Correct default for a single-origin app (frontend and API are served from the same FastAPI process) but would need explicit configuration if a separate frontend origin is ever introduced. | **Informational** |
| Secret management | `DATABASE_URL` loads from `backend/.env` via `python-dotenv`; `.env` is gitignored and confirmed never committed (`git log --all -- backend/.env` returns nothing). `connection.py:10-12` has a hardcoded **fallback default** (`postgresql+psycopg://postgres:postgres@localhost:5432/safaribot`) used only if the env var is entirely unset — not a real/leaked credential, but it means a missing `.env` fails silently into a guessable local default rather than erroring loudly. | **Low** |
| Error disclosure | Both custom exception handlers (`main.py:36-49`) return fixed, generic messages — confirmed by test (`test_api_reliability.py`) that exception text, stack traces, and `DATABASE_URL` never appear in a response even when the underlying error message contains obviously sensitive text (the test deliberately raises an exception containing `"/etc/shadow"` and `"secret token"` to prove this). | **Informational** — no vulnerability found |
| Debug logging / PII | `chatbot/response_generator.py:18-24` logs the guest's **raw, unredacted message** at `DEBUG` level on every request (added in Phase 8A for diagnosing recognition gaps). If a guest types a phone number, email, or other personal detail, and `DEBUG` logging is ever enabled in a real deployment, that text lands in server logs. Currently inert by default (uvicorn's default level is `INFO`, so these lines don't emit unless explicitly configured). | **Low** — no exposure today, but worth a documented log-retention/PII note before anyone turns on `DEBUG` outside local development |
| Production debug settings | No `debug=True` anywhere; FastAPI's own interactive docs (`/docs`, `/redoc`) are enabled by default (framework default, not explicitly disabled) and expose the `ChatMessage` schema and route list — not sensitive here, but worth a conscious decision (keep or disable) before any public deployment. | **Informational** |

**No Critical or High findings.** The most concrete, actionable item is the unlimited request-body size (Low) — everything else is either already mitigated, already documented as a known limitation, or purely a "decide deliberately before a different kind of deployment" note.

## 7. Frontend Assessment

Inspected `frontend/templates/index.html`, `frontend/static/css/style.css`, `frontend/static/js/chatbot.js` directly.

| Area | Finding |
|---|---|
| Responsive layout | One media query (`style.css:452-472`, `max-width: 700px`) adjusts the navbar, hero heading size, and chat widget width/position for mobile. Room cards use `grid-template-columns: repeat(auto-fit, minmax(260px, 1fr))` (`style.css:212`), which reflows naturally without an explicit breakpoint. Not yet verified in an actual mobile/tablet viewport in this sub-phase — that's 8B.4 scope. |
| Navigation | Anchor links to `#home`/`#about`/`#rooms`/`#facilities`/`#contact` — `#facilities` and `#contact` are `<div>` ids inside the shared footer block (`index.html:117`, `121`), not separate sections; this works but means both nav links scroll to the same footer area. Not a bug, just worth knowing when checking nav behaviour in 8B.4. |
| Chat widget open/close | `openChatBtn`, `heroChatBtn` both open it; `closeChatBtn` closes it; toggled via a `.hidden` class with an opacity/transform transition (`style.css:281-285`). Opening also focuses the input (`chatbot.js:12`). |
| Message rendering | Confirmed safe — see Section 6 (uses `textContent`, not `innerHTML`, for all message text). |
| API integration | `fetchBotReply()` (`chatbot.js:49-60`) posts JSON to `/chat` and reads `data.response`; a non-2xx status throws, caught by `sendUserMessage()`'s `try/catch` (`chatbot.js:72-81`), which replaces the typing indicator with a generic "couldn't reach the concierge" message rather than surfacing a raw error. |
| Loading indicator | `addTypingIndicator()` (`chatbot.js:43-47`) shows a "..." bubble, removed once the real reply or the error message arrives. |
| Enter-key / Send-button | Both wired (`chatbot.js:84-90`); Enter calls `preventDefault()` first, so it won't submit a surrounding form if one is ever added. Send button is disabled while a request is in flight (`chatbot.js:69`, re-enabled in the `finally` block), preventing duplicate rapid-fire sends. |
| Language consistency | Page chrome (`lang="en"` on `<html>`) is English throughout; the bot itself replies in whichever language's keywords matched (confirmed live-verified Kiswahili replies this session). Inline-rendered Kiswahili bot replies have no `lang="sw"` marking — a screen reader would read them with English pronunciation rules. Minor, deferred to 8B.4's accessibility pass. |
| Placeholder/demo-data disclosures | **See the scope-conflict callout above** — there are currently none, by explicit prior instruction, which conflicts with this brief's stated constraint. |

## 8. Performance Assessment

No arbitrary thresholds are proposed here, per the instruction — just what's measurable and how.

| Aspect | Current state | How to measure (for 8B.4, not done yet) |
|---|---|---|
| API response time | One existing sanity check (`test_edge_cases.py::test_chat_responds_quickly`, asserts <2s) runs **in-process** against FastAPI's `TestClient`, not over a real HTTP connection — it mainly catches an accidental infinite loop or pathological regression, not real network/latency behaviour. | A handful of real HTTP requests via `curl -w "%{time_total}"` or `httpx` against the running `uvicorn` server, for a representative single-intent and multi-intent message. |
| Database query performance | `get_active_keyword_entries()` (`queries.py`) re-fetches **all** intents and keywords, with a `joinedload`, on every single `/chat` call — no caching layer. At the current scale (10 intents, 98 keywords) this is a trivial query; it has not been measured, and doesn't need to be re-architected without evidence it's a problem at this scale. | `EXPLAIN ANALYZE` on the generated query, or simple wall-clock timing around `get_active_keyword_entries(db)` in isolation. |
| Frontend loading performance | Page pulls two external resources at load time: Google Fonts and a Font Awesome CDN (`index.html:7-10`), plus one Unsplash hero background image (`style.css:114`) and three Unsplash room photos (`index.html:67,77,87`) — all external network dependencies with no fallback if any of them are slow or unreachable. | A Lighthouse/PageSpeed pass in 8B.4, with the actual measured timings, not a guessed score. |
| Concurrent requests | No concurrency test exists. The in-memory rate limiter (`rate_limit.py`) is a plain `dict`/`deque`, not thread-safe against true concurrent writers, though FastAPI's default sync-def route handling via `uvicorn` limits how much genuine parallelism occurs in this single-process setup. | A small concurrent-request script (e.g. `asyncio.gather` over several `httpx.AsyncClient` calls) in 8B.3/8B.4, observing whether responses and rate-limit counts stay consistent. |
| Memory/resource concerns | Nothing observed that allocates unboundedly per-request; the per-IP rate-limit dict (`_request_log`) grows one entry per distinct client IP ever seen and is never pruned of inactive IPs (only their timestamp *deques* get trimmed) — a very slow, unbounded memory growth if the app ran for a very long time with many distinct IPs. Not a concern at demo scale. | Not worth instrumenting at current scale; worth a one-line note if this ever runs long-lived in production. |

## 9. Identified Bugs and Known Limitations

No functional bugs were found. Everything below is either an already-documented limitation or a newly observed gap in test/operational coverage — none of it is a regression, and none of it was "fixed" in this read-only phase.

| # | Item | Classification | Already known? |
|---|---|---|---|
| 1 | Demo-data disclosure policy conflicts with this brief's stated constraint (see callout at top) | **Medium** (process risk, not a code defect) — needs your decision before 8B.4 | New — surfaced by this report |
| 2 | No automated test for malformed JSON body (framework handles it safely — live-verified 422 — but behaviour isn't locked in by a regression test) | Low | New |
| 3 | No automated test for `/health` | Low | New |
| 4 | `/health` is a bare liveness check, not a readiness check (doesn't verify DB connectivity) | Informational | New |
| 5 | Request body size has no independent limit before Pydantic's length check runs (Section 6) | Low | New |
| 6 | Rate limiter is process-local, resets on restart, no multi-worker coordination | Low | Already documented in README |
| 7 | Rate limiter keys on `request.client.host` with no reverse-proxy awareness | Low | Already documented in README (as a rate-limiting note); reverse-proxy angle is newly made explicit here |
| 8 | DEBUG-level logging includes guests' raw, unredacted message text | Low | New (introduced in Phase 8A, not previously flagged) |
| 9 | `get_active_keyword_entries()` reloads the entire KB from Postgres on every request, no caching | Informational | New |
| 10 | Dynamically-inserted Kiswahili bot replies have no `lang="sw"` marking for assistive tech | Informational | New |
| 11 | `#facilities` and `#contact` nav links both scroll to the same shared footer block | Informational | New |
| 12 | Casual/slang phrasing (English or Kiswahili) outside the seeded vocabulary correctly falls back rather than misfiring, but represents a coverage gap worth tracking (QA matrix rows 12-13) | Informational | New |

## 10. Prioritized Recommendations

1. **Resolve the demo-disclosure policy conflict (Item 1)** before any 8B.4 frontend work — this determines what "correct" even means for that sub-phase's acceptance criteria.
2. Add the two missing regression tests (Items 2, 3) in 8B.3 — cheap, closes a real gap, and matches this brief's own acceptance criteria ("every normalization rule... include a positive test... and a documented reason" — the same spirit applies to API behaviour that's already correct but unlocked by a test).
3. Consider a request body size cap (Item 5) if this is ever exposed outside a controlled demo environment — not urgent at current deployment scope.
4. Decide, deliberately, whether DEBUG logging should ever be enabled outside local development, and if so, whether guest message text needs truncation/redaction first (Item 8).
5. Items 6, 7, 9, 10, 11 are fine to leave as documented limitations rather than fixes — none of them block a controlled demo.
6. Item 12 (casual/slang phrasing) is worth deciding on explicitly: either accept it as a documented limitation (consistent with "don't replace curated correction with unrestricted stemming") or propose a small, reviewed vocabulary addition — not a change to the matching algorithm itself.

## 11. Proposed Plan for Phase 8B.2 Onward

Unchanged from your brief — I'm not proposing to alter the phase structure, only confirming what each sub-phase will concretely consume from this report:

- **8B.2 (Functional & Language QA):** Execute the "Proposed" rows in Section 4's matrix (and any others you want added) against the real DB-backed pipeline, the same way `test_plural_normalization.py` and `test_decision_scoring.py` already do. Any genuine gap found gets a positive + negative test pair and a documented reason, per your acceptance criteria — no scoring/weight changes.
- **8B.3 (API, Security & Reliability QA):** Add the two missing tests from Section 9 (Items 2, 3); formally document the rate-limiter/reverse-proxy limitations already identified in Section 6 rather than re-architecting them; decide on the request-body-size and DEBUG-logging items.
- **8B.4 (Frontend, Accessibility & Performance QA):** Blocked on the Section-0 policy decision. Otherwise: real desktop/tablet/mobile viewport checks, the `lang="sw"` accessibility note, an actual Lighthouse/contrast pass, and real (not in-process) response-time measurements per Section 8.
- **8B.5 (Final Regression & Report):** Re-run the full suite, compare against this report's 121-test baseline, update the README only for whatever actually changed, and assign the readiness classification.

---

## Confirmation

**No files, database records, environment variables, or dependencies were modified during Phase 8B.1.** The only filesystem change is this report itself (`PHASE_8B1_QA_BASELINE_REPORT.md`, newly created), which is the explicit deliverable this sub-phase was asked to produce. `git status` was clean before this report was written and the working tree's tracked files are unchanged.

**Stopping here per the brief. Awaiting your review and explicit approval before starting Phase 8B.2.**
