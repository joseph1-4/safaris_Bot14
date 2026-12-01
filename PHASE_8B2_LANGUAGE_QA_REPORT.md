# SafariBot — Phase 8B.2 Report: Functional and Language QA

**Scope:** Verify the chatbot recognition pipeline (all 10 intents, English/Kiswahili/mixed, scoring behaviour, false positives) with new guest-phrasing scenarios, on top of the 121-test baseline confirmed in Phase 8B.1. **No intent codes, keyword weights, response text, or scoring rules were changed.** Two new files were added (listed below); nothing existing was modified.

---

## What changed on disk

| File | Change |
|---|---|
| `backend/tests/test_phase8b2_language_qa.py` | **New.** 15 new regression tests (12 parametrized scenarios + 3 standalone: repeated-token, weight-aggregation, keyword-matching-has-no-semantics). |
| `PHASE_8B2_LANGUAGE_QA_REPORT.md` | **New.** This report. |

`git status --short` confirms these are the only two changes — nothing in `app/`, `chatbot/`, `frontend/`, or any existing test file was touched. **Not committed or pushed**, per your standing instruction to wait for review and authorization.

## 1. Required Coverage — Executed

Every scenario below was sent to the live `/chat` endpoint first (read-only, no state changes beyond the rate-limit counters resetting on their own) to get the *actual* result before it was written into the permanent test file — nothing here is a predicted or assumed pass.

| # | Input | Language | Result | Why |
|---|---|---|---|---|
| 1 | "yo, what's good" | English, casual | **Fallback** | No seeded greeting word present — documents a real coverage gap, not a bug |
| 2 | "sawa, asante kwa msaada" | Kiswahili, casual | INT10 (Goodbye) | "asante"(2) is the only seeded word; decisive |
| 3 | "Can I get a discount on the room rate?" | English, natural | INT03 (Pricing) | room(1)+rate(2)=3, decisive |
| 4 | "Is breakfast included in the suite price?" | English, natural | INT03 | price(3) alone, decisive — "breakfast"/"suite" aren't keywords |
| 5 | "Mko na gym na pool?" | Kiswahili/English mixed | INT06 (Facilities) | gym(2) matches; "pool" alone isn't seeded (only the phrase "swimming pool" is) |
| 6 | "Nataka kulipa kwa mpesa, inawezekana?" | Kiswahili, natural | INT08 (Payment) | lipa(2)+mpesa(3)=5, decisive |
| 7 | "Could you tell me where I could go sightseeing around here?" | English, natural | INT05 (Destinations) | sightseeing(2), decisive |
| 8 | "Nina haja ya gari kunipeleka uwanja wa ndege" | Kiswahili, natural | INT07 (Transport) | gari(1)+uwanja wa ndege(3)=4, decisive |
| 9 | "Hujambo, naweza kupata chumba?" | Kiswahili, natural | INT01 (Greeting) | Only "hujambo"(3) is seeded — "chumba" (room) is not, so a Kiswahili room question that opens with a greeting resolves to the greeting. **Real vocabulary gap**, see Section 4 |
| 10 | "Can I get your number, I want to visit?" | English | **Fallback** | number(1) vs visit(1) — a second, independent genuine tie, proving the tie→fallback rule isn't a one-off tied to the earlier Kiswahili example |
| 11 | "I want to make a bokking for next week" | English, misspelled | INT04 (Reservation) | "bokking"→"booking"(3), confirms the existing spelling-correction end-to-end, not just at the unit level |
| 12 | "Looking for acommodation near the airport" | English, misspelled + multi-intent | INT07 (Transport) | "acommodation"→"accommodation"(2) vs airport(3) — misspelling correction and multi-intent resolution both correct together |

**All 12 matched their predicted result exactly.** Nothing here required a fix — gaps found (rows 1, 9) are documented, not patched, consistent with "don't change scoring/vocabulary without approval."

## 2. Scoring Verification — Executed

| Check | Input(s) | Result | Confirms |
|---|---|---|---|
| Repeated-token behaviour | "price" vs "price price price price" | **Identical response** (both INT03) | `extract_keyword_matches()` checks keyword *presence*, not occurrence count — repeating a keyword never inflates its contribution. This is the actual scoring specification, now pinned down by a test rather than left implicit. |
| Weight aggregation | "price room rate" | INT03 (price 3 + room 1 + rate 2 = 6) | Summation across distinct keywords of the same intent works as designed |
| Winner selection (already covered in baseline) | — | — | Re-confirmed via the 121-test baseline re-run (Section 3), not re-derived here |
| Tie → fallback (already covered, extended) | "Can I get your number, I want to visit?" | Fallback | A second, independent tie pair — the rule generalizes, it isn't special-cased to one example |
| No-match → fallback (already covered, extended) | "yo, what's good" | Fallback | Confirms casual phrasing with truly zero vocabulary overlap still falls back cleanly |
| Multi-intent messages don't produce unsupported conclusions | Rows 5, 6, 8, 12 above | Each resolved to one decisive, correct-per-design intent | No case produced a nonsensical or unstable answer |

