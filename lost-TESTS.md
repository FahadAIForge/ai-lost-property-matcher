# AI Lost Property Matcher — Live tests

Workflow `L05tPr0pertyM4tch` (14 nodes + sticky), active, webhook POST
`https://chuck-jumbo-compress.ngrok-free.dev/webhook/lostfound`.
Demo hotel: Riverside Hotel. Reference date 2026-12-08.
Live tests run 2026-12-08 21:04–21:08 PST (05:04–05:08 UTC 2026-12-09),
Groq calls spaced 75s+ apart (A–D use the AI agent; E is NO_MATCH,
deterministic, no AI call).
Payloads in `tests/test-{A,B,C,D,E}.json`, live responses in
`tests/test-{A,B,C,D,E}-response.json`.

Expected top matches were recomputed independently in Python
(`lost-tests.json`, 2026-12-07) AND by running the workflow's own
Score / Rank / Tier Code JS offline in Node (`test-logic.js`) — both
matched all 5 fixtures exactly before any live call.

## Results — 5/5 PASS

| Test | Input | Live result | Expected | Verdict |
| --- | --- | --- | --- | --- |
| A | Ayesha, black wallet, Room 204, 6 Dec | HTTP 200 in 5.1s. F1 Black leather wallet 90 (40+20+15+15, brand 0). Tier STRONG. AI message names the wallet, Room 204, 6 Dec; asks for photo ID + a detail only the owner would know. | Same | PASS |
| B | Bilal, silver Apple charger, Lobby, 5 Dec | HTTP 200. F2 Silver iPhone charger (USB-C) 100 (40+20+15+15+10). Tier STRONG. Next best F6 55. AI message correct. | Same | PASS |
| C | Sara, blue jacket, Room 118, 3 Dec | HTTP 200. F3 Blue denim jacket 90 (40+20+15+15, found 4 Dec = 1 day, brand 0). Tier STRONG. AI message correct. | Same | PASS |
| D | Omar, gold ring, Room 204, 9 Dec | HTTP 200. F4 Gold wedding ring 75 (40+20+15+0 date — found 6 Dec is 3 days out, brand 0). Tier POSSIBLE. AI message correct, no ownership claim. | Same | PASS |
| E | Hina, green scarf, Pool, 6 Dec | HTTP 200. Best score 15, tier NO_MATCH (no scarf in the log; date-only points). No message drafted, guest_message null. Claim stays on file. | Same | PASS |

## Build fixes (found before / during live testing)

- **"Published version not found" (first smoke test, HTTP 404):** n8n
  2.47.7's live webhook loader reads the workflow's *published* version.
  `n8n import:workflow` creates the workflow + a `workflow_history` row
  (authors='import') but leaves `activeVersionId` NULL and creates no
  `workflow_published_version` row — so the webhook 404s even with the
  workflow active and the `webhook_entity` row present. Fixed by setting
  `activeVersionId = versionId` (`dc8b040b-bc6c-4d58-b149-9544136ae0eb`)
  and inserting the `workflow_published_version` row, then restarting n8n.
  LESSON: after every CLI import, check `activeVersionId` and the
  published-version row, not just `active` + `webhook_entity`.
- **Import wipes webhook row + deactivates (known):** re-inserted the
  `webhook_entity` row (`L05tPr0pertyM4tch`, `lostfound`, POST, `New
  Claim`) and set `active=1` before the restart, per the renewal /
  foodsafety notes. Row verified present after both restarts.
- **Fixture E has no named top id:** the preview names only "best score
  15 NO_MATCH". The deterministic tie-break (earliest found date, then
  lowest ID) picks F3 (found 4 Dec) — both the Python recompute and the
  workflow JS agree. `gen-tests.py` / `test-logic.js` compare score + tier
  only when the fixture id is null.

## Rules verified live

- Score out of 100: category exact 40, colour 20, location 15, date
  within 2 days 15, brand 10. Unknown/missing field scores 0, never
  guessed.
- Tier: STRONG >= 80, POSSIBLE 50–79, NO MATCH < 50. Ties by earliest
  found date, then lowest found-item ID.
- AI drafts the guest message ONLY for STRONG/POSSIBLE; AI never scores,
  ranks, or decides a match. No item released automatically, nobody
  messaged automatically.
- NO_MATCH returns guest_message null and the claim stays on file.

DB backup: ~/workspace/n8n-stack/database.sqlite.bak-2026-12-08-lost-property
