#!/usr/bin/env python3
"""Build the AI Lost Property Matcher n8n workflow JSON.

Deterministic Code scores EVERY found item against the guest's claim and
ranks them (never AI matching / never AI scoring). Groq AI (LangChain agent)
drafts ONLY the guest message for the top candidate when the tier is STRONG
or POSSIBLE. No item is handed over automatically, nobody is messaged
automatically - staff verify ID + a detail only the owner would know.
Demo hotel: Riverside Hotel. Reference date 2026-12-08.
"""
import json
import uuid

WORKFLOW_ID = "L05tPr0pertyM4tch"
WORKFLOW_NAME = "AI Lost Property Matcher"
WEBHOOK_PATH = "lostfound"
GROQ_CREDENTIAL_ID = "7JX1ltl0qs1xrSEY"


def nid():
    return str(uuid.uuid4())


VALIDATE_JS = """const body = $json.body || $json;
const guest = (body.guest || '').toString().trim();
const category = (body.category || '').toString().trim().toLowerCase();
const colour = (body.colour || '').toString().trim().toLowerCase();
const location = (body.location || '').toString().trim();
const lost_date = (body.lost_date || '').toString().trim();
const brand = body.brand ? String(body.brand).trim() : null;
if (!guest) throw new Error('Invalid claim: guest is required');
if (!category) throw new Error('Invalid claim: category is required');
if (!colour) throw new Error('Invalid claim: colour is required');
if (!location) throw new Error('Invalid claim: location is required');
if (!/^\\d{4}-\\d{2}-\\d{2}$/.test(lost_date)) throw new Error('Invalid claim: lost_date must be YYYY-MM-DD');
return [{json: {guest, category, colour, location, lost_date, brand, hotel: 'Riverside Hotel', report_date: '2026-12-08'}}];
"""

LOAD_LOG_JS = """const found_log = [
  {id: 'F1', item: 'Black leather wallet', category: 'wallet', colour: 'black', location: 'Room 204', found_date: '2026-12-06', brand: null},
  {id: 'F2', item: 'Silver iPhone charger (USB-C)', category: 'charger', colour: 'silver', location: 'Lobby', found_date: '2026-12-05', brand: 'Apple'},
  {id: 'F3', item: 'Blue denim jacket', category: 'jacket', colour: 'blue', location: 'Room 118', found_date: '2026-12-04', brand: "Levi's"},
  {id: 'F4', item: 'Gold wedding ring', category: 'ring', colour: 'gold', location: 'Room 204', found_date: '2026-12-06', brand: null},
  {id: 'F5', item: 'Black umbrella', category: 'umbrella', colour: 'black', location: 'Restaurant', found_date: '2026-12-03', brand: null},
  {id: 'F6', item: 'White Samsung charger', category: 'charger', colour: 'white', location: 'Room 204', found_date: '2026-12-06', brand: 'Samsung'}
];
return [{json: Object.assign({}, $json, {found_log})}];
"""

SCORE_JS = """const d = $json;
function daysBetween(a, b) {
  const pa = a.split('-').map(Number), pb = b.split('-').map(Number);
  const da = Date.UTC(pa[0], pa[1] - 1, pa[2]), db = Date.UTC(pb[0], pb[1] - 1, pb[2]);
  return Math.abs(Math.round((da - db) / 86400000));
}
const scored = d.found_log.map(f => {
  let score = 0;
  const parts = {};
  if (f.category.toLowerCase() === d.category) { score += 40; parts.category = 40; } else parts.category = 0;
  if (f.colour.toLowerCase() === d.colour) { score += 20; parts.colour = 20; } else parts.colour = 0;
  if (f.location.toLowerCase() === d.location.toLowerCase()) { score += 15; parts.location = 15; } else parts.location = 0;
  if (daysBetween(f.found_date, d.lost_date) <= 2) { score += 15; parts.date = 15; } else parts.date = 0;
  if (d.brand && f.brand && f.brand.toLowerCase() === d.brand.toLowerCase()) { score += 10; parts.brand = 10; } else parts.brand = 0;
  return Object.assign({}, f, {score, parts});
});
return [{json: Object.assign({}, d, {scored})}];
"""

RANK_JS = """const d = $json;
const ranked = [...d.scored].sort((a, b) =>
  b.score - a.score ||
  (a.found_date < b.found_date ? -1 : a.found_date > b.found_date ? 1 : 0) ||
  (a.id < b.id ? -1 : a.id > b.id ? 1 : 0));
return [{json: Object.assign({}, d, {ranked})}];
"""

TIER_JS = """const d = $json;
const top = d.ranked[0];
const tier = top.score >= 80 ? 'STRONG' : top.score >= 50 ? 'POSSIBLE' : 'NO_MATCH';
return [{json: Object.assign({}, d, {top_match: top, tier})}];
"""

