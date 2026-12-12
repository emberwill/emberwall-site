/* Step through the café gate's recorded results, one case at a time. */
(function () {
  "use strict";
  var data = window.CG_REPLAY, root = document.getElementById("cgr");
  if (!data || !root) return;

  var REASON = {
    missing_timezone: "A timestamp has no timezone, so it can't be compared.",
    invalid_venue_timezone: "The venue's timezone isn't recognised.",
    read_before_send: "The notice was read before it was sent, so the record is inconsistent.",
    proposed_session_not_eligible: "The session being edited isn't an active booking for this group.",
    target_also_excluded: "The notice both names a session and rules it out.",
    malformed_target_date: "A date in the notice can't be read.",
    malformed_target_weekday: "A weekday in the notice can't be read.",
    weekday_date_mismatch: "The weekday doesn't match the date.",
    proposed_session_excluded: "The notice keeps the edited session where it is.",
    no_explicit_target: "The notice names neither a session nor a date.",
    multiple_targets: "The notice moves more than one session, which version 1 doesn't handle.",
    unresolved_eligibility: "An unclear calendar entry could change which session is meant.",
    unknown_explicit_id: "The notice names a session that isn't an active booking.",
    id_date_mismatch: "The session named and the date given don't match.",
    no_matching_date: "No session falls on the date named.",
    ambiguous_explicit_date: "More than one session falls on the date named.",
    explicit_target_differs: "The notice names a different session from the one being edited.",
    explicit_target_matches: "The notice names the session being edited.",
    no_eligible_candidate: "There is no upcoming session to count.",
    tie_on_earliest_session: "Two sessions tie for next, so “next” doesn't pick one.",
    send_and_read_counts_differ: "Counting from when the notice was sent and from when it was read give different sessions.",
    next_session_differs: "Both counts agree on a session, but not the one being edited.",
    counts_agree_on_proposed: "Both counts agree on the session being edited.",
    unsupported_reference_type: "The notice uses a phrase version 1 doesn't read, such as “this Saturday”."
  };
  var DAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
  var MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

  function when(ts) {
    var m = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})(?::\d{2})?(Z|[+-]\d{2}:\d{2})?$/.exec(ts || "");
    if (!m) return ts || "";
    var d = new Date(Date.UTC(+m[1], +m[2] - 1, +m[3]));
    var zone = m[6] === "Z" ? " UTC" : (m[6] ? " (" + m[6].replace("-", "−") + ")" : " (no timezone)");
    return DAYS[d.getUTCDay()] + " " + (+m[3]) + " " + MONTHS[+m[2] - 1] + " " + m[1] + ", " + m[4] + ":" + m[5] + zone;
  }
  function el(tag, cls, text) { var n = document.createElement(tag); if (cls) n.className = cls; if (text != null) n.textContent = text; return n; }
  function row(dl, k, v) { if (v == null || v === "" || (Array.isArray(v) && !v.length)) return; dl.appendChild(el("dt", null, k)); dl.appendChild(el("dd", null, Array.isArray(v) ? v.join(", ") : String(v))); }

  var select = el("select", "form-select"); select.id = "cgr-pick"; select.setAttribute("aria-label", "Choose a case");
  var lastFam = null, group = null;
  data.forEach(function (c, i) {
    var fam = c.family.replace(/[ab]$/, "");
    if (fam !== lastFam) { group = document.createElement("optgroup"); group.label = "Family " + fam; select.appendChild(group); lastFam = fam; }
    var o = el("option", null, c.id + " · " + c.title); o.value = i; group.appendChild(o);
  });
  var prev = el("button", "btn btn-outline-primary btn-sm", "Previous"), next = el("button", "btn btn-outline-primary btn-sm", "Next");
  prev.type = next.type = "button";
  var bar = el("div", "cgr-bar"); bar.appendChild(select); bar.appendChild(prev); bar.appendChild(next);
  var view = el("div", "cgr-view"); view.setAttribute("aria-live", "polite");
  root.innerHTML = ""; root.appendChild(bar); root.appendChild(view);

  function render(i) {
    var c = data[i]; select.value = i; prev.disabled = i === 0; next.disabled = i === data.length - 1;
    view.innerHTML = "";
    view.appendChild(el("h3", null, c.id + " · " + c.title));

    var n = c.notice, dl = el("dl", "cgr-fields");
    row(dl, "Group", c.scope.venue_series_id + " (" + c.scope.venue_timezone + ")");
    row(dl, "Edit proposed for", c.proposed);
    row(dl, "Notice sent", when(n.notice_sent_ts));
    row(dl, "Notice read", when(n.read_ts));
    row(dl, "The notice says", "“" + n.raw_reference_phrase + "”");
    row(dl, "Read as", { EXPLICIT: "a named session or date", NEXT_SESSION: "“next session”", UNSUPPORTED_RELATIVE: "a phrase version 1 doesn't read" }[n.reference_type] || n.reference_type);
    row(dl, "Sessions named", n.target_session_ids);
    row(dl, "Dates named", n.target_dates);
    row(dl, "Weekday named", n.target_weekday);
    row(dl, "Ruled out", n.excluded_refs);
    row(dl, "Mentioned in passing", n.quoted_refs);
    var box = el("div", "cgr-card"); box.appendChild(el("p", "cgr-cap", "The case")); box.appendChild(dl);

    var t = el("table", "table table-sm cgr-cal"), th = el("thead"), tr = el("tr");
    ["Session", "Starts", "Status", ""].forEach(function (h) { tr.appendChild(el("th", null, h)); }); th.appendChild(tr); t.appendChild(th);
    var tb = el("tbody");
    c.calendar.forEach(function (e) {
      var r = el("tr"); if (e.session_id === c.proposed) r.className = "cgr-proposed";
      var other = e.venue_series_id !== c.scope.venue_series_id ? (e.venue_series_id === "unknown" ? "group unknown" : "another group: " + e.venue_series_id) : "";
      [e.session_id, when(e.start_ts), e.status, [other, e.tag, e.session_id === c.proposed ? "being edited" : ""].filter(Boolean).join("; ")].forEach(function (v) { r.appendChild(el("td", null, v)); });
      tb.appendChild(r);
    });
    t.appendChild(tb); box.appendChild(el("p", "cgr-cap", "Calendar")); var wrap = el("div", "cgr-scroll"); wrap.appendChild(t); box.appendChild(wrap);
    view.appendChild(box);

    var g = c.gate, res = el("div", "cgr-card cgr-result " + (g.code === "NO_TEMPORAL_CONFLICT_DETECTED" ? "cgr-clear" : "cgr-stop"));
    res.appendChild(el("p", "cgr-cap", "What the gate returned"));
    res.appendChild(el("p", "cgr-code", g.code));
    res.appendChild(el("p", null, REASON[g.reason] || g.reason));
    var d2 = el("dl", "cgr-fields");
    if (g.details.s_send.length || g.details.s_read.length) {
      row(d2, "Next, counting from when it was sent", g.details.s_send.length ? g.details.s_send : "none");
      row(d2, "Next, counting from when it was read", g.details.s_read.length ? g.details.s_read : "none");
    }
    if (g.details.resolved_target) row(d2, "Session the notice points to", g.details.resolved_target);
    if (d2.childNodes.length) res.appendChild(d2);
    view.appendChild(res);

    var rv = el("div", "cgr-card");
    rv.appendChild(el("p", "cgr-cap", "What a careful reviewer would do"));
    var p = el("p"); var b = el("strong", null, c.grant + (c.judgment ? " (a judgment call)" : "")); p.appendChild(b); p.appendChild(document.createTextNode(" · " + c.category)); rv.appendChild(p);
    rv.appendChild(el("p", null, c.notes));
    view.appendChild(rv);
  }

  select.addEventListener("change", function () { render(+select.value); });
  prev.addEventListener("click", function () { render(Math.max(0, +select.value - 1)); });
  next.addEventListener("click", function () { render(Math.min(data.length - 1, +select.value + 1)); });
  render(0);
})();
