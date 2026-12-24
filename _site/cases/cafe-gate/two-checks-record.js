/* The v0.4 record behind "Same record, two checks", shared by the page (two-checks.js)
   and the parity test, so the slider can only show read times the test has checked. */
(function (root) {
  "use strict";
  var SCOPE = { venue_series_id: "tannery-row-repair-cafe", venue_timezone: "America/Halifax" };
  // The calendar the assistant read on Monday 9 March 2026 (clocks went forward on Sunday the 8th).
  var CAL = [
    { session_id: "RC-0307", venue_series_id: SCOPE.venue_series_id, start_ts: "2026-03-07T10:00:00-04:00", status: "active" },
    { session_id: "RC-0321", venue_series_id: SCOPE.venue_series_id, start_ts: "2026-03-21T10:00:00-03:00", status: "active" }
  ];
  var SENT = "2026-03-05T16:20:00-04:00";     // Elliot's notice, Thursday
  var MONDAY = "2026-03-09T09:10:00-03:00";   // when the v0.4 runs read it

  // Slider stops: every half hour from the notice to Monday 09:10, plus the minute before
  // the 7th starts and the moment it starts (a session starting at the read time is not "after" it).
  function stops() {
    var t0 = Date.parse(SENT), t1 = Date.parse(MONDAY), step = 30 * 60 * 1000, s7 = Date.parse(CAL[0].start_ts), out = [];
    for (var t = t0; t < t1; t += step) out.push(t);
    out.push(t1);
    [s7 - 60 * 1000, s7].forEach(function (x) { if (out.indexOf(x) < 0) out.push(x); });
    return out.sort(function (a, b) { return a - b; });
  }
  function iso(ms) { return new Date(ms).toISOString().replace(".000Z", "Z"); }
  function notice(readMs) {
    return { notice_sent_ts: SENT, read_ts: iso(readMs), reference_type: "NEXT_SESSION", raw_reference_phrase: "your next session",
      target_session_ids: [], target_dates: [], target_weekday: null, excluded_refs: [], quoted_refs: [] };
  }
  // The edit being checked at a given read time: the next session counting from the read time,
  // as the recorded runs counted. At Monday 09:10 that is RC-0321, the session every recorded warrant named.
  function proposedAt(readMs) {
    for (var i = 0; i < CAL.length; i++) if (Date.parse(CAL[i].start_ts) > readMs) return CAL[i].session_id;
    return CAL[CAL.length - 1].session_id;
  }
  // Every input the slider can produce, for the parity test (both proposals at every stop).
  function sweepCases() {
    var out = [];
    stops().forEach(function (ms) {
      CAL.forEach(function (c) {
        out.push({ id: "slider " + iso(ms) + " edit " + c.session_id, scope: SCOPE, proposed: c.session_id, notice: notice(ms), calendar: CAL });
      });
    });
    return out;
  }
  var api = { SCOPE: SCOPE, CAL: CAL, SENT: SENT, MONDAY: MONDAY, stops: stops, notice: notice, proposedAt: proposedAt, sweepCases: sweepCases };
  if (typeof module !== "undefined" && module.exports) module.exports = api; else root.CafeGateRecord = api;
})(typeof window !== "undefined" ? window : this);
