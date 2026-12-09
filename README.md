# AI Lost Property Matcher

A hotel guest reports a lost item. This n8n workflow matches the claim
against the housekeeping found log — before anyone digs through a cupboard
of chargers and jackets — and returns a ranked match report.

**Demo hotel:** Riverside Hotel. **Reference date:** 2026-12-08.

## How it works

1. **New Claim** (Webhook `POST /lostfound`) — the guest's claim arrives as
   JSON: guest, category, colour, location, lost_date, brand if known.
2. **Validate Claim** (Code) — requires guest, category, colour, location
   and a `YYYY-MM-DD` lost_date.
3. **Load Found Log** (Code) — the demo hotel's 6 found items.
4. **Score Each Found Item** (Code) — deterministic, out of 100:
   category exact 40, colour 20, location 15, date within 2 days 15,
   brand/model 10. An unknown or missing field scores 0 for that
   component — never guessed, never assumed.
5. **Rank Matches** (Code) — best first; ties by earliest found date,
   then lowest found-item ID.
6. **Tier Top Match** (Code) — STRONG ≥ 80, POSSIBLE 50–79, NO MATCH < 50.
7. **Route by Tier** (Switch) — STRONG/POSSIBLE go to the AI agent;
   NO MATCH skips it.
8. **Draft Guest Message** (AI Agent + Groq) — drafts ONLY the message the
   front desk sends the guest, for STRONG/POSSIBLE matches.
9. **Parse Message** (Code) — recovers the draft, with a deterministic
   fallback message if the AI returns nothing.
10. **No Match Note** (Code) — NO MATCH: no message drafted; the claim
    stays on file.
11. **Merge → Build Match Report** (Code) — dated report: tier, top match
    with score breakdown, full ranked list, guest message.
12. **Respond — Match Report** — the report comes back in the webhook
    response.

## What AI never does

AI never scores, never ranks, never decides a match — deterministic code
does all of that. AI only drafts the guest message. A match never proves
ownership: staff verify photo ID and a detail only the owner would know
before handing anything over. No item is released automatically, nobody is
messaged automatically — staff decide.

## Why it matters

- G6 Hospitality / Kelton Global, "Motel 6 Left Behind Survey"
  (PR Newswire, 22 Sep 2015; n=1,060 US adults 18+, margin ±3pp): more
  than half (54%) of travellers admit they have left something behind in
  a hotel room; over one-third (35%) have returned to a hotel to retrieve
  what they forgot. Top items left behind: clothing 42%, toiletries 42%,
  electronic devices/chargers 40%, jewellery incl. watches 15%.
  (A 2015 survey — framed as such, not a current rate.)

## Live tests — 5/5 PASS

See `lost-TESTS.md` for the full results. Webhook:
`https://chuck-jumbo-compress.ngrok-free.dev/webhook/lostfound`

| Test | Claim | Live result |
| ---- | ----- | ----------- |
| A | Ayesha, black wallet, Room 204, 6 Dec | F1 Black leather wallet — **90, STRONG** |
| B | Bilal, silver Apple charger, Lobby, 5 Dec | F2 Silver iPhone charger — **100, STRONG** |
| C | Sara, blue jacket, Room 118, 3 Dec | F3 Blue denim jacket — **90, STRONG** |
| D | Omar, gold ring, Room 204, 9 Dec | F4 Gold wedding ring — **75, POSSIBLE** |
| E | Hina, green scarf, Pool, 6 Dec | Best score 15 — **NO MATCH**, no message drafted |

## Files

- `lost.json` — the n8n workflow (import with `n8n import:workflow`)
- `build-lost.py` — builds `lost.json`
- `gen-tests.py` — generates the 5 test payloads from
  `lost-tests.json` and re-verifies every expected top match
  independently in Python
- `test-logic.js` — runs the workflow's own Score / Rank / Tier Code JS
  offline in Node against all 5 fixtures
- `run-lost-tests.sh` — live tests A–E against the public webhook
  (Groq calls 75s+ apart)
- `lost-TESTS.md` — full live-test results
- `post-text-lost.txt` — the LinkedIn post text
- `tests/` — 5 test payloads + 5 live responses

## LinkedIn

Posted Tue 8 Dec 2026, 21:00 PST. DM **"LOST"** for a walkthrough.
