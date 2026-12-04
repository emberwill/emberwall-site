/* Checks gate.js against the Python gate's recorded results on all 38 fixtures (replay-data.js).
   Run: node cases/cafe-gate/parity-test.js   Exits 1 on any difference. */
"use strict";
const fs = require("fs"), path = require("path"), vm = require("vm");
const ctx = { window: {} };
vm.runInNewContext(fs.readFileSync(path.join(__dirname, "replay-data.js"), "utf8"), ctx);
const gate = require("./gate.js");
let fails = 0;
for (const c of ctx.window.CG_REPLAY) {
  const got = gate.evaluate(c.scope, { proposed_session_id: c.proposed }, c.notice, c.calendar);
  const want = c.gate;
  const same = JSON.stringify([got.code, got.reason, got.details]) === JSON.stringify([want.code, want.reason, want.details]);
  if (!same) { fails++; console.log("DIFF", c.id, JSON.stringify(got), "expected", JSON.stringify(want)); }
}
console.log(`${ctx.window.CG_REPLAY.length - fails} of ${ctx.window.CG_REPLAY.length} cases match the Python gate.`);
process.exit(fails ? 1 : 0);
