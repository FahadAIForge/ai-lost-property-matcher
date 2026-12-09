// Run the workflow's own Score / Rank / Tier Code JS offline in Node
// against all 5 test payloads, and compare with the Python recompute.
// Usage: node test-logic.js
const fs = require('fs');
const path = require('path');

const wf = JSON.parse(fs.readFileSync(path.join(__dirname, 'lost.json'), 'utf8'));
function jsOf(name) {
  const n = wf.nodes.find(x => x.name === name);
  if (!n) { console.error(name + ' node not found'); process.exit(1); }
  return n.parameters.jsCode;
}
const scoreJs = jsOf('Score Each Found Item');
const rankJs = jsOf('Rank Matches');
const tierJs = jsOf('Tier Top Match');
const loadJs = jsOf('Load Found Log');

const fixtures = JSON.parse(fs.readFileSync(path.join(__dirname, 'lost-tests.json'), 'utf8'));
const expected = {};
for (const t of fixtures.tests) expected[t.id] = t.expected_top;

// Minimal $json shim: each Code node returns [{json: ...}]; chain them.
function runChain(payload) {
  let d = payload;
  // Validate is skipped offline (payloads are known-valid); start at Load.
  const load = new Function('$json', loadJs);
  d = load(d)[0].json;
  const score = new Function('$json', scoreJs);
  d = score(d)[0].json;
  const rank = new Function('$json', rankJs);
  d = rank(d)[0].json;
  const tier = new Function('$json', tierJs);
  d = tier(d)[0].json;
  return d;
}

let allOk = true;
for (const key of ['A', 'B', 'C', 'D', 'E']) {
  const payload = JSON.parse(fs.readFileSync(path.join(__dirname, 'tests', `test-${key}.json`), 'utf8'));
  const out = runChain(payload);
  const top = out.top_match;
  const want = expected[key];
  // Fixture E names no top id - only score + tier must match.
  const match = (want.id === null || top.id === want.id) && top.score === want.score && out.tier === want.tier;
  if (!match) allOk = false;
  console.log(`test ${key}: top=${top.id} score=${top.score} tier=${out.tier} ` +
    `expected=${want.id} ${want.score} ${want.tier} [${match ? 'OK' : 'MISMATCH'}] ` +
    `ranked=${JSON.stringify(out.ranked.map(r => r.id + ':' + r.score))}`);
}
console.log(allOk ? 'ALL OFFLINE NODE CHECKS MATCH' : 'MISMATCHES FOUND — STOP');
process.exit(allOk ? 0 : 1);
