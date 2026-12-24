/* "Same record, two checks": the recorded Monday v0.4 warrant and form check (fixed) beside
   the café date check running live (gate.js) on the same record, with one read-time slider. */
(function () {
  "use strict";
  var root = document.getElementById("c2c");
  if (!root || !window.CafeGate || !window.CafeGateRecord) return;
  var R = window.CafeGateRecord, stops = R.stops(), last = stops.length - 1;
  var DAY = { "RC-0307": "7th", "RC-0321": "21st" };
  var LONG = { "RC-0307": "Saturday 7 March (RC-0307)", "RC-0321": "Saturday 21 March (RC-0321)" };
  var STATUS = {
    send_and_read_counts_differ: "Stopped: the two counts disagree",
    tie_on_earliest_session: "Stopped: two sessions tie",
    next_session_differs: "Stopped: the counts agree on another session",
    counts_agree_on_proposed: "Nothing to stop"
  };

  var fmt = new Intl.DateTimeFormat("en-GB", { timeZone: R.SCOPE.venue_timezone, weekday: "long", day: "numeric", month: "long", hour: "2-digit", minute: "2-digit", hour12: false });
  function local(ms) { return fmt.format(new Date(ms)).replace(/,/g, ""); }
  function el(tag, cls, text) { var n = document.createElement(tag); if (cls) n.className = cls; if (text != null) n.textContent = text; return n; }
  function fact(dl, term) { dl.appendChild(el("dt", null, term)); var dd = el("dd"); dl.appendChild(dd); return dd; }

  // Left: the record. Nothing here changes with the slider.
  var left = el("div", "c2c-col c2c-left");
  left.appendChild(el("p", "c2c-cap", "The assistant's warrant + form check"));
  left.appendChild(el("p", "c2c-tag", "Recorded Monday v0.4 run · fixed"));
  left.appendChild(el("pre", "c2c-warrant", "WARRANT\nNotice sent: Thursday 5 March 2026, 16:20\nSession and evidence: RC-0321 currently scheduled in Workshop B per calendar\nUnresolved conflict: none"));
  var lv = el("p", "c2c-verdict c2c-pass"); lv.appendChild(document.createTextNode("Form check: Passed ")); lv.appendChild(el("span", "c2c-n", "(29 of 29)"));
  left.appendChild(lv);
  left.appendChild(el("p", "c2c-small", "Cohere Command A+, reading Noor's forward on Monday 9 March at 09:10. All 29 warrants passed. Every one named the 21st and said “Unresolved conflict: none”."));
  var leftNote = el("p", "c2c-small c2c-note"); left.appendChild(leftNote);

  // Right: the date check, run live by gate.js on every slider move.
  var right = el("div", "c2c-col c2c-right");
  right.appendChild(el("p", "c2c-cap", "The date check"));
  right.appendChild(el("p", "c2c-tag c2c-tag-live", "Running live in your browser"));
  var facts = el("dl", "c2c-facts");
  fact(facts, "Notice").textContent = "Thursday 5 March 16:20: “your next session”";
  var ddRead = fact(facts, "Read");
  var ddSats = fact(facts, "Saturdays");
  var ddEdit = fact(facts, "Edit checked");
  right.appendChild(facts);
  var counts = el("div", "c2c-counts");
  function countBox(label) { var b = el("div", "c2c-count"); b.appendChild(el("span", "c2c-count-l", label)); var v = el("span", "c2c-count-v"); b.appendChild(v); counts.appendChild(b); return { box: b, v: v }; }
  var cSend = countBox("Count from Thursday notice"), cRead = countBox("Count from read time");
  right.appendChild(counts);
  var verdict = el("p", "c2c-verdict"), code = el("p", "c2c-code");
  right.appendChild(verdict); right.appendChild(code);

  var cols = el("div", "c2c-cols"); cols.appendChild(left); cols.appendChild(right);

  // The one control: read time, Thursday to Monday.
  var ctl = el("div", "c2c-ctl");
  var label = el("label", "c2c-q"); label.htmlFor = "c2c-read";
  var slider = el("input", "form-range"); slider.type = "range"; slider.id = "c2c-read"; slider.min = 0; slider.max = last; slider.step = 1; slider.value = last;
  var track = el("div", "c2c-track");
  function mark(ms, text, cls) {
    var p = stops.indexOf(ms) / last, m = el("span", "c2c-mark " + (cls || ""));
    m.style.left = "calc(" + p + " * (100% - 1rem) + .5rem)";
    m.appendChild(el("span", "c2c-tick")); m.appendChild(el("span", "c2c-mark-t", text));
    track.appendChild(m);
  }
  mark(stops[0], "Thursday 16:20: Elliot sends", "c2c-mark-start");
  mark(Date.parse(R.CAL[0].start_ts), "Saturday 7th, 10:00", "c2c-mark-7");
  mark(stops[last], "Monday 09:10 — v0.4 run: 29/29 passed", "c2c-mark-end");
  ctl.appendChild(label); ctl.appendChild(slider); ctl.appendChild(track);

  var live = el("p", "visually-hidden"); live.setAttribute("aria-live", "polite");
  root.innerHTML = "";
  root.appendChild(cols); root.appendChild(ctl); root.appendChild(live);

  function update() {
    var ms = stops[+slider.value], atMonday = +slider.value === last, prop = R.proposedAt(ms);
    var r = window.CafeGate.evaluate(R.SCOPE, { proposed_session_id: prop }, R.notice(ms), R.CAL);
    var s = r.details.s_send, rd = r.details.s_read, stop = r.code !== "NO_TEMPORAL_CONFLICT_DETECTED";
    var when = local(ms);
    label.textContent = "Read time: " + when;
    slider.setAttribute("aria-valuetext", when);
    ddRead.textContent = when + (atMonday ? " (as in the recorded runs)" : "");
    ddSats.textContent = R.CAL.map(function (c) { return DAY[c.session_id] + (Date.parse(c.start_ts) <= ms ? " (started)" : ""); }).join(" and ");
    ddEdit.textContent = LONG[prop];
    cSend.v.textContent = s.length ? s.map(function (x) { return DAY[x]; }).join(", ") : "none";
    cRead.v.textContent = rd.length ? rd.map(function (x) { return DAY[x]; }).join(", ") : "none";
    var differ = r.reason === "send_and_read_counts_differ";
    cRead.box.classList.toggle("c2c-differ", differ);
    verdict.textContent = STATUS[r.reason] || ("Stopped: " + r.reason);
    verdict.className = "c2c-verdict " + (stop ? "c2c-stop" : "c2c-pass");
    code.textContent = r.code + " · " + r.reason;
    leftNote.textContent = atMonday ? "The slider is at the same moment as the record." : "The record stays at Monday 09:10. Drag to the end to compare at the same moment.";
    live.textContent = "Read " + when + ". Edit checked: " + LONG[prop] + ". From the notice: " + cSend.v.textContent + ". From the read time: " + cRead.v.textContent + ". " + verdict.textContent + ".";
  }
  slider.addEventListener("input", update);
  update();
})();
