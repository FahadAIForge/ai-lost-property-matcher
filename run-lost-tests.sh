#!/bin/bash
# Live tests A-E against the public Lost Property Matcher webhook.
# Groq calls spaced 75s+ apart (tests A-D use the AI agent; E is NO_MATCH,
# deterministic, no AI call - runs right after D).
set -u
DIR="$(cd "$(dirname "$0")" && pwd)"
URL="https://chuck-jumbo-compress.ngrok-free.dev/webhook/lostfound"
run_one() {
  local key="$1"; local payload="$DIR/tests/test-${key}.json"; local out="$DIR/tests/test-${key}-response.json"
  echo "=== TEST $key $(date -u +%H:%M:%S) ==="
  local code start end elapsed
  start=$(date +%s)
  code=$(curl -s -o "$out" -w "%{http_code}" --max-time 180 -X POST "$URL" -H "Content-Type: application/json" --data @"$payload")
  end=$(date +%s); elapsed=$((end - start))
  echo "HTTP $code in ${elapsed}s"
  if [ "$code" = "200" ]; then python3 - "$out" <<'PYEOF'
import json, sys
d = json.load(open(sys.argv[1]))
print("tier:", d.get("tier"), "| top:", d.get("top_match"))
print("ranked:", d.get("ranked"))
print("msg:", (d.get("guest_message") or "")[:300])
PYEOF
  else echo "FAILED - see $out"; head -c 300 "$out"; echo; fi
}
run_one A
sleep 75
run_one B
sleep 75
run_one C
sleep 75
run_one D
run_one E