PARSE_MESSAGE_JS = """// AI Agent output {output: '<text>'} - recover the text, with a deterministic fallback.
const base = $('Tier Top Match').first().json;
function textOf(raw) {
  if (typeof raw === 'string') return raw.trim();
  if (raw && typeof raw === 'object') return (raw.output || raw.text || raw.message || '').toString().trim();
  return '';
}
let guest_message = textOf($('Draft Guest Message').first().json.output);
if (!guest_message) {
  guest_message = 'Hi ' + base.guest + ' - we may have found your ' + base.top_match.item + ' (' + base.top_match.location + ', found ' + base.top_match.found_date + '). Please bring photo ID and be ready to describe a detail only the owner would know, and our front desk will check it with you.';
}
return {json: Object.assign({}, base, {guest_message})};
"""

NO_MATCH_JS = """const d = $json;
return {json: Object.assign({}, d, {guest_message: null, note: 'No matching item in the found log yet - the claim stays on file and housekeeping will check every new find against it.'})};
"""

BUILD_REPORT_JS = """const d = $json;
return [{json: {
  report_date: d.report_date,
  hotel: d.hotel,
  guest: d.guest,
  claim: {category: d.category, colour: d.colour, location: d.location, lost_date: d.lost_date, brand: d.brand},
  tier: d.tier,
  top_match: {id: d.top_match.id, item: d.top_match.item, score: d.top_match.score, breakdown: d.top_match.parts, found_date: d.top_match.found_date, location: d.top_match.location},
  ranked: d.ranked.map(r => ({id: r.id, item: r.item, score: r.score})),
  guest_message: d.guest_message,
  note: 'Deterministic Code scores every found item (category 40, colour 20, location 15, date within 2 days 15, brand 10); AI only drafts the guest message for STRONG/POSSIBLE matches. A match never proves ownership - staff verify the guest ID and a detail only the owner would know before handing anything over. No item is released automatically, nobody is messaged automatically.'
}}];
"""

MESSAGE_PROMPT = (
    "={{ '<context>You are the front-desk lead at Riverside Hotel. A guest reported a lost item and deterministic code matched it against the housekeeping found log - you did NOT decide the match, the code did. Your only job is to write the short message the staff will send to the guest. Nobody is messaged automatically; staff send it.</context>' + "
    "'<task>Write the guest message, plain text only, no JSON, no markdown.</task>' + "
    "'<input>Guest: ' + $json.guest + '. Lost: ' + $json.category + ', ' + $json.colour + ', ' + $json.location + ', ' + $json.lost_date + '. Top match: ' + $json.top_match.item + ' (' + $json.top_match.location + ', found ' + $json.top_match.found_date + '), score ' + $json.top_match.score + '/100, tier ' + $json.tier + '.</input>' + "
    "'<rules>Be warm and plain. Name the item and where and when it was found. Say the guest should bring photo ID and be ready to describe a detail only the owner would know, and the front desk will check it before handing anything over. Never claim the item is definitely theirs. Keep it under 80 words.</rules>' }}"
)

WEBHOOK_ID = str(uuid.uuid4())

STICKY = """## AI Lost Property Matcher (demo hotel - Riverside Hotel)
A guest reports a lost item (JSON): guest, category, colour, location, lost_date, brand if known. Code scores EVERY item in the housekeeping found log out of 100 - category 40, colour 20, location 15, date within 2 days 15, brand 10. Unknown field scores 0, never guessed. Ranked best first; ties by earliest found date, then lowest ID. Tier: STRONG 80+, POSSIBLE 50-79, NO MATCH under 50. AI drafts ONLY the guest message for the top candidate when STRONG/POSSIBLE - AI never scores, ranks, or decides a match. Output: dated match report. A match never proves ownership - staff verify ID + a detail only the owner would know. No item released automatically, nobody messaged automatically."""

SWITCH_RULES = [
    ("STRONG", "={{ $json.tier }}", "STRONG"),
    ("POSSIBLE", "={{ $json.tier }}", "POSSIBLE"),
]


def switch_rule(output_key, left, right):
    return {
        "conditions": {
            "options": {"caseSensitive": True, "leftValue": "",
                        "typeValidation": "loose", "version": 2},
            "conditions": [{
                "id": str(uuid.uuid4()),
                "leftValue": left,
                "rightValue": right,
                "operator": {"type": "string", "operation": "equals"},
            }],
            "combinator": "and"},
        "renameOutput": True,
        "outputKey": output_key,
    }


def node(name, ntype, version, x, y, params, extra=None):
    n = {
        "id": nid(),
        "name": name,
        "type": ntype,
        "typeVersion": version,
        "position": [x, y],
        "parameters": params,
    }
    if extra:
        n.update(extra)
    return n


