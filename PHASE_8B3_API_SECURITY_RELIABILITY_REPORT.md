# SafariBot — Phase 8B.3 Report: API, Security and Reliability QA

**Scope:** Close the two gaps flagged in Phase 8B.1 (no automated test for malformed JSON or `/health`), and test the security-relevant behaviours the brief asks about (XSS/injection surface, rate-limiter IP handling, CORS, secrets, error disclosure). No intent codes or scoring rules changed. Database failures were simulated via dependency overrides, exactly like the existing `test_api_reliability.py` — the real dev Postgres instance was never stopped or altered.

---

## What changed on disk (carried over from your "add gaps" approval, plus this phase)

| File | Change |
|---|---|
| `backend/app/database/seed.py` | **Modified.** 3 new keywords added (approved last turn): `"chumba"` (sw, weight 1, INT03 — mirrors "room") and `"yo"`/`"sup"` (en, weight 3, INT01 — mirrors "hi"/"hello"). No existing keyword, weight, intent code, or response text changed. |
| `backend/tests/test_vocabulary_gap_closure.py` | **New.** 8 tests: positive + negative/false-positive guard for each of the 3 additions. |
| `backend/tests/test_phase8b2_language_qa.py` | **Modified.** One stale expectation fixed: `"yo, what's good"` now correctly expects `INT01` instead of fallback, since the gap it documented is now closed (same pattern as Phase 8A's "attractions" fix). |
| `backend/tests/test_phase8b3_api_security.py` | **New.** 6 tests — this phase's deliverable, detailed below. |
| `PHASE_8B3_API_SECURITY_RELIABILITY_REPORT.md` | **New.** This report. |

`git status --short` confirms this is the complete set of changes. **Nothing committed or pushed.**

## 1. API Testing

| Scenario | Before this phase | Now |
|---|---|---|
| Malformed JSON body | Live-verified in 8B.1 (422, safe error), but **no regression test** | `test_malformed_json_returns_422_without_internals` — locks in the 422 and confirms no traceback/`sqlalchemy`/`DATABASE_URL` text leaks |
| `/health` | Live-verified in 8B.1 (200, `{"status":"ok"}`), but **no regression test** | `test_health_check_returns_ok` |
| Request validation, DB failure, unexpected exception, rate limiting | Already covered (121-test baseline) | Unchanged, still passing |

`/health` remains a bare liveness probe (no DB check) — unchanged from the 8B.1 finding, not altered here since that would be a behavioural change needing its own approval, not a test-coverage gap.

## 2. Security Testing

| # | Area | What was tested | Result |
|---|---|---|---|
| 1 | XSS / injection surface via `/chat` | Sent `<script>alert(document.cookie)</script>` as the message. | **200 OK, script tag never appears in the response.** This isn't incidental — `decide()` only ever returns `FALLBACK_RESPONSE` or one of the 10 fixed intent responses (`chatbot/decision_engine.py:12-31`); the guest's raw text is **never echoed back** in any `/chat` response. There is structurally nothing for a script payload to be reflected into. Pinned down by `test_chat_response_never_reflects_raw_user_input`. |
| 2 | XSS in the frontend widget | Re-confirmed from 8B.1's code read: `chatbot.js:34` uses `textContent`, never `innerHTML`, for both the guest's own message and the bot's reply. (JS behaviour isn't something the Python test suite can assert directly — this is a code-level re-confirmation, not a new browser test.) | No change from 8B.1 finding — safe by construction. |
| 3 | SQL injection | Sent `'; DROP TABLE intents; --` as the message; counted `Intent` rows before and after. | **200 OK, exactly 10 intents before and after.** The message never reaches a raw SQL query at all — it's only ever compared in-memory after `normalize()`/`extract_keyword_matches()`; the one raw-SQL file (`migrate_phase3b.py`) has no user input in it. Pinned down by `test_sql_injection_style_message_is_handled_like_any_other_text`. |
| 4 | Rate-limiter IP handling / reverse-proxy trust | Sent 3 requests (limit set to 2) each with a different spoofed `X-Forwarded-For` header. | **Still rate-limited (429 on the 3rd).** The limiter keys on `request.client.host` only (`rate_limit.py:26`) and ignores any header — confirms it can't be bypassed by spoofing a header, and equally confirms it has no reverse-proxy awareness (documented limitation, unchanged). Pinned down by `test_rate_limiter_ignores_x_forwarded_for_header`. |
| 5 | CORS policy | Sent a cross-origin `OPTIONS` preflight with `Origin: https://evil.example`. | **No `Access-Control-Allow-Origin` header in the response** (live-verified in 8B.1 as a 405; now also a permanent regression test, `test_no_cors_headers_on_cross_origin_preflight`). Correct for this single-origin deployment. |
| 6 | Secret management | Re-confirmed: `.env` gitignored, never committed; no real secret in any source file; `.env.example`/`connection.py` only contain non-sensitive placeholder defaults. | No change from 8B.1 finding. |
| 7 | Error-message disclosure | Already covered by `test_api_reliability.py` (adversarial exception text containing `"/etc/shadow"` / `"secret token"` never appears in the 500 response). | No change — re-confirmed passing. |
| 8 | Debug logging / PII | Re-confirmed from 8B.1: `response_generator.py` logs raw guest text at `DEBUG` level, inert unless `DEBUG` logging is explicitly enabled. | No change — still a documented Low-severity note, not acted on. |

