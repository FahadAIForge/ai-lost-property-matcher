#!/usr/bin/env python3
"""Generate the 5 live-test payloads for the AI Lost Property Matcher from
lost-tests.json, and independently recompute every expected top match in
Python (the workflow's Code nodes must match these exactly).
"""
import json
import os
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))

with open(os.path.join(HERE, "lost-tests.json")) as f:
    T = json.load(f)

FOUND = T["found_log"]
SCORING = T["scoring"]


def days_between(a, b):
    y1, m1, d1 = map(int, a.split("-"))
    y2, m2, d2 = map(int, b.split("-"))
    return abs((date(y1, m1, d1) - date(y2, m2, d2)).days)


def score(claim, item):
    s = 0
    if item["category"].lower() == claim["category"].lower():
        s += SCORING["category_exact"]
    if item["colour"].lower() == claim["colour"].lower():
        s += SCORING["colour"]
    if item["location"].lower() == claim["location"].lower():
        s += SCORING["location"]
    if days_between(item["found_date"], claim["lost_date"]) <= 2:
        s += SCORING["date_within_2_days"]
    if claim.get("brand") and item.get("brand") and \
            item["brand"].lower() == claim["brand"].lower():
        s += SCORING["brand"]
    return s


def rank(claim):
    scored = [(score(claim, f), f) for f in FOUND]
    scored.sort(key=lambda sf: (-sf[0], sf[1]["found_date"], sf[1]["id"]))
    return scored


def tier(top_score):
    if top_score >= 80:
        return "STRONG"
    if top_score >= 50:
        return "POSSIBLE"
    return "NO_MATCH"


os.makedirs(os.path.join(HERE, "tests"), exist_ok=True)
print("Independent Python recompute (reference date 2026-12-08):")
all_ok = True
for t in T["tests"]:
    key = t["id"]
    payload = {"guest": t["guest"]}
    payload.update(t["claim"])
    with open(os.path.join(HERE, "tests", f"test-{key}.json"), "w") as f:
        json.dump(payload, f, indent=2)
    ranked = rank(t["claim"])
    top_score, top_item = ranked[0]
    got_tier = tier(top_score)
    exp = t["expected_top"]
    exp_id = exp["id"]
    # Fixture E names no top id (no meaningful match) - only score + tier
    # must match; the deterministic tie-break still picks the earliest find.
    match = (top_score == exp["score"] and got_tier == exp["tier"]
             and (exp_id is None or top_item["id"] == exp_id))
    if not match:
        all_ok = False
    print(f"  test {key} {t['guest']}: top={top_item['id']} {top_score} {got_tier} "
          f"(expected {exp_id} {exp['score']} {exp['tier']}) "
          f"[{'OK' if match else 'MISMATCH'}] "
          f"next={[ (f['id'], s) for s, f in ranked[1:3] ]}")
print("ALL PYTHON RECOMPUTES MATCH FIXTURES" if all_ok else "MISMATCHES FOUND — STOP")
