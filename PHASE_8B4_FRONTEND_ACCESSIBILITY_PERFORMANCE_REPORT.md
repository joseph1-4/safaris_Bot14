# SafariBot — Phase 8B.4 Report: Frontend, Accessibility and Performance QA

**Scope:** Test the actual public site and chat widget in a real browser (desktop/tablet/mobile viewports), keyboard accessibility, measured colour contrast, and real (not in-process) performance numbers. **No files were changed** — `git status --short` before and after this phase is identical to the end of Phase 8B.3 (only the approved `seed.py` vocabulary addition and the three new test files from prior phases). This phase was pure browser-driven testing.

Per your "keep zero-disclosure" decision from Phase 8B.1, the "demo-data labels" check below confirms the current, intended state rather than flagging it as a defect.

---

## 1. Browser Testing — Desktop / Tablet / Mobile

Tested live at 3 viewport sizes (desktop responsive, 768×1024 tablet, 375×812 mobile) against the running dev server.

| Area | Finding |
|---|---|
| Header and navigation | All 5 nav links + "AI Assistant" button render correctly at desktop and tablet width (768px is above the CSS's 700px mobile breakpoint, so tablet gets the desktop nav layout — confirmed visually, no overlap). At mobile (375px), the navbar wraps onto 3 rows (logo, then links, then the AI Assistant button) via the existing `flex-wrap` rule — functional and legible, but noticeably taller before hero content appears; no hamburger/collapsed-menu pattern exists. **Informational**, not a defect — nothing overlaps or clips. |
| Hero section | Renders correctly at all 3 sizes once the chat widget is closed (see Section 1a — the widget itself is the actual defect, not the hero). |
| Room cards | 3-card grid collapses cleanly to 1 column at mobile width via the existing `auto-fit, minmax(260px, 1fr)` rule — no explicit breakpoint needed, confirmed working. |
| Facilities / Contact / Footer | Render correctly at all sizes; `#facilities`/`#contact` sharing the same footer block (noted in 8B.1) is unchanged. |
| Demo-data labels | **None present**, confirmed at all 3 viewport sizes — this is the correct, intended state per your "keep zero-disclosure" decision, not a gap. |
| Horizontal overflow | None at any tested width — `document.documentElement.scrollWidth` exactly equals `clientWidth` at 375px (measured, not assumed). |
| Console errors (passive) | **None** on initial load or normal navigation at any viewport size. (Errors *do* appear during the deliberately induced 422/429 tests in Section 3 — see the note there; they are expected, not a defect.) |

### 1a. Bug found: the chat widget is not hidden on initial page load

`frontend/templates/index.html:98` is `<div class="chat-widget" id="chatWidget">` — **it never has the `hidden` class in the markup it's served with.** The open/close JavaScript (`chatbot.js:10-17`) is written correctly and assumes the widget starts hidden (`openChat()` *removes* `.hidden`), but since the class was never added to the initial HTML, the widget is **visible on every first load**, overlapping the hero heading and CTA button — confirmed identically on desktop, tablet, and mobile. Clicking the "×" (or the AI Assistant / Ask SafariBot buttons, which then have nothing to do) is the only way to see the hero cleanly.

This is a real layout defect, not a hypothetical — every first-time visitor currently sees a blocked hero section until they manually dismiss the widget. I have **not** fixed it (one-line change: add `class="chat-widget hidden"` to that div) — flagging for your approval per the sub-phase workflow, same as the vocabulary gaps in 8B.2.

## 2. Chatbot Interaction Testing

| Scenario | Result |
|---|---|
| Opening/closing the widget | Both the "×" button and reopening via "AI Assistant"/"Ask SafariBot" work correctly via click **and** keyboard (Enter on the focused close button closed it) |
| Sending messages (click + Enter) | Both confirmed working, English and Kiswahili |
| Loading state | "..." typing indicator shown, removed once the real reply or an error message arrives |
| Empty input | Confirmed: clicking Send with an empty field sends **no** network request (client-side guard in `chatbot.js:63` works as designed) |
| Long input (>500 chars) | Sent a 549-character message. Backend correctly rejected it (422, confirmed in network log). **But the widget shows the exact same generic message as a true connectivity failure** — "Sorry, I couldn't reach the concierge just now. Please try again." A guest has no way to know their message was too long, and retrying produces the identical unhelpful result. **Real UX gap, see Section 4.** |
| English / Kiswahili messages | Both render and resolve correctly (consistent with Phases 8B.2/8B.3's backend-level results) |
| Message rendering | Confirmed safe — bubbles use `textContent`, consistent with the 8B.3 finding |
| Repeated conversations | Sent 2+ messages in sequence; history renders correctly, auto-scrolls to the latest message, no duplication or loss |
| API errors (429 rate-limit, induced deliberately) | Same generic "couldn't reach" message as the 422 case — confirms the UX gap isn't limited to one error type, see Section 4 |

## 3. Accessibility

Inspected via the real accessibility tree (not just visual inspection) and manual keyboard testing — no automated Lighthouse/axe tool was available in this environment, so contrast was computed directly from live computed styles using the actual WCAG relative-luminance formula (Section 3b), not estimated.

| Area | Finding |
|---|---|
| Semantic HTML | `nav`, a hero `region`, and a `contentinfo` (footer) landmark are present. **No `<main>` element** wraps the primary content (About/Rooms/chat widget sit as loose top-level elements) — a real, if minor, landmark-navigation gap for screen-reader users. |
| Accessible labels | Close and Send buttons have explicit `aria-label`s (confirmed in markup); nav links, "AI Assistant" and "Ask SafariBot" buttons all have visible text providing their accessible name. |
| Keyboard navigation | Tabbed through the entire page: focus order is **Home → About → Rooms → Facilities → Contact → AI Assistant → Ask SafariBot → [chat widget] Close → input → Send** — logical, matches visual/DOM order, nothing skipped or trapped. |
| Visible focus indicators | **Confirmed visible** on every tested element (nav links, both CTA buttons, the widget's close button) — the browser's default outline is never suppressed (no `outline: none` anywhere in `style.css`, confirmed by code read in 8B.1 and now visually reconfirmed). |
| Colour contrast | **Measured directly** (WCAG relative-luminance formula against live computed styles), not estimated — see Section 3b. Two real failures found. |
| Screen-reader compatibility | `#chatMessages` has no `aria-live` region — a screen reader would **not** be automatically notified when a new bot reply arrives. A sighted keyboard user is unaffected, but a screen-reader user chatting with SafariBot would have to manually re-navigate into the panel after every message. **Real gap.** |
| Chat widget focus management | Opening the widget moves focus to the input (`chatbot.js:12`) — confirmed working. No focus trap exists while the widget is open (Tab can leave it and reach page content behind it) — acceptable for a non-modal persistent panel, not flagged as a defect. |
| ARIA attributes | Beyond the two `aria-label`s already noted, no `role="log"`/`aria-live` on the message list (same gap as above) and no `role="dialog"` on the widget (not required since it isn't modal). |

### 3b. Measured colour contrast (WCAG 2.1 formula, real computed styles)

| Element | Text / Background | Ratio | WCAG AA (normal text, 4.5:1) |
|---|---|---|---|
| Nav links | `#1e3b4f` / white-ish | 11.71:1 | ✅ Pass (AAA) |
| Hero heading | `#0a3144` / transparent→page bg | 13.67:1 | ✅ Pass (AAA) |
| Hero paragraph | `#1e4b66` / transparent→page bg | 9.32:1 | ✅ Pass (AAA) |
| Section subtitles / card text | `#3f5e72` / white | 6.87:1 | ✅ Pass (AA) |
| Footer text | `#2d5c7a` / white-ish | 7.18:1 | ✅ Pass (AAA) |
| Bot chat bubble text | `#1e3b4f` / white | 11.71:1 | ✅ Pass (AAA) |
| **"Ask SafariBot" button** | white / `#2e8bc0` | **3.77:1** | ❌ **Fail** |
| **Room price labels** (`$90/night` etc.) | `#2e8bc0` / white | **3.77:1** | ❌ **Fail** |
| **User's own chat bubble text** | white / `#2e8bc0` | **3.77:1** | ❌ **Fail** |

All three failures share one root cause: the brand blue `#2e8bc0` does not have enough contrast against white at the text sizes/weights it's used at here (none of the three qualify as WCAG "large text" — the closest, the 17.6px bold price label, falls just short of the 18.66px-bold large-text threshold). This is a single, systemic colour choice, not three unrelated bugs — fixing it would mean darkening `#2e8bc0` (or lightening white text's background) everywhere it's used as a text/background pair, which I have **not** done, since changing the brand colour is a design decision, not a QA-phase default.

## 4. Real UX Gap: one generic error message for every failure type

Confirmed directly in the widget (Section 2): an over-length message (422), a rate-limited request (429), and — by the same code path (`chatbot.js:76-78`) — a true server error (500/503) all produce the **identical** "Sorry, I couldn't reach the concierge just now. Please try again." A guest who's simply typing too much, or messaging too fast, gets no signal that retrying the same thing won't help. This doesn't violate any acceptance criterion (errors *are* handled safely, with no internals leaked — confirmed in 8B.3), but it's a real, confirmed usability gap worth your decision on whether to address later.

## 5. Performance

All numbers below are **measured** over real HTTP requests from the actual browser to the running `uvicorn` dev server on `localhost` — not the in-process `TestClient` numbers from the automated suite. Environment: local Windows dev machine, single `uvicorn --reload` process, warm OS/browser disk cache, no network latency (loopback). These numbers are **not representative of a real deployment's first-visit/cold-cache/real-network performance** — stated plainly so they aren't mistaken for production numbers.

| Metric | Measured result |
|---|---|
| Page load (warm cache) | DOMContentLoaded ≈191ms, full `load` event ≈268ms, HTML response itself ≈89ms |
| Static assets (warm cache) | CSS/JS/fonts/Font Awesome CDN all resolved in 5-54ms from cache; **not meaningful for a true cold-load figure** since `transferSize` was 0 for all of them (cache hits) |
| `/chat` response time, single-intent ("Hello"), 5 real HTTP calls | 105ms (first/cold), then 29/29/53/31ms |
| `/chat` response time, 10-intent message, 5 real HTTP calls | 33/29/39/34/38ms — **essentially identical to the single-intent case**, confirming the 101-keyword vocabulary scan is not a bottleneck at this scale |
| Burst: 10 concurrent requests via `Promise.all` | All 10 returned **200 OK**, individual latencies 179-447ms (higher than sequential, as expected from a single-process event loop under concurrent load, but no errors, drops, or crashes) |
| Rate limiting under real load | Confirmed: after the configured limit, further real browser-driven requests correctly receive 429 — re-confirms 8B.3's `TestClient`-based result with an actual HTTP client, not just in-process |
| Database query efficiency | Not separately isolated in this phase — the near-identical single vs. multi-intent timings above are the practical evidence that `get_active_keyword_entries()`'s per-request full reload (flagged in 8B.1) is not currently a measurable bottleneck at 101 keywords |

No arbitrary pass/fail thresholds are asserted here, per the brief — these are the actual numbers, for you to judge against whatever a controlled demo needs.

## 6. Acceptance Criteria — Checked Against the Brief

| Criterion | Met? |
|---|---|
| No critical layout defects | ⚠️ **One found** — the chat widget open-by-default bug (Section 1a). Not fixed yet, pending your approval. |
| No unexpected browser-console errors | ✅ — the only console errors seen were the 422/429 responses I deliberately induced while testing error handling; nothing appeared during normal use |
| Chatbot works on desktop and mobile | ✅ confirmed at all 3 viewport sizes |
| Keyboard interaction is functional | ✅ confirmed — full tab order, visible focus, Enter-key activation all work |
| No unsafe message rendering | ✅ reconfirmed (`textContent`, never `innerHTML`, for any message text) |
| Performance findings are documented | ✅ Section 5, with environment caveats stated rather than presented as production-representative |

---

## Confirmation

No files were modified during this phase — confirmed by `git status --short` matching the end of Phase 8B.3 exactly. One real bug (widget-open-by-default) and one systemic contrast issue (the brand blue) were found and are flagged for your decision, not fixed.

**Stopping here per the brief. Awaiting your review before starting Phase 8B.5.**
