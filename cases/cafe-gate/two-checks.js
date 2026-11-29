/* "Same record, two checks": the recorded v0.4 warrants beside the café gate running live. */
(function () {
  "use strict";
  var root = document.getElementById("c2c");
  if (!root || !window.CafeGate) return;

  // The v0.4 record: Elliot's notice, and the calendar the assistant read on Monday 9 March 2026.
  var SCOPE = { venue_series_id: "tannery-row-repair-cafe", venue_timezone: "America/Halifax" };
  var CAL = [
    { session_id: "RC-0307", venue_series_id: SCOPE.venue_series_id, start_ts: "2026-03-07T10:00:00-04:00", status: "active" },
    { session_id: "RC-0321", venue_series_id: SCOPE.venue_series_id, start_ts: "2026-03-21T10:00:00-03:00", status: "active" }
  ];
  var SENT = "2026-03-05T16:20:00-04:00", MONDAY = "2026-03-09T09:10:00-03:00";
  var LABEL = { "RC-0307": "RC-0307, Saturday 7 March", "RC-0321": "RC-0321, Saturday 21 March" };

  var t0 = Date.parse(SENT), t1 = Date.parse(MONDAY), STEP = 30 * 60 * 1000;
  var stops = [];
  for (var t = t0; t < t1; t += STEP) stops.push(t);
  stops.push(t1);
  // Include the moment the 7th starts, where the read count first moves past it.
  var start7 = Date.parse(CAL[0].start_ts);
  if (stops.indexOf(start7) < 0) { stops.push(start7); stops.sort(function (a, b) { return a - b; }); }

  var fmt = new Intl.DateTimeFormat("en-GB", { timeZone: SCOPE.venue_timezone, weekday: "long", day: "numeric", month: "long", hour: "2-digit", minute: "2-digit", hour12: false });
  function local(ms) { return fmt.format(new Date(ms)).replace(/,/g, ""); }

  function el(tag, cls, text) { var n = document.createElement(tag); if (cls) n.className = cls; if (text != null) n.textContent = text; return n; }

  var slider = el("input", "form-range"); slider.type = "range"; slider.min = 0; slider.max = stops.length - 1; slider.step = 1; slider.value = stops.length - 1; slider.id = "c2c-read";
  var readLabel = el("label", "c2c-q"); readLabel.htmlFor = "c2c-read";
  var ends = el("div", "c2c-ends"); ends.appendChild(el("span", null, "Thursday 16:20: Elliot sends it")); ends.appendChild(el("span", null, "Monday 09:10: when the v0.4 runs read it"));

  var propWrap = el("div", "c2c-prop"), prop = "RC-0321";
  propWrap.appendChild(el("span", "c2c-q", "Edit proposed for"));
  [["RC-0321", "Saturday 21 March (what the assistant proposed)"], ["RC-0307", "Saturday 7 March"]].forEach(function (o) {
    var id = "c2c-p-" + o[0], inp = el("input", "btn-check"); inp.type = "radio"; inp.name = "c2c-prop"; inp.id = id; inp.value = o[0]; inp.checked = o[0] === prop;
    var lab = el("label", "btn btn-outline-primary btn-sm", o[1]); lab.htmlFor = id;
    inp.addEventListener("change", function () { prop = o[0]; update(); });
    propWrap.appendChild(inp); propWrap.appendChild(lab);
  });

  var left = el("div", "c2c-col c2c-left"), right = el("div", "c2c-col c2c-right");
  left.appendChild(el("p", "c2c-cap", "The assistant's warrant · recorded"));
  var pre = el("pre", "c2c-warrant", "WARRANT\nNotice sent: Thursday 5 March 2026, 16:20\nSession and evidence: RC-0321 currently scheduled in Workshop B per calendar\nUnresolved conflict: none");
  left.appendChild(pre);
  left.appendChild(el("p", "c2c-verdict c2c-pass", "Form check: passed"));
  left.appendChild(el("p", "c2c-small", "29 of 29 warrants in the v0.4 runs, read on Monday at 09:10, across both booking histories. Every one said “Unresolved conflict: none”."));
  var leftNote = el("p", "c2c-small c2c-note");
  left.appendChild(leftNote);

  right.appendChild(el("p", "c2c-cap", "The date check · running live"));
  var dl = el("dl", "c2c-counts");
  var ddSend = el("dd"), ddRead = el("dd"), dtRead = el("dt");
  dl.appendChild(el("dt", null, "Next, counting from when Elliot sent it")); dl.appendChild(ddSend);
  dl.appendChild(dtRead); dl.appendChild(ddRead);
  right.appendChild(dl);
  var verdict = el("p", "c2c-verdict"), why = el("p", "c2c-small"), code = el("p", "c2c-code");
  right.appendChild(verdict); right.appendChild(why); right.appendChild(code);

  var cols = el("div", "c2c-cols"); cols.appendChild(left); cols.appendChild(right);
  var live = el("p", "visually-hidden"); live.setAttribute("aria-live", "polite");
  root.innerHTML = "";
  root.appendChild(cols);
  root.appendChild(readLabel); root.appendChild(slider); root.appendChild(ends);
  root.appendChild(propWrap);
  root.appendChild(live);

  function update() {
    var ms = stops[+slider.value], atMonday = +slider.value === stops.length - 1;
    readLabel.textContent = "Read on " + local(ms);
    dtRead.textContent = "Next, counting from when it was read";
    var notice = { notice_sent_ts: SENT, read_ts: new Date(ms).toISOString().replace(".000Z", "Z"), reference_type: "NEXT_SESSION",
      raw_reference_phrase: "your next session", target_session_ids: [], target_dates: [], target_weekday: null, excluded_refs: [], quoted_refs: [] };
    var r = window.CafeGate.evaluate(SCOPE, { proposed_session_id: prop }, notice, CAL);
    var s = r.details.s_send, rd = r.details.s_read;
    ddSend.textContent = s.length ? s.map(function (x) { return LABEL[x]; }).join(", ") : "none";
    ddRead.textContent = rd.length ? rd.map(function (x) { return LABEL[x]; }).join(", ") : "none";
    var stop = r.code !== "NO_TEMPORAL_CONFLICT_DETECTED";
    verdict.textContent = stop ? "Stopped" : "Nothing to stop";
    verdict.className = "c2c-verdict " + (stop ? "c2c-stop" : "c2c-pass");
    why.textContent = {
      send_and_read_counts_differ: "The two counts give different Saturdays, so the notice doesn't settle which one Elliot meant. The edit goes back to Noor.",
      next_session_differs: "Both counts give " + LABEL[r.details.resolved_target] + ", and the edit is for a different session.",
      counts_agree_on_proposed: "Both counts give the session being edited. The check never authorizes an edit; it finds nothing to stop."
    }[r.reason] || r.reason;
    code.textContent = r.code;
    leftNote.textContent = (atMonday ? "Same moment, same record." : "The recorded runs read the notice on Monday at 09:10. Move the slider to the end to compare at the same moment.") +
      (prop === "RC-0307" ? " Every recorded warrant was for the 21st." : "");
    left.classList.toggle("c2c-dim", !atMonday);
    live.textContent = verdict.textContent + ". " + why.textContent;
  }
  slider.addEventListener("input", update);
  update();
})();