## 3. False-Positive Testing

The brief specifically asked for "negative examples that contain keywords associated with unrelated intents." Two were run and are now pinned down as permanent tests:

| Input | Result | Assessment |
|---|---|---|
| "I watched a movie about a hotel that had a huge fire" | INT02 (Accommodation) — confident, specific room-category answer | **Not a bug — an inherent, accepted limitation of pure keyword-weighted matching.** The guest isn't asking about accommodation at all, but "hotel" is the only keyword present, so it wins by default. Fixing this would require semantic/contextual understanding (NLP), which Phase 8B's own scope boundaries explicitly exclude ("no AI/LLM-based response generation"). |
| "My taxi driver recommended this hotel" | INT07 (Transport) — "taxi"(3) outscores "hotel"(1) | Same limitation, different outcome; still not a bug — the design has no notion of what the sentence is actually *about*. |

No **unexpected** false positive was found — meaning nothing matched a keyword it shouldn't have, or scored incorrectly given the weights. What these two cases demonstrate is the ceiling of what keyword-weighted matching can do by design, which is a fact worth having on record for the final readiness classification (Phase 8B.5), not a defect to chase in this phase.

This is also why the earlier "false-positive guard" test from Phase 8A/4 (`"I will see your friend tomorrow"` not matching "see you") is a *different and more serious* category — that one would have been a genuine substring-matching bug, not an inherent limitation, which is exactly why it was fixed back then and why it's re-confirmed every run as part of the 121-test baseline.

## 4. New Vocabulary Gaps Found (not acted on — flagging for your decision)

Two real gaps surfaced by this round of testing, beyond the ones already listed in the 8B.1 report:

1. **"chumba"** (Kiswahili for "room") is not a seeded keyword anywhere. A guest asking about a room entirely in Kiswahili, or opening with a greeting before asking in Kiswahili (row 9 above), gets a greeting-only or fallback answer instead of an accommodation/pricing answer.
2. Casual English openers ("yo", "what's good", "sup") have no seeded equivalent, so a casual guest greeting falls back instead of getting the INT01 welcome message.

I have **not** added either of these to `seed.py` — that would be a vocabulary change requiring your explicit approval under rule 6, and this phase's objective is verification, not silent vocabulary expansion. If you'd like me to add `"chumba"` (Kiswahili, weight consistent with the existing scale — e.g. 2, matching "makazi"/"nyumba ya wageni") to INT02, and/or one or two casual greeting synonyms to INT01, say so and I'll implement it as a small, explicit, reviewed change with its own positive test — the same pattern Phase 8A used for "hoteli".

## 5. Regression Confirmation

```
Before Phase 8B.2: 121 passed, 0 failed, 0 skipped (Phase 8B.1 baseline)
After Phase 8B.2:  136 passed, 0 failed, 0 skipped, 9.30s (121 original + 15 new)
```

All 121 original tests still pass, byte-for-byte unchanged — confirmed by re-running the full suite after adding the new file, not just assumed. No existing assertion was weakened, no test was deleted or skipped to get here.

## 6. Acceptance Criteria — Checked Against the Brief

| Criterion | Met? |
|---|---|
| All approved test scenarios pass | ✅ 12/12 new scenarios matched their verified-live result |
| Existing 121 regression tests remain passing | ✅ confirmed by full re-run |
| No unexpected false-positive matches | ✅ the two false-positive probes found are documented, inherent design limitations, not unexpected behaviour |
| No changes to intent codes or scoring weights | ✅ `git status` confirms zero changes to `seed.py`, `models.py`, `decision_engine.py` |
| English and Kiswahili behaviour remains consistent | ✅ both languages tested throughout; Kiswahili scenarios resolved exactly as predicted from the seeded weights, same as English |

---

## Confirmation

No source files, configuration, or database records were modified. Two new files were added (a test file and this report), neither committed nor pushed. The two vocabulary gaps in Section 4 are flagged for your decision, not acted on.

**Stopping here per the brief. Awaiting your review before starting Phase 8B.3.**
