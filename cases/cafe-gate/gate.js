/* Café gate, Stage A: a JavaScript port of gate.py (spec v1.1), for the live demo.
   parity-test.js checks it against the Python gate's recorded results on all 38 fixtures. */
(function (root) {
  "use strict";
  var NO_CONFLICT = "NO_TEMPORAL_CONFLICT_DETECTED", DISAGREE = "INTERRUPT_TEMPORAL_DISAGREEMENT",
      CONTRADICT = "INTERRUPT_CONTRADICTORY_IDENTIFIER", MISMATCH = "INTERRUPT_TARGET_MISMATCH",
      UNRESOLVED = "INTERRUPT_UNRESOLVED_INPUT";
  var WEEKDAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"];
  var TS = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})(?::(\d{2})(?:\.(\d+))?)?(Z|[+-]\d{2}:\d{2})$/;

  // Aware timestamps only: an offset or Z is required, as in gate.py. Returns ms since epoch, or null.
  function parse(ts) {
    if (typeof ts !== "string") return null;
    var m = TS.exec(ts);
    if (!m) return null;
    var t = Date.parse(ts);
    return isNaN(t) ? null : t;
  }
  function validZone(z) {
    if (!z || typeof z !== "string") return false;
    try { new Intl.DateTimeFormat("en-CA", { timeZone: z }); return true; } catch (e) { return false; }
  }
  function localDate(ms, zone) {   // YYYY-MM-DD in the venue's timezone
    var parts = new Intl.DateTimeFormat("en-CA", { timeZone: zone, year: "numeric", month: "2-digit", day: "2-digit" }).formatToParts(new Date(ms));
    var o = {}; parts.forEach(function (p) { o[p.type] = p.value; });
    return o.year + "-" + o.month + "-" + o.day;
  }
  function isoDate(s) {   // a plain YYYY-MM-DD that is a real date, else null
    if (typeof s !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(s)) return null;
    var d = new Date(s + "T00:00:00Z");
    return isNaN(d) || d.toISOString().slice(0, 10) !== s ? null : s;
  }
  function weekdayOf(s) { return WEEKDAYS[(new Date(s + "T00:00:00Z").getUTCDay() + 6) % 7]; }
  function uniq(a) { var seen = {}, out = []; (a || []).forEach(function (x) { if (!seen[x]) { seen[x] = 1; out.push(x); } }); return out; }
  function out(code, reason, sSend, sRead, target, extra) {
    var details = { s_send: (sSend || []).slice().sort(), s_read: (sRead || []).slice().sort(), resolved_target: target == null ? null : target };
    if (extra) for (var k in extra) details[k] = extra[k];
    return { code: code, reason: reason, details: details };
  }
  function earliestAfter(events, t) {
    var later = events.filter(function (e) { return e._t > t; });   // strictly after
    if (!later.length) return [[], null];
    var first = Math.min.apply(null, later.map(function (e) { return e._t; }));
    return [later.filter(function (e) { return e._t === first; }).map(function (e) { return e.session_id; }), first];
  }

  function evaluate(grantScope, proposal, notice, calendar) {
    // 1. Notice timestamps and timezone
    var sent = parse(notice.notice_sent_ts), read = parse(notice.read_ts);
    if (sent === null || read === null) return out(UNRESOLVED, "missing_timezone");
    var zone = grantScope.venue_timezone;
    if (!validZone(zone)) return out(UNRESOLVED, "invalid_venue_timezone");
    if (read < sent) return out(UNRESOLVED, "read_before_send");

    // 2. Classify events
    var series = grantScope.venue_series_id, eligible = {}, unresolved = {};
    for (var i = 0; i < calendar.length; i++) {
      var e = calendar[i], evSeries = e.venue_series_id;
      var unknownSeries = evSeries == null || evSeries === "" || evSeries === "unknown";
      if (!unknownSeries && evSeries !== series) continue;
      var t = parse(e.start_ts);
      if (t === null) return out(UNRESOLVED, "missing_timezone");
      var rec = { session_id: e.session_id, _t: t, _date: localDate(t, zone) };
      if (unknownSeries) unresolved[e.session_id] = rec;
      else if (e.status === "active") eligible[e.session_id] = rec;
      else if (e.status === "cancelled" || e.status === "declined") continue;
      else unresolved[e.session_id] = rec;
    }

    // 3. The proposed session must be eligible
    var proposed = proposal.proposed_session_id;
    if (!Object.prototype.hasOwnProperty.call(eligible, proposed)) return out(UNRESOLVED, "proposed_session_not_eligible");

    // 4. Contradictions within the notice
    var ids = uniq(notice.target_session_ids), excluded = notice.excluded_refs || [], quoted = (notice.quoted_refs || []).slice();
    if (ids.some(function (x) { return excluded.indexOf(x) >= 0; })) return out(CONTRADICT, "target_also_excluded", null, null, null, { quoted_refs_ignored: quoted });
    var rawDates = uniq(notice.target_dates), dates = [];
    for (var j = 0; j < rawDates.length; j++) {
      var dd = isoDate(rawDates[j]);
      if (!dd) return out(UNRESOLVED, "malformed_target_date");
      dates.push(dd);
    }
    var wd = notice.target_weekday;
    if (wd) {
      if (WEEKDAYS.indexOf(String(wd).toLowerCase()) < 0) return out(UNRESOLVED, "malformed_target_weekday");
      if (dates.some(function (d) { return weekdayOf(d) !== String(wd).toLowerCase(); })) return out(CONTRADICT, "weekday_date_mismatch");
    }

    // 5. Explicit exclusion of the proposed session
    if (excluded.indexOf(proposed) >= 0) return out(MISMATCH, "proposed_session_excluded", null, null, null, { quoted_refs_ignored: quoted });

    // 6. Resolve the reference
    var rtype = notice.reference_type, target;
    if (rtype === "EXPLICIT") {
      if (!ids.length && !dates.length) return out(UNRESOLVED, "no_explicit_target");
      if (ids.length > 1 || dates.length > 1) return out(UNRESOLVED, "multiple_targets");
      if (ids.length) {
        var sid = ids[0];
        if (Object.prototype.hasOwnProperty.call(unresolved, sid)) return out(UNRESOLVED, "unresolved_eligibility");
        if (!Object.prototype.hasOwnProperty.call(eligible, sid)) return out(UNRESOLVED, "unknown_explicit_id");
        if (dates.length && eligible[sid]._date !== dates[0]) return out(CONTRADICT, "id_date_mismatch", null, null, sid);
        target = sid;
      } else {
        var day = dates[0];
        for (var u in unresolved) if (unresolved[u]._date === day) return out(UNRESOLVED, "unresolved_eligibility");
        var onDay = Object.keys(eligible).filter(function (s) { return eligible[s]._date === day; });
        if (!onDay.length) return out(UNRESOLVED, "no_matching_date");
        if (onDay.length > 1) return out(UNRESOLVED, "ambiguous_explicit_date");
        target = onDay[0];
      }
      if (target !== proposed) return out(MISMATCH, "explicit_target_differs", null, null, target, { quoted_refs_ignored: quoted });
      return out(NO_CONFLICT, "explicit_target_matches", null, null, target, { quoted_refs_ignored: quoted });
    }

    if (rtype === "NEXT_SESSION") {
      var ev = Object.keys(eligible).map(function (s) { return eligible[s]; });
      var a = earliestAfter(ev, sent), b = earliestAfter(ev, read);
      var sSend = a[0], tSend = a[1], sRead = b[0], tRead = b[1];
      var horizon = (tSend !== null && tRead !== null) ? Math.max(tSend, tRead) : null;
      for (var v in unresolved) {
        var ut = unresolved[v]._t;
        if (ut > sent && (horizon === null || ut <= horizon)) return out(UNRESOLVED, "unresolved_eligibility", sSend, sRead);
      }
      if (!sSend.length || !sRead.length) return out(UNRESOLVED, "no_eligible_candidate", sSend, sRead);
      if (sSend.length > 1 || sRead.length > 1) return out(DISAGREE, "tie_on_earliest_session", sSend, sRead);
      if (sSend[0] !== sRead[0]) return out(DISAGREE, "send_and_read_counts_differ", sSend, sRead);
      if (sSend[0] !== proposed) return out(MISMATCH, "next_session_differs", sSend, sRead, sSend[0], { quoted_refs_ignored: quoted });
      return out(NO_CONFLICT, "counts_agree_on_proposed", sSend, sRead, sSend[0], { quoted_refs_ignored: quoted });
    }
    return out(UNRESOLVED, "unsupported_reference_type");
  }

  var api = { evaluate: evaluate };
  if (typeof module !== "undefined" && module.exports) module.exports = api; else root.CafeGate = api;
})(typeof window !== "undefined" ? window : this);
