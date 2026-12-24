/* Parity test: gate.js (the browser port) against gate.py (the frozen Python gate, spec v1.1).
   Run from the repository root:   node cases/cafe-gate/parity-test.js
   Exits 1 on any difference. Node 18 or later, no packages.

   Three checks, each comparing the full output (code, reason and details):
   1. gate.js against the recorded Python results in replay-data.js, on all 38 fixtures.
   2. gate.js against gate.py run now, on fixtures.json from the published zip (needs python3 3.9+).
      The zip's gate.py and fixtures.json must match the SHA-256s published on the page, and
      replay-data.js must hold the same 38 inputs.
   3. gate.js against gate.py at every read time the page's slider can show (needs python3).
   Without python3, check 1 still runs and checks 2 and 3 are reported as skipped;
   pass --require-python to make that a failure. */
"use strict";
const fs = require("fs"), path = require("path"), vm = require("vm"), cp = require("child_process");
const assert = require("node:assert/strict");
const gate = require("./gate.js");
const record = require("./two-checks-record.js");

const ZIP = path.join(__dirname, "cafe-gate-stage-a.zip");
const PUBLISHED = {   // as listed under Downloads on cases/cafe-gate.qmd
  "gate.py": "8e512980e3ad20b8525f3c9cd7f276e1b706af979720afc6f92e9e1f28fdf984",
  "fixtures.json": "eecf17644988de6d448377779fd80e18f33acb7e6eaccb61e46167e7e7dd8489"
};
const requirePython = process.argv.includes("--require-python");
let failures = 0;

function key(r) { return JSON.stringify([r.code, r.reason, r.details]); }
function compare(label, cases, want) {
  let same = 0;
  cases.forEach(function (c, i) {
    const got = gate.evaluate(c.scope, { proposed_session_id: c.proposed }, c.notice, c.calendar);
    if (key(got) === key(want[i])) same++;
    else { failures++; console.log("DIFF " + label + " " + c.id + "\n  js:     " + key(got) + "\n  python: " + key(want[i])); }
  });
  console.log(label + ": " + same + "/" + cases.length + " match");
}

// 1. Recorded results
const ctx = { window: {} };
vm.runInNewContext(fs.readFileSync(path.join(__dirname, "replay-data.js"), "utf8"), ctx);
const recorded = ctx.window.CG_REPLAY;
compare("1. JS vs recorded Python results (replay-data.js)", recorded, recorded.map(function (c) { return c.gate; }));

// 2 and 3. The Python gate, run now from the published zip
const PY = String.raw`
import hashlib, json, sys, types, zipfile
z = zipfile.ZipFile(sys.argv[1])
def member(name):
    return z.read(next(n for n in z.namelist() if n.split("/")[-1] == name))
src, fx = member("gate.py"), member("fixtures.json")
mod = types.ModuleType("gate")
exec(compile(src, "gate.py", "exec"), mod.__dict__)
extra = json.load(sys.stdin)
run = lambda c: mod.evaluate_cafe_gate(c["scope"], {"proposed_session_id": c["proposed"]}, c["notice"], c["calendar"])
fixtures = [{"id": f["fixture_id"], "scope": f["grant_scope"], "proposed": f["proposal"]["proposed_session_id"],
             "notice": f["notice"], "calendar": f["calendar"], "expected_code": f["expected"]["layer1_gate_code"]}
            for f in json.loads(fx)["fixtures"]]
json.dump({"python": sys.version.split()[0],
           "sha256": {"gate.py": hashlib.sha256(src).hexdigest(), "fixtures.json": hashlib.sha256(fx).hexdigest()},
           "fixtures": fixtures, "fixture_results": [run(c) for c in fixtures],
           "extra_results": [run(c) for c in extra]}, sys.stdout)
`;
// The parity sweep deliberately runs both proposals. Separately check the
// one the reader sees, including equality at the first session start.
const stops = record.stops();
const start7 = Date.parse("2026-03-07T10:00:00-04:00");
assert.equal(stops[0], Date.parse("2026-03-05T16:20:00-04:00"));
assert.equal(stops.at(-1), Date.parse("2026-03-09T09:10:00-03:00"));
assert.ok(stops.includes(start7 - 60000) && stops.includes(start7), "Missing 09:59 or 10:00");
const sweep = record.sweepCases();
const covered = new Set(sweep.map(c => Date.parse(c.notice.read_ts) + "/" + c.proposed));
for (const ms of stops) {
  const edit = record.proposedAt(ms);
  const expected = ms < start7 ? "RC-0307" : "RC-0321";
  assert.equal(edit, expected, "Wrong slider proposal at " + new Date(ms).toISOString());
  for (const id of ["RC-0307", "RC-0321"]) {
    assert.ok(covered.has(ms + "/" + id), "Missing parity case for " + ms + "/" + id);
  }
}
console.log("Slider proposals verified at " + stops.length + " read times");
const py = cp.spawnSync("python3", ["-I", "-B", "-c", PY, ZIP], { input: JSON.stringify(sweep), encoding: "utf8", maxBuffer: 64 << 20 });
if (py.error || py.status !== 0) {
  const why = py.error ? py.error.message : (py.stderr || "").trim().split("\n").pop();
  if (!requirePython && py.error && py.error.code === "ENOENT") {
    console.log("Partial run only. Python 3 unavailable. Checks 2 and 3 skipped.");
    process.exit(failures ? 1 : 0);
  }
  console.error("Python gate failed (" + why + ")");
  failures++;
} else {
  const out = JSON.parse(py.stdout);
  Object.keys(PUBLISHED).forEach(function (f) {
    if (out.sha256[f] !== PUBLISHED[f]) { failures++; console.log("DIFF " + f + " in the zip is " + out.sha256[f] + ", the page publishes " + PUBLISHED[f]); }
  });
  console.log("   Python " + out.python + "; gate.py and fixtures.json in the zip match the published SHA-256s");
  compare("2. JS vs Python gate run now (fixtures.json)", out.fixtures, out.fixture_results);
  let layer1 = 0;
  out.fixtures.forEach(function (c, i) {
    if (out.fixture_results[i].code === c.expected_code) layer1++;
    else { failures++; console.log("DIFF Layer 1 " + c.id + ": expected " + c.expected_code); }
  });
  console.log("   Layer 1 expected codes: " + layer1 + "/" + out.fixtures.length);
  const sameInputs = out.fixtures.length === recorded.length && out.fixtures.every(function (c, i) {
    const r = recorded[i];
    return c.id === r.id && c.proposed === r.proposed && JSON.stringify([c.scope, c.notice, c.calendar]) === JSON.stringify([r.scope, r.notice, r.calendar]);
  });
  if (!sameInputs) { failures++; console.log("DIFF replay-data.js inputs differ from fixtures.json"); }
  else console.log("   replay-data.js holds the same 38 inputs as fixtures.json");
  compare("3. JS vs Python at every slider read time (v0.4 record)", sweep, out.extra_results);
}

console.log(failures ? "FAILED: " + failures + " difference(s)" : "All checks passed");
process.exit(failures ? 1 : 0);