**No Critical or High findings.** Everything tested either passed cleanly or reconfirmed an already-documented, accepted limitation.

## 3. Rate Limiting — Documented Behaviour

Verified (not just asserted) in this phase and the 121-test baseline together:

- **Process-local counters** — a plain in-process `dict`/`deque` (`rate_limit.py:17`), confirmed by code read; not something a test can directly prove without a second process, so this remains a code-level fact, not a test result.
- **Restart resets** — follows directly from the above; the counters live only in process memory.
- **No shared counters across workers** — same reasoning; this app runs as a single `uvicorn` process (`requirements.txt` has no multi-worker config), so it's correct for what's actually deployed, not a bug.
- **Not bypassable, but also not proxy-aware, via `X-Forwarded-For`** — now proven by test (`test_rate_limiter_ignores_x_forwarded_for_header`), not just asserted from reading the code.

No change was made to replace this with Redis or any external service — not justified by anything found, consistent with the brief.

## 4. Regression Confirmation

```
Before Phase 8B.3: 144 passed (121 baseline + 15 Phase 8B.2 + 8 vocabulary-gap-closure)
After Phase 8B.3:  150 passed, 0 failed, 0 skipped, 3.74s
```

All prior tests still pass unchanged. The one test that needed updating (`"yo, what's good"`'s expectation) was updated for the same documented reason Phase 8A used for "attractions" — a previously-genuine limitation that a reviewed vocabulary addition fixed, not a weakened assertion.

## 5. Acceptance Criteria — Checked Against the Brief

| Criterion | Met? |
|---|---|
| All API reliability tests pass | ✅ 150/150 |
| No unresolved Critical/High security findings | ✅ none found at any severity above Low |
| No secrets or internal exception details exposed | ✅ re-confirmed by existing + new tests |
| Rate limiting behaves as documented | ✅ confirmed by new test, matches README |
| No production data modified | ✅ only the dev DB (via the existing upsert-seed pattern) and the dev `.env`-pointed Postgres instance were touched; nothing simulating a failure touched real data |

---

## Confirmation

Changes in this turn: 3 new keywords in `seed.py` (per your explicit approval), 3 new test files, 1 corrected test expectation, 1 new report. Nothing was committed or pushed. No intent codes, existing keyword weights, or response text were changed.

**Stopping here per the brief. Awaiting your review before starting Phase 8B.4.**