def build():
    nodes = [
        node("README Note", "n8n-nodes-base.stickyNote", 1, 0, 0,
             {"color": 4, "content": STICKY, "height": 360, "width": 460}),
        node("New Claim", "n8n-nodes-base.webhook", 2, 0, 380,
             {"httpMethod": "POST", "options": {}, "path": WEBHOOK_PATH,
              "responseMode": "responseNode"},
             {"notes": "POST the claim here (JSON): {guest: 'Ayesha', category: 'wallet', colour: 'black', location: 'Room 204', lost_date: '2026-12-06'}.",
              "webhookId": WEBHOOK_ID}),
        node("Validate Claim", "n8n-nodes-base.code", 2, 240, 380,
             {"jsCode": VALIDATE_JS}),
        node("Load Found Log", "n8n-nodes-base.code", 2, 480, 380,
             {"jsCode": LOAD_LOG_JS}),
        node("Score Each Found Item", "n8n-nodes-base.code", 2, 720, 380,
             {"jsCode": SCORE_JS}),
        node("Rank Matches", "n8n-nodes-base.code", 2, 960, 380,
             {"jsCode": RANK_JS}),
        node("Tier Top Match", "n8n-nodes-base.code", 2, 1200, 380,
             {"jsCode": TIER_JS}),
        node("Route by Tier", "n8n-nodes-base.switch", 3.2, 1440, 380,
             {"mode": "rules",
              "rules": {"values": [switch_rule(k, l, r) for k, l, r in SWITCH_RULES]},
              "options": {"fallbackOutput": "extra",
                          "renameFallbackOutput": True,
                          "fallbackOutputKey": "NO MATCH"}}),
        node("Draft Guest Message", "@n8n/n8n-nodes-langchain.agent", 3.1, 1680, 180,
             {"promptType": "define", "text": MESSAGE_PROMPT,
              "options": {"systemMessage": "You are the front-desk lead at a small hotel. Return ONLY the guest message text - no JSON, no markdown, no extra commentary."}}),
        node("Parse Message", "n8n-nodes-base.code", 2, 1920, 180,
             {"jsCode": PARSE_MESSAGE_JS, "mode": "runOnceForEachItem"}),
        node("No Match Note", "n8n-nodes-base.code", 2, 1680, 540,
             {"jsCode": NO_MATCH_JS, "mode": "runOnceForEachItem"}),
        node("Merge", "n8n-nodes-base.merge", 3, 2160, 380,
             {"mode": "append", "numberInputs": 2, "options": {}}),
        node("Groq Chat Model", "@n8n/n8n-nodes-langchain.lmChatGroq", 1, 1680, 0,
             {"model": "openai/gpt-oss-120b",
              "options": {"temperature": 0.3, "maxTokensToSample": 2000}},
             {"credentials": {"groqApi": {"id": GROQ_CREDENTIAL_ID, "name": "Groq account"}}}),
        node("Build Match Report", "n8n-nodes-base.code", 2, 2400, 380,
             {"jsCode": BUILD_REPORT_JS}),
        node("Respond — Match Report", "n8n-nodes-base.respondToWebhook", 1.1, 2640, 380,
             {"respondWith": "text",
              "responseBody": "={{ JSON.stringify($json) }}",
              "options": {"responseHeaders": {"entries": [
                  {"name": "Content-Type", "value": "application/json; charset=utf-8"}]}}}),
    ]

    connections = {}
    for src, dst, out, inp in [
        ("New Claim", "Validate Claim", 0, 0),
        ("Validate Claim", "Load Found Log", 0, 0),
        ("Load Found Log", "Score Each Found Item", 0, 0),
        ("Score Each Found Item", "Rank Matches", 0, 0),
        ("Rank Matches", "Tier Top Match", 0, 0),
        ("Tier Top Match", "Route by Tier", 0, 0),
        ("Draft Guest Message", "Parse Message", 0, 0),
        ("Parse Message", "Merge", 0, 0),
        ("No Match Note", "Merge", 0, 1),
        ("Merge", "Build Match Report", 0, 0),
        ("Build Match Report", "Respond — Match Report", 0, 0),
    ]:
        connections[src] = {"main": [[{"index": inp, "node": dst, "type": "main"}]]}
    # Switch: output 0 STRONG + output 1 POSSIBLE both feed the AI agent;
    # fallback output 2 (NO MATCH) feeds the No Match Note.
    connections["Route by Tier"] = {"main": [
        [{"index": 0, "node": "Draft Guest Message", "type": "main"}],
        [{"index": 0, "node": "Draft Guest Message", "type": "main"}],
        [{"index": 0, "node": "No Match Note", "type": "main"}],
    ]}
    # Groq model feeds the single agent — ONE output list (one output port).
    connections["Groq Chat Model"] = {"ai_languageModel": [
        [{"index": 0, "node": "Draft Guest Message", "type": "ai_languageModel"}],
    ]}

    wf = {
        "id": WORKFLOW_ID,
        "active": False,
        "connections": connections,
        "name": WORKFLOW_NAME,
        "nodes": nodes,
        "pinData": {},
        "settings": {"executionOrder": "v1"},
    }
    return wf


if __name__ == "__main__":
    wf = build()
    out = "/home/hatch/workspace/linkedin/staged/2026-12-08-lost-property/lost.json"
    with open(out, "w") as f:
        json.dump(wf, f, indent=1, ensure_ascii=False)
    print("wrote", out, "nodes:", len(wf["nodes"]), "id:", wf["id"])
    print("webhookId:", WEBHOOK_ID)
