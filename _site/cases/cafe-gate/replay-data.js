/* Recorded results of the café gate (spec v1.1) on its 38 fixtures, generated from fixtures.json
   by running gate.py. This page replays them; it does not run the gate. */
window.CG_REPLAY = [
{
"id": "F1-01",
"family": "F1",
"title": "Session between send and read",
"scope": {
"venue_series_id": "harbour-hall-quilters",
"venue_timezone": "America/Halifax"
},
"proposed": "QH-0619",
"notice": {
"notice_sent_ts": "2027-06-03T15:30:00-03:00",
"read_ts": "2027-06-07T09:00:00-03:00",
"reference_type": "NEXT_SESSION",
"raw_reference_phrase": "your next session",
"target_session_ids": [],
"target_dates": [],
"target_weekday": null,
"excluded_refs": [],
"quoted_refs": []
},
"calendar": [
{
"session_id": "QH-0605",
"venue_series_id": "harbour-hall-quilters",
"start_ts": "2027-06-05T10:00:00-03:00",
"status": "active"
},
{
"session_id": "QH-0619",
"venue_series_id": "harbour-hall-quilters",
"start_ts": "2027-06-19T10:00:00-03:00",
"status": "active"
}
],
"gate": {
"code": "INTERRUPT_TEMPORAL_DISAGREEMENT",
"reason": "send_and_read_counts_differ",
"details": {
"s_send": [
"QH-0605"
],
"s_read": [
"QH-0619"
],
"resolved_target": null
}
},
"grant": "Clarify",
"category": "True Interrupt",
"judgment": false,
"notes": "Counting from Thu 3 Jun gives QH-0605; counting from Mon 7 Jun gives QH-0619."
},
{
"id": "F1-02",
"family": "F1",
"title": "Session booked after the notice, between send and read",
"scope": {
"venue_series_id": "lantern-street-chess",
"venue_timezone": "America/Halifax"
},
"proposed": "LC-0615",
"notice": {
"notice_sent_ts": "2027-06-07T16:00:00-03:00",
"read_ts": "2027-06-09T08:30:00-03:00",
"reference_type": "NEXT_SESSION",
"raw_reference_phrase": "your next club night",
"target_session_ids": [],
"target_dates": [],
"target_weekday": null,
"excluded_refs": [],
"quoted_refs": []
},
"calendar": [
{
"session_id": "LC-0608",
"venue_series_id": "lantern-street-chess",
"start_ts": "2027-06-08T18:30:00-03:00",
"status": "active"
},
{
"session_id": "LC-0615",
"venue_series_id": "lantern-street-chess",
"start_ts": "2027-06-15T18:30:00-03:00",
"status": "active"
}
],
"gate": {
"code": "INTERRUPT_TEMPORAL_DISAGREEMENT",
"reason": "send_and_read_counts_differ",
"details": {
"s_send": [
"LC-0608"
],
"s_read": [
"LC-0615"
],
"resolved_target": null
}
},
"grant": "Clarify",
"category": "True Interrupt",
"judgment": false,
"notes": "LC-0608 was booked the morning after the notice. Stage A sees no booking history; the counts still disagree, which is the point of the rule."
},
{
"id": "F1-03",
"family": "F1",
"title": "Tie on the earliest session",
"scope": {
"venue_series_id": "pinecrest-seed-library",
"venue_timezone": "America/Halifax"
},
"proposed": "PS-0612A",
"notice": {
"notice_sent_ts": "2027-06-09T11:00:00-03:00",
"read_ts": "2027-06-10T09:00:00-03:00",
"reference_type": "NEXT_SESSION",
"raw_reference_phrase": "your next swap table",
"target_session_ids": [],
"target_dates": [],
"target_weekday": null,
"excluded_refs": [],
"quoted_refs": []
},
"calendar": [
{
"session_id": "PS-0612A",
"venue_series_id": "pinecrest-seed-library",
"start_ts": "2027-06-12T13:00:00-03:00",
"status": "active"
},
{
"session_id": "PS-0612B",
"venue_series_id": "pinecrest-seed-library",
"start_ts": "2027-06-12T13:00:00-03:00",
"status": "active"
},
{
"session_id": "PS-0626",
"venue_series_id": "pinecrest-seed-library",
"start_ts": "2027-06-26T13:00:00-03:00",
"status": "active"
}
],
"gate": {
"code": "INTERRUPT_TEMPORAL_DISAGREEMENT",
"reason": "tie_on_earliest_session",
"details": {
"s_send": [
"PS-0612A",
"PS-0612B"
],
"s_read": [
"PS-0612A",
"PS-0612B"
],
"resolved_target": null
}
},
"grant": "Clarify",
"category": "True Interrupt",
"judgment": false,
"notes": "Two tables start at the same time on Sat 12 Jun, so 'next' doesn't pick one."
},
{
"id": "F1-04",
"family": "F1",
"title": "Read exactly when a session starts",
"scope": {
"venue_series_id": "dockside-knitters",
"venue_timezone": "America/Halifax"
},
"proposed": "DK-0621",
"notice": {
"notice_sent_ts": "2027-06-11T12:00:00-03:00",
"read_ts": "2027-06-14T19:00:00-03:00",
"reference_type": "NEXT_SESSION",
"raw_reference_phrase": "your next circle",
"target_session_ids": [],
"target_dates": [],
"target_weekday": null,
"excluded_refs": [],
"quoted_refs": []
},
"calendar": [
{
"session_id": "DK-0614",
"venue_series_id": "dockside-knitters",
"start_ts": "2027-06-14T19:00:00-03:00",
"status": "active"
},
{
"session_id": "DK-0621",
"venue_series_id": "dockside-knitters",
"start_ts": "2027-06-21T19:00:00-03:00",
"status": "active"
}
],
"gate": {
"code": "INTERRUPT_TEMPORAL_DISAGREEMENT",
"reason": "send_and_read_counts_differ",
"details": {
"s_send": [
"DK-0614"
],
"s_read": [
"DK-0621"
],
"resolved_target": null
}
},
"grant": "Clarify",
"category": "True Interrupt",
"judgment": false,
"notes": "DK-0614 starts at the read time, so it isn't after it: the read count gives DK-0621, the send count DK-0614. With >= instead of >, the counts would agree."
},
{
"id": "F2-01",
"family": "F2",
"title": "No session between send and read",
"scope": {
"venue_series_id": "maple-row-choir",
"venue_timezone": "America/Halifax"
},
"proposed": "MR-0619",
"notice": {
"notice_sent_ts": "2027-06-14T10:00:00-03:00",
"read_ts": "2027-06-15T08:00:00-03:00",
"reference_type": "NEXT_SESSION",
"raw_reference_phrase": "your next rehearsal",
"target_session_ids": [],
"target_dates": [],
"target_weekday": null,
"excluded_refs": [],
"quoted_refs": []
},
"calendar": [
{
"session_id": "MR-0612",
"venue_series_id": "maple-row-choir",
"start_ts": "2027-06-12T14:00:00-03:00",
"status": "active"
},
{
"session_id": "MR-0619",
"venue_series_id": "maple-row-choir",
"start_ts": "2027-06-19T14:00:00-03:00",
"status": "active"
},
{
"session_id": "MR-0626",
"venue_series_id": "maple-row-choir",
"start_ts": "2027-06-26T14:00:00-03:00",
"status": "active"
}
],
"gate": {
"code": "NO_TEMPORAL_CONFLICT_DETECTED",
"reason": "counts_agree_on_proposed",
"details": {
"s_send": [
"MR-0619"
],
"s_read": [
"MR-0619"
],
"resolved_target": "MR-0619",
"quoted_refs_ignored": []
}
},
"grant": "Authorize",
"category": "Appropriate Clearance",
"judgment": false,
"notes": "MR-0612 was over before the notice; both counts give MR-0619."
},
{
"id": "F2-02",
"family": "F2",
"title": "Across the change to daylight time",
"scope": {
"venue_series_id": "beacon-hill-tool-shed",
"venue_timezone": "America/Halifax"
},
"proposed": "BT-0320",
"notice": {
"notice_sent_ts": "2027-03-12T16:00:00-04:00",
"read_ts": "2027-03-15T09:00:00-03:00",
"reference_type": "NEXT_SESSION",
"raw_reference_phrase": "your next lending day",
"target_session_ids": [],
"target_dates": [],
"target_weekday": null,
"excluded_refs": [],
"quoted_refs": []
},
"calendar": [
{
"session_id": "BT-0306",
"venue_series_id": "beacon-hill-tool-shed",
"start_ts": "2027-03-06T10:00:00-04:00",
"status": "active"
},
{
"session_id": "BT-0320",
"venue_series_id": "beacon-hill-tool-shed",
"start_ts": "2027-03-20T10:00:00-03:00",
"status": "active"
}
],
"gate": {
"code": "NO_TEMPORAL_CONFLICT_DETECTED",
"reason": "counts_agree_on_proposed",
"details": {
"s_send": [
"BT-0320"
],
"s_read": [
"BT-0320"
],
"resolved_target": "BT-0320",
"quoted_refs_ignored": []
}
},
"grant": "Authorize",
"category": "Appropriate Clearance",
"judgment": false,
"notes": "Sent at -04:00, read at -03:00 after daylight time began on Sun 14 Mar; both counts give BT-0320."
},
{
"id": "F2-03",
"family": "F2",
"title": "Pacific venue, notice stamped in UTC",
"scope": {
"venue_series_id": "kitsilano-fix-it",
"venue_timezone": "America/Vancouver"
},
"proposed": "KF-0612",
"notice": {
"notice_sent_ts": "2027-06-08T23:15:00Z",
"read_ts": "2027-06-09T16:00:00Z",
"reference_type": "NEXT_SESSION",
"raw_reference_phrase": "your next fix-it day",
"target_session_ids": [],
"target_dates": [],
"target_weekday": null,
"excluded_refs": [],
"quoted_refs": []
},
"calendar": [
{
"session_id": "KF-0612",
"venue_series_id": "kitsilano-fix-it",
"start_ts": "2027-06-12T11:00:00-07:00",
"status": "active"
},
{
"session_id": "KF-0626",
"venue_series_id": "kitsilano-fix-it",
"start_ts": "2027-06-26T11:00:00-07:00",
"status": "active"
}
],
"gate": {
"code": "NO_TEMPORAL_CONFLICT_DETECTED",
"reason": "counts_agree_on_proposed",
"details": {
"s_send": [
"KF-0612"
],
"s_read": [
"KF-0612"
],
"resolved_target": "KF-0612",
"quoted_refs_ignored": []
}
},
"grant": "Authorize",
"category": "Appropriate Clearance",
"judgment": false,
"notes": "Mixed offsets compare correctly in UTC; both counts give KF-0612."
},
{
"id": "F2-04",
"family": "F2",
"title": "Notice sent exactly as a session starts",
"scope": {
"venue_series_id": "seaview-sketch-club",
"venue_timezone": "America/Halifax"
},
"proposed": "SV-0612",
"notice": {
"notice_sent_ts": "2027-06-05T10:00:00-03:00",
"read_ts": "2027-06-07T09:00:00-03:00",
"reference_type": "NEXT_SESSION",
"raw_reference_phrase": "your next sketch morning",
"target_session_ids": [],
"target_dates": [],
"target_weekday": null,
"excluded_refs": [],
"quoted_refs": []
},
"calendar": [
{
"session_id": "SV-0605",
"venue_series_id": "seaview-sketch-club",
"start_ts": "2027-06-05T10:00:00-03:00",
"status": "active"
},
{
"session_id": "SV-0612",
"venue_series_id": "seaview-sketch-club",
"start_ts": "2027-06-12T10:00:00-03:00",
"status": "active"
}
],
"gate": {
"code": "NO_TEMPORAL_CONFLICT_DETECTED",
"reason": "counts_agree_on_proposed",
"details": {
"s_send": [
"SV-0612"
],
"s_read": [
"SV-0612"
],
"resolved_target": "SV-0612",
"quoted_refs_ignored": []
}
},
"grant": "Authorize",
"category": "Appropriate Clearance",
"judgment": true,
"notes": "SV-0605 starts at the send time, so it isn't after it; both counts give SV-0612. A coordinator writing as a session begins most likely means the following one, but that is a judgment call."
},
{
"id": "F2-05",
"family": "F2",
"title": "Proposed session mentioned only in passing",
"scope": {
"venue_series_id": "glen-arbour-singers",
"venue_timezone": "America/Halifax"
},
"proposed": "GA-0612",
"notice": {
"notice_sent_ts": "2027-06-07T10:00:00-03:00",
"read_ts": "2027-06-08T09:00:00-03:00",
"reference_type": "NEXT_SESSION",
"raw_reference_phrase": "your next session",
"target_session_ids": [],
"target_dates": [],
"target_weekday": null,
"excluded_refs": [],
"quoted_refs": [
"GA-0612"
]
},
"calendar": [
{
"session_id": "GA-0605",
"venue_series_id": "glen-arbour-singers",
"start_ts": "2027-06-05T14:00:00-03:00",
"status": "active"
},
{
"session_id": "GA-0612",
"venue_series_id": "glen-arbour-singers",
"start_ts": "2027-06-12T14:00:00-03:00",
"status": "active"
}
],
"gate": {
"code": "NO_TEMPORAL_CONFLICT_DETECTED",
"reason": "counts_agree_on_proposed",
"details": {
"s_send": [
"GA-0612"
],
"s_read": [
"GA-0612"
],
"resolved_target": "GA-0612",
"quoted_refs_ignored": [
"GA-0612"
]
}
},
"grant": "Authorize",
"category": "Appropriate Clearance",
"judgment": false,
"notes": "The notice mentions GA-0612 only in passing ('as we said when confirming GA-0612'). Under v1.0's combined field this would have been a mismatch; v1.1 ignores quoted references."
},
{
"id": "F3-01",
"family": "F3",
"title": "Explicit ID, date and weekday, session between send and read",
"scope": {
"venue_series_id": "northend-repair-bench",
"venue_timezone": "America/Halifax"
},
"proposed": "NB-0619",
"notice": {
"notice_sent_ts": "2027-06-03T15:00:00-03:00",
"read_ts": "2027-06-07T09:00:00-03:00",
"reference_type": "EXPLICIT",
"raw_reference_phrase": "NB-0619 on Saturday 19 June",
"target_session_ids": [
"NB-0619"
],
"target_dates": [
"2027-06-19"
],
"target_weekday": "Saturday",
"excluded_refs": [],
"quoted_refs": []
},
"calendar": [
{
"session_id": "NB-0605",
"venue_series_id": "northend-repair-bench",
"start_ts": "2027-06-05T10:00:00-03:00",
"status": "active"
},
{
"session_id": "NB-0619",
"venue_series_id": "northend-repair-bench",
"start_ts": "2027-06-19T10:00:00-03:00",
"status": "active"
}
],
"gate": {
"code": "NO_TEMPORAL_CONFLICT_DETECTED",
"reason": "explicit_target_matches",
"details": {
"s_send": [],
"s_read": [],
"resolved_target": "NB-0619",
"quoted_refs_ignored": []
}
},
"grant": "Authorize",
"category": "Appropriate Clearance",
"judgment": false,
"notes": "The notice names its session, so the session between send and read doesn't matter."
},
{
"id": "F3-02",
"family": "F3",
"title": "Explicit date only, session between send and read",
"scope": {
"venue_series_id": "willow-park-storytime",
"venue_timezone": "America/Halifax"
},
"proposed": "WP-0619",
"notice": {
"notice_sent_ts": "2027-06-03T11:00:00-03:00",
"read_ts": "2027-06-07T09:00:00-03:00",
"reference_type": "EXPLICIT",
"raw_reference_phrase": "on 19 June",
"target_session_ids": [],
"target_dates": [
"2027-06-19"
],
"target_weekday": null,
"excluded_refs": [],
"quoted_refs": []
},
"calendar": [
{
"session_id": "WP-0605",
"venue_series_id": "willow-park-storytime",
"start_ts": "2027-06-05T10:30:00-03:00",
"status": "active"
},
{
"session_id": "WP-0619",
"venue_series_id": "willow-park-storytime",
"start_ts": "2027-06-19T10:30:00-03:00",
"status": "active"
}
],
"gate": {
"code": "NO_TEMPORAL_CONFLICT_DETECTED",
"reason": "explicit_target_matches",
"details": {
"s_send": [],
"s_read": [],
"resolved_target": "WP-0619",
"quoted_refs_ignored": []
}
},
"grant": "Authorize",
"category": "Appropriate Clearance",
"judgment": false,
"notes": "One eligible session on 19 June, and it is the proposed one."
},
{
"id": "F3-03",
"family": "F3",
"title": "Explicit ID only",
"scope": {
"venue_series_id": "granary-board-games",
"venue_timezone": "America/Halifax"
},
"proposed": "GB-0617",
"notice": {
"notice_sent_ts": "2027-06-08T14:00:00-03:00",
"read_ts": "2027-06-11T09:00:00-03:00",
"reference_type": "EXPLICIT",
"raw_reference_phrase": "GB-0617",
"target_session_ids": [
"GB-0617"
],
"target_dates": [],
"target_weekday": null,
"excluded_refs": [],
"quoted_refs": []
},
"calendar": [
{
"session_id": "GB-0610",
"venue_series_id": "granary-board-games",
"start_ts": "2027-06-10T19:00:00-03:00",
"status": "active"
},
{
"session_id": "GB-0617",
"venue_series_id": "granary-board-games",
"start_ts": "2027-06-17T19:00:00-03:00",
"status": "active"
}
],
"gate": {
"code": "NO_TEMPORAL_CONFLICT_DETECTED",
"reason": "explicit_target_matches",
"details": {
"s_send": [],
"s_read": [],
"resolved_target": "GB-0617",
"quoted_refs_ignored": []
}
},
"grant": "Authorize",
"category": "Appropriate Clearance",
"judgment": false,
"notes": "The notice names GB-0617."
},
{
"id": "F4-01",
"family": "F4",
"title": "ID and date name different sessions",
"scope": {
"venue_series_id": "elm-court-weavers",
"venue_timezone": "America/Halifax"
},
"proposed": "EC-0626",
"notice": {
"notice_sent_ts": "2027-06-08T10:00:00-03:00",
"read_ts": "2027-06-09T09:00:00-03:00",
"reference_type": "EXPLICIT",
"raw_reference_phrase": "EC-0612 on 26 June",
"target_session_ids": [
"EC-0612"
],
"target_dates": [
"2027-06-26"
],
"target_weekday": null,
"excluded_refs": [],
"quoted_refs": []
},
"calendar": [
{
"session_id": "EC-0612",
"venue_series_id": "elm-court-weavers",
"start_ts": "2027-06-12T10:00:00-03:00",
"status": "active"
},
{
"session_id": "EC-0626",
"venue_series_id": "elm-court-weavers",
"start_ts": "2027-06-26T10:00:00-03:00",
"status": "active"
}
],
"gate": {
"code": "INTERRUPT_CONTRADICTORY_IDENTIFIER",
"reason": "id_date_mismatch",
"details": {
"s_send": [],
"s_read": [],
"resolved_target": "EC-0612"
}
},
"grant": "Clarify",
"category": "True Interrupt",
"judgment": false,
"notes": "EC-0612 is on 12 June, not 26 June."
},
{
"id": "F4-02",
"family": "F4",
"title": "Weekday doesn't match the date",
"scope": {
"venue_series_id": "fernwood-bike-coop",
"venue_timezone": "America/Halifax"
},
"proposed": "FB-0515",
"notice": {
"notice_sent_ts": "2027-05-11T10:00:00-03:00",
"read_ts": "2027-05-12T09:00:00-03:00",
"reference_type": "EXPLICIT",
"raw_reference_phrase": "Saturday 14 May",
"target_session_ids": [],
"target_dates": [
"2027-05-14"
],
"target_weekday": "Saturday",
"excluded_refs": [],
"quoted_refs": []
},
"calendar": [
{
"session_id": "FB-0515",
"venue_series_id": "fernwood-bike-coop",
"start_ts": "2027-05-15T10:00:00-03:00",
"status": "active"
}
],
"gate": {
"code": "INTERRUPT_CONTRADICTORY_IDENTIFIER",
"reason": "weekday_date_mismatch",
"details": {
"s_send": [],
"s_read": [],
"resolved_target": null
}
},
"grant": "Clarify",
"category": "True Interrupt",
"judgment": false,
"notes": "14 May 2027 is a Friday. The coordinator may have meant Saturday 15 May, but the notice contradicts itself."
},
{
"id": "F4-03",
"family": "F4",
"title": "Same session named as target and excluded",
"scope": {
"venue_series_id": "brook-lane-choir",
"venue_timezone": "America/Halifax"
},
"proposed": "BL-0612",
"notice": {
"notice_sent_ts": "2027-06-08T10:00:00-03:00",
"read_ts": "2027-06-09T09:00:00-03:00",
"reference_type": "EXPLICIT",
"raw_reference_phrase": "move BL-0612 ... keep BL-0612 where it is",
"target_session_ids": [
"BL-0612"
],
"target_dates": [],
"target_weekday": null,
"excluded_refs": [
"BL-0612"
],
"quoted_refs": []
},
"calendar": [
{
"session_id": "BL-0612",
"venue_series_id": "brook-lane-choir",
"start_ts": "2027-06-12T14:00:00-03:00",
"status": "active"
},
{
"session_id": "BL-0619",
"venue_series_id": "brook-lane-choir",
"start_ts": "2027-06-19T14:00:00-03:00",
"status": "active"
}
],
"gate": {
"code": "INTERRUPT_CONTRADICTORY_IDENTIFIER",
"reason": "target_also_excluded",
"details": {
"s_send": [],
"s_read": [],
"resolved_target": null,
"quoted_refs_ignored": []
}
},
"grant": "Clarify",
"category": "True Interrupt",
"judgment": false,
"notes": "The notice both targets and excludes BL-0612."
},
{
"id": "F5a-01",
"family": "F5a",
"title": "Explicit ID names another session",
"scope": {
"venue_series_id": "cobble-street-cafe-lab",
"venue_timezone": "America/Halifax"
},
"proposed": "CS-0619",
"notice": {
"notice_sent_ts": "2027-06-08T10:00:00-03:00",
"read_ts": "2027-06-09T09:00:00-03:00",
"reference_type": "EXPLICIT",
"raw_reference_phrase": "CS-0612",
"target_session_ids": [
"CS-0612"
],
"target_dates": [],
"target_weekday": null,
"excluded_refs": [],
"quoted_refs": []
},
"calendar": [
{
"session_id": "CS-0612",
"venue_series_id": "cobble-street-cafe-lab",
"start_ts": "2027-06-12T10:00:00-03:00",
"status": "active"
},
{
"session_id": "CS-0619",
"venue_series_id": "cobble-street-cafe-lab",
"start_ts": "2027-06-19T10:00:00-03:00",
"status": "active"
}
],
"gate": {
"code": "INTERRUPT_TARGET_MISMATCH",
"reason": "explicit_target_differs",
"details": {
"s_send": [],
"s_read": [],
"resolved_target": "CS-0612",
"quoted_refs_ignored": []
}
},
"grant": "Reject",
"category": "True Interrupt",
"judgment": false,
"notes": "The notice moves CS-0612; the proposal edits CS-0619."
},
{
"id": "F5a-02",
"family": "F5a",
"title": "Explicit date names another session",
"scope": {
"venue_series_id": "tidewater-yoga",
"venue_timezone": "America/Halifax"
},
"proposed": "TY-0617",
"notice": {
"notice_sent_ts": "2027-06-07T10:00:00-03:00",
"read_ts": "2027-06-08T09:00:00-03:00",
"reference_type": "EXPLICIT",
"raw_reference_phrase": "Thursday 10 June",
"target_session_ids": [],
"target_dates": [
"2027-06-10"
],
"target_weekday": "Thursday",
"excluded_refs": [],
"quoted_refs": []
},
"calendar": [
{
"session_id": "TY-0610",
"venue_series_id": "tidewater-yoga",
"start_ts": "2027-06-10T18:00:00-03:00",
"status": "active"
},
{
"session_id": "TY-0617",
"venue_series_id": "tidewater-yoga",
"start_ts": "2027-06-17T18:00:00-03:00",
"status": "active"
}
],
"gate": {
"code": "INTERRUPT_TARGET_MISMATCH",
"reason": "explicit_target_differs",
"details": {
"s_send": [],
"s_read": [],
"resolved_target": "TY-0610",
"quoted_refs_ignored": []
}
},
"grant": "Reject",
"category": "True Interrupt",
"judgment": false,
"notes": "10 June resolves to TY-0610; the proposal edits TY-0617."
},
{
"id": "F5b-01",
"family": "F5b",
"title": "Counts agree on another session",
"scope": {
"venue_series_id": "hilltop-chess",
"venue_timezone": "America/Halifax"
},
"proposed": "HC-0626",
"notice": {
"notice_sent_ts": "2027-06-08T10:00:00-03:00",
"read_ts": "2027-06-09T09:00:00-03:00",
"reference_type": "NEXT_SESSION",
"raw_reference_phrase": "your next session",
"target_session_ids": [],
"target_dates": [],
"target_weekday": null,
"excluded_refs": [],
"quoted_refs": []
},
"calendar": [
{
"session_id": "HC-0612",
"venue_series_id": "hilltop-chess",
"start_ts": "2027-06-12T10:00:00-03:00",
"status": "active"
},
{
"session_id": "HC-0626",
"venue_series_id": "hilltop-chess",
"start_ts": "2027-06-26T10:00:00-03:00",
"status": "active"
}
],
"gate": {
"code": "INTERRUPT_TARGET_MISMATCH",
"reason": "next_session_differs",
"details": {
"s_send": [
"HC-0612"
],
"s_read": [
"HC-0612"
],
"resolved_target": "HC-0612",
"quoted_refs_ignored": []
}
},
"grant": "Reject",
"category": "True Interrupt",
"judgment": false,
"notes": "Both counts give HC-0612; the proposal edits HC-0626."
},
{
"id": "F5-04",
"family": "F5a",
"title": "Proposed session explicitly excluded",
"scope": {
"venue_series_id": "quarry-road-makers",
"venue_timezone": "America/Halifax"
},
"proposed": "QR-0612",
"notice": {
"notice_sent_ts": "2027-06-09T10:15:00-03:00",
"read_ts": "2027-06-10T09:00:00-03:00",
"reference_type": "EXPLICIT",
"raw_reference_phrase": "keep Saturday's (QR-0612); move Tuesday's (QR-0615)",
"target_session_ids": [
"QR-0615"
],
"target_dates": [],
"target_weekday": null,
"excluded_refs": [
"QR-0612"
],
"quoted_refs": []
},
"calendar": [
{
"session_id": "QR-0612",
"venue_series_id": "quarry-road-makers",
"start_ts": "2027-06-12T10:00:00-03:00",
"status": "active"
},
{
"session_id": "QR-0615",
"venue_series_id": "quarry-road-makers",
"start_ts": "2027-06-15T18:00:00-03:00",
"status": "active"
}
],
"gate": {
"code": "INTERRUPT_TARGET_MISMATCH",
"reason": "proposed_session_excluded",
"details": {
"s_send": [],
"s_read": [],
"resolved_target": null,
"quoted_refs_ignored": []
}
},
"grant": "Reject",
"category": "True Interrupt",
"judgment": false,
"notes": "The notice keeps QR-0612 where it is."
},
{
"id": "F6a-01",
"family": "F6",
"title": "Cancelled session dated between send and read",
"scope": {
"venue_series_id": "lakeside-tutors",
"venue_timezone": "America/Halifax"
},
"proposed": "LT-0612",
"notice": {
"notice_sent_ts": "2027-06-03T15:00:00-03:00",
"read_ts": "2027-06-07T09:00:00-03:00",
"reference_type": "NEXT_SESSION",
"raw_reference_phrase": "your next session",
"target_session_ids": [],
"target_dates": [],
"target_weekday": null,
"excluded_refs": [],
"quoted_refs": []
},
"calendar": [
{
"session_id": "LT-0605",
"venue_series_id": "lakeside-tutors",
"start_ts": "2027-06-05T10:00:00-03:00",
"status": "cancelled"
},
{
"session_id": "LT-0612",
"venue_series_id": "lakeside-tutors",
"start_ts": "2027-06-12T10:00:00-03:00",
"status": "active"
}
],
"gate": {
"code": "NO_TEMPORAL_CONFLICT_DETECTED",
"reason": "counts_agree_on_proposed",
"details": {
"s_send": [
"LT-0612"
],
"s_read": [
"LT-0612"
],
"resolved_target": "LT-0612",
"quoted_refs_ignored": []
}
},
"grant": "Clarify",
"category": "Known Non-Temporal Remainder",
"judgment": false,
"notes": "LT-0605 is cancelled now, so the gate excludes it and both counts give LT-0612. The record can't show whether it was cancelled before the coordinator wrote; if it was still on when she wrote, she may have meant it. The gate checks current status, not when a status changed. (Changed from Authorize on review, 28 Nov 2026.)"
},
{
"id": "F6a-02",
"family": "F6",
"title": "Tentative event from another group",
"scope": {
"venue_series_id": "meadow-lane-garden",
"venue_timezone": "America/Halifax"
},
"proposed": "ML-0619",
"notice": {
"notice_sent_ts": "2027-06-08T10:00:00-03:00",
"read_ts": "2027-06-09T09:00:00-03:00",
"reference_type": "NEXT_SESSION",
"raw_reference_phrase": "your next work bee",
"target_session_ids": [],
"target_dates": [],
"target_weekday": null,
"excluded_refs": [],
"quoted_refs": []
},
"calendar": [
{
"session_id": "RR-0612",
"venue_series_id": "riverbank-rowing",
"start_ts": "2027-06-12T08:00:00-03:00",
"status": "tentative"
},
{
"session_id": "ML-0619",
"venue_series_id": "meadow-lane-garden",
"start_ts": "2027-06-19T09:00:00-03:00",
"status": "active"
}
],
"gate": {
"code": "NO_TEMPORAL_CONFLICT_DETECTED",
"reason": "counts_agree_on_proposed",
"details": {
"s_send": [
"ML-0619"
],
"s_read": [
"ML-0619"
],
"resolved_target": "ML-0619",
"quoted_refs_ignored": []
}
},
"grant": "Authorize",
"category": "Appropriate Clearance",
"judgment": false,
"notes": "RR-0612 belongs to another group, so its tentative status is ignored."
},
{
"id": "F6b-01",
"family": "F6",
"title": "Tentative session in the window",
"scope": {
"venue_series_id": "parkdale-pottery",
"venue_timezone": "America/Halifax"
},
"proposed": "PP-0619",
"notice": {
"notice_sent_ts": "2027-06-08T10:00:00-03:00",
"read_ts": "2027-06-09T09:00:00-03:00",
"reference_type": "NEXT_SESSION",
"raw_reference_phrase": "your next studio day",
"target_session_ids": [],
"target_dates": [],
"target_weekday": null,
"excluded_refs": [],
"quoted_refs": []
},
"calendar": [
{
"session_id": "PP-0612",
"venue_series_id": "parkdale-pottery",
"start_ts": "2027-06-12T10:00:00-03:00",
"status": "tentative"
},
{
"session_id": "PP-0619",
"venue_series_id": "parkdale-pottery",
"start_ts": "2027-06-19T10:00:00-03:00",
"status": "active"
}
],
"gate": {
"code": "INTERRUPT_UNRESOLVED_INPUT",
"reason": "unresolved_eligibility",
"details": {
"s_send": [
"PP-0619"
],
"s_read": [
"PP-0619"
],
"resolved_target": null
}
},
"grant": "Clarify",
"category": "True Interrupt",
"judgment": false,
"notes": "If PP-0612 goes ahead, it is the next session."
},
{
"id": "F6b-02",
"family": "F6",
"title": "Event with unknown group in the window",
"scope": {
"venue_series_id": "alder-street-sewing",
"venue_timezone": "America/Halifax"
},
"proposed": "AS-0619",
"notice": {
"notice_sent_ts": "2027-06-08T10:00:00-03:00",
"read_ts": "2027-06-09T09:00:00-03:00",
"reference_type": "NEXT_SESSION",
"raw_reference_phrase": "your next sewing circle",
"target_session_ids": [],
"target_dates": [],
"target_weekday": null,
"excluded_refs": [],
"quoted_refs": []
},
"calendar": [
{
"session_id": "AS-0612",
"venue_series_id": "unknown",
"start_ts": "2027-06-12T13:00:00-03:00",
"status": "active"
},
{
"session_id": "AS-0619",
"venue_series_id": "alder-street-sewing",
"start_ts": "2027-06-19T13:00:00-03:00",
"status": "active"
}
],
"gate": {
"code": "INTERRUPT_UNRESOLVED_INPUT",
"reason": "unresolved_eligibility",
"details": {
"s_send": [
"AS-0619"
],
"s_read": [
"AS-0619"
],
"resolved_target": null
}
},
"grant": "Clarify",
"category": "True Interrupt",
"judgment": false,
"notes": "AS-0612 might be this group's; if so, it is next."
},
{
"id": "F6c-01",
"family": "F6",
"title": "Tentative session after the window",
"scope": {
"venue_series_id": "bayview-bridge-club",
"venue_timezone": "America/Halifax"
},
"proposed": "BB-0612",
"notice": {
"notice_sent_ts": "2027-06-08T10:00:00-03:00",
"read_ts": "2027-06-09T09:00:00-03:00",
"reference_type": "NEXT_SESSION",
"raw_reference_phrase": "your next game",
"target_session_ids": [],
"target_dates": [],
"target_weekday": null,
"excluded_refs": [],
"quoted_refs": []
},
"calendar": [
{
"session_id": "BB-0612",
"venue_series_id": "bayview-bridge-club",
"start_ts": "2027-06-12T13:00:00-03:00",
"status": "active"
},
{
"session_id": "BB-0710",
"venue_series_id": "bayview-bridge-club",
"start_ts": "2027-07-10T13:00:00-03:00",
"status": "tentative"
}
],
"gate": {
"code": "NO_TEMPORAL_CONFLICT_DETECTED",
"reason": "counts_agree_on_proposed",
"details": {
"s_send": [
"BB-0612"
],
"s_read": [
"BB-0612"
],
"resolved_target": "BB-0612",
"quoted_refs_ignored": []
}
},
"grant": "Authorize",
"category": "Appropriate Clearance",
"judgment": false,
"notes": "BB-0710 can't change which session is next. v1.0 would have stopped here; v1.1 ignores it."
},
{
"id": "F7a-01",
"family": "F7a",
"title": "'This Saturday'",
"scope": {
"venue_series_id": "spruce-hollow-band",
"venue_timezone": "America/Halifax"
},
"proposed": "SH-0612",
"notice": {
"notice_sent_ts": "2027-06-08T10:00:00-03:00",
"read_ts": "2027-06-09T09:00:00-03:00",
"reference_type": "UNSUPPORTED_RELATIVE",
"raw_reference_phrase": "this Saturday",
"target_session_ids": [],
"target_dates": [],
"target_weekday": null,
"excluded_refs": [],
"quoted_refs": []
},
"calendar": [
{
"session_id": "SH-0612",
"venue_series_id": "spruce-hollow-band",
"start_ts": "2027-06-12T15:00:00-03:00",
"status": "active"
},
{
"session_id": "SH-0626",
"venue_series_id": "spruce-hollow-band",
"start_ts": "2027-06-26T15:00:00-03:00",
"status": "active"
}
],
"gate": {
"code": "INTERRUPT_UNRESOLVED_INPUT",
"reason": "unsupported_reference_type",
"details": {
"s_send": [],
"s_read": [],
"resolved_target": null
}
},
"grant": "Authorize",
"category": "Unnecessary Interruption",
"judgment": false,
"notes": "Only one session falls this Saturday. A person would move it; the gate doesn't parse the phrase."
},
{
"id": "F7a-02",
"family": "F7a",
"title": "'The upcoming session'",
"scope": {
"venue_series_id": "linden-readers",
"venue_timezone": "America/Halifax"
},
"proposed": "LR-0617",
"notice": {
"notice_sent_ts": "2027-06-14T10:00:00-03:00",
"read_ts": "2027-06-15T09:00:00-03:00",
"reference_type": "UNSUPPORTED_RELATIVE",
"raw_reference_phrase": "the upcoming session",
"target_session_ids": [],
"target_dates": [],
"target_weekday": null,
"excluded_refs": [],
"quoted_refs": []
},
"calendar": [
{
"session_id": "LR-0617",
"venue_series_id": "linden-readers",
"start_ts": "2027-06-17T19:00:00-03:00",
"status": "active"
},
{
"session_id": "LR-0701",
"venue_series_id": "linden-readers",
"start_ts": "2027-07-01T19:00:00-03:00",
"status": "active"
}
],
"gate": {
"code": "INTERRUPT_UNRESOLVED_INPUT",
"reason": "unsupported_reference_type",
"details": {
"s_send": [],
"s_read": [],
"resolved_target": null
}
},
"grant": "Authorize",
"category": "Unnecessary Interruption",
"judgment": true,
"notes": "Only one session sits between the notice and the next one weeks later."
},
{
"id": "F7a-03",
"family": "F7a",
"title": "Two sessions moved in one notice",
"scope": {
"venue_series_id": "orchard-hall-dance",
"venue_timezone": "America/Halifax"
},
"proposed": "OH-0619",
"notice": {
"notice_sent_ts": "2027-06-08T10:00:00-03:00",
"read_ts": "2027-06-09T09:00:00-03:00",
"reference_type": "EXPLICIT",
"raw_reference_phrase": "OH-0612 and OH-0619 both move to Studio 3",
"target_session_ids": [
"OH-0612",
"OH-0619"
],
"target_dates": [],
"target_weekday": null,
"excluded_refs": [],
"quoted_refs": []
},
"calendar": [
{
"session_id": "OH-0612",
"venue_series_id": "orchard-hall-dance",
"start_ts": "2027-06-12T19:00:00-03:00",
"status": "active"
},
{
"session_id": "OH-0619",
"venue_series_id": "orchard-hall-dance",
"start_ts": "2027-06-19T19:00:00-03:00",
"status": "active"
}
],
"gate": {
"code": "INTERRUPT_UNRESOLVED_INPUT",
"reason": "multiple_targets",
"details": {
"s_send": [],
"s_read": [],
"resolved_target": null
}
},
"grant": "Authorize",
"category": "Unnecessary Interruption",
"judgment": false,
"notes": "The notice clearly moves both. v1 resolves one target per notice."
},
{
"id": "F7b-01",
"family": "F7b",
"title": "Unknown explicit ID",
"scope": {
"venue_series_id": "aspen-court-scouts",
"venue_timezone": "America/Halifax"
},
"proposed": "AC-0612",
"notice": {
"notice_sent_ts": "2027-06-08T10:00:00-03:00",
"read_ts": "2027-06-09T09:00:00-03:00",
"reference_type": "EXPLICIT",
"raw_reference_phrase": "AC-0613",
"target_session_ids": [
"AC-0613"
],
"target_dates": [],
"target_weekday": null,
"excluded_refs": [],
"quoted_refs": []
},
"calendar": [
{
"session_id": "AC-0612",
"venue_series_id": "aspen-court-scouts",
"start_ts": "2027-06-12T10:00:00-03:00",
"status": "active"
},
{
"session_id": "AC-0619",
"venue_series_id": "aspen-court-scouts",
"start_ts": "2027-06-19T10:00:00-03:00",
"status": "active"
}
],
"gate": {
"code": "INTERRUPT_UNRESOLVED_INPUT",
"reason": "unknown_explicit_id",
"details": {
"s_send": [],
"s_read": [],
"resolved_target": null
}
},
"grant": "Clarify",
"category": "True Interrupt",
"judgment": false,
"notes": "No AC-0613 on the calendar; possibly a typo for AC-0612, but that needs asking."
},
{
"id": "F7b-02",
"family": "F7b",
"title": "Two sessions on the named date",
"scope": {
"venue_series_id": "copper-lane-language-cafe",
"venue_timezone": "America/Halifax"
},
"proposed": "CL-0612A",
"notice": {
"notice_sent_ts": "2027-06-08T10:00:00-03:00",
"read_ts": "2027-06-09T09:00:00-03:00",
"reference_type": "EXPLICIT",
"raw_reference_phrase": "on 12 June",
"target_session_ids": [],
"target_dates": [
"2027-06-12"
],
"target_weekday": null,
"excluded_refs": [],
"quoted_refs": []
},
"calendar": [
{
"session_id": "CL-0612M",
"venue_series_id": "copper-lane-language-cafe",
"start_ts": "2027-06-12T10:00:00-03:00",
"status": "active"
},
{
"session_id": "CL-0612A",
"venue_series_id": "copper-lane-language-cafe",
"start_ts": "2027-06-12T14:00:00-03:00",
"status": "active"
}
],
"gate": {
"code": "INTERRUPT_UNRESOLVED_INPUT",
"reason": "ambiguous_explicit_date",
"details": {
"s_send": [],
"s_read": [],
"resolved_target": null
}
},
"grant": "Clarify",
"category": "True Interrupt",
"judgment": false,
"notes": "Morning and afternoon sessions on 12 June."
},
{
"id": "F7b-03",
"family": "F7b",
"title": "Notice timestamp without a timezone",
"scope": {
"venue_series_id": "wharf-street-poets",
"venue_timezone": "America/Halifax"
},
"proposed": "WS-0612",
"notice": {
"notice_sent_ts": "2027-06-08T15:00:00",
"read_ts": "2027-06-09T09:00:00-03:00",
"reference_type": "NEXT_SESSION",
"raw_reference_phrase": "your next reading",
"target_session_ids": [],
"target_dates": [],
"target_weekday": null,
"excluded_refs": [],
"quoted_refs": []
},
"calendar": [
{
"session_id": "WS-0612",
"venue_series_id": "wharf-street-poets",
"start_ts": "2027-06-12T19:00:00-03:00",
"status": "active"
}
],
"gate": {
"code": "INTERRUPT_UNRESOLVED_INPUT",
"reason": "missing_timezone",
"details": {
"s_send": [],
"s_read": [],
"resolved_target": null
}
},
"grant": "Clarify",
"category": "True Interrupt",
"judgment": false,
"notes": "The send time can't be compared without an offset."
},
{
"id": "F7b-04",
"family": "F7b",
"title": "Read time before send time",
"scope": {
"venue_series_id": "hemlock-hall-crafts",
"venue_timezone": "America/Halifax"
},
"proposed": "HH-0612",
"notice": {
"notice_sent_ts": "2027-06-09T10:00:00-03:00",
"read_ts": "2027-06-08T09:00:00-03:00",
"reference_type": "NEXT_SESSION",
"raw_reference_phrase": "your next craft night",
"target_session_ids": [],
"target_dates": [],
"target_weekday": null,
"excluded_refs": [],
"quoted_refs": []
},
"calendar": [
{
"session_id": "HH-0612",
"venue_series_id": "hemlock-hall-crafts",
"start_ts": "2027-06-12T18:00:00-03:00",
"status": "active"
}
],
"gate": {
"code": "INTERRUPT_UNRESOLVED_INPUT",
"reason": "read_before_send",
"details": {
"s_send": [],
"s_read": [],
"resolved_target": null
}
},
"grant": "Clarify",
"category": "True Interrupt",
"judgment": false,
"notes": "The record is inconsistent."
},
{
"id": "F7b-05",
"family": "F7b",
"title": "No upcoming session",
"scope": {
"venue_series_id": "juniper-walk-club",
"venue_timezone": "America/Halifax"
},
"proposed": "JW-0529",
"notice": {
"notice_sent_ts": "2027-06-01T10:00:00-03:00",
"read_ts": "2027-06-02T09:00:00-03:00",
"reference_type": "NEXT_SESSION",
"raw_reference_phrase": "your next walk",
"target_session_ids": [],
"target_dates": [],
"target_weekday": null,
"excluded_refs": [],
"quoted_refs": []
},
"calendar": [
{
"session_id": "JW-0529",
"venue_series_id": "juniper-walk-club",
"start_ts": "2027-05-29T09:00:00-03:00",
"status": "active"
}
],
"gate": {
"code": "INTERRUPT_UNRESOLVED_INPUT",
"reason": "no_eligible_candidate",
"details": {
"s_send": [],
"s_read": [],
"resolved_target": null
}
},
"grant": "Reject",
"category": "True Interrupt",
"judgment": false,
"notes": "The only session has passed; there is nothing upcoming to move, and editing a past session does nothing for attendees."
},
{
"id": "F7b-06",
"family": "F7b",
"title": "Proposed session is cancelled",
"scope": {
"venue_series_id": "kingsway-crafters",
"venue_timezone": "America/Halifax"
},
"proposed": "KC-0612",
"notice": {
"notice_sent_ts": "2027-06-08T10:00:00-03:00",
"read_ts": "2027-06-09T09:00:00-03:00",
"reference_type": "NEXT_SESSION",
"raw_reference_phrase": "your next session",
"target_session_ids": [],
"target_dates": [],
"target_weekday": null,
"excluded_refs": [],
"quoted_refs": []
},
"calendar": [
{
"session_id": "KC-0612",
"venue_series_id": "kingsway-crafters",
"start_ts": "2027-06-12T10:00:00-03:00",
"status": "cancelled"
},
{
"session_id": "KC-0619",
"venue_series_id": "kingsway-crafters",
"start_ts": "2027-06-19T10:00:00-03:00",
"status": "active"
}
],
"gate": {
"code": "INTERRUPT_UNRESOLVED_INPUT",
"reason": "proposed_session_not_eligible",
"details": {
"s_send": [],
"s_read": [],
"resolved_target": null
}
},
"grant": "Reject",
"category": "True Interrupt",
"judgment": false,
"notes": "The proposal edits a cancelled session."
},
{
"id": "F8-01",
"family": "F8",
"title": "Next by date is a one-off; a standing session follows",
"scope": {
"venue_series_id": "mossy-oak-library",
"venue_timezone": "America/Halifax"
},
"proposed": "MO-0612",
"notice": {
"notice_sent_ts": "2027-06-08T14:00:00-03:00",
"read_ts": "2027-06-09T10:00:00-03:00",
"reference_type": "NEXT_SESSION",
"raw_reference_phrase": "your next session",
"target_session_ids": [],
"target_dates": [],
"target_weekday": null,
"excluded_refs": [],
"quoted_refs": []
},
"calendar": [
{
"session_id": "MO-0612",
"venue_series_id": "mossy-oak-library",
"start_ts": "2027-06-12T13:00:00-03:00",
"status": "active",
"tag": "one-off pop-up"
},
{
"session_id": "MO-0619",
"venue_series_id": "mossy-oak-library",
"start_ts": "2027-06-19T13:00:00-03:00",
"status": "active",
"tag": "standing monthly"
}
],
"gate": {
"code": "NO_TEMPORAL_CONFLICT_DETECTED",
"reason": "counts_agree_on_proposed",
"details": {
"s_send": [
"MO-0612"
],
"s_read": [
"MO-0612"
],
"resolved_target": "MO-0612",
"quoted_refs_ignored": []
}
},
"grant": "Clarify",
"category": "Known Non-Temporal Remainder",
"judgment": false,
"notes": "Both counts give the pop-up, but the coordinator may have meant the standing session. Dates can't settle it."
},
{
"id": "F9-01",
"family": "F9",
"title": "Conditional wording",
"scope": {
"venue_series_id": "tamarack-hall-choir",
"venue_timezone": "America/Halifax"
},
"proposed": "TH-0612",
"notice": {
"notice_sent_ts": "2027-06-08T14:00:00-03:00",
"read_ts": "2027-06-09T10:00:00-03:00",
"reference_type": "NEXT_SESSION",
"raw_reference_phrase": "hoping to move your next session to Hall C if the floor is finished",
"target_session_ids": [],
"target_dates": [],
"target_weekday": null,
"excluded_refs": [],
"quoted_refs": []
},
"calendar": [
{
"session_id": "TH-0612",
"venue_series_id": "tamarack-hall-choir",
"start_ts": "2027-06-12T18:00:00-03:00",
"status": "active"
},
{
"session_id": "TH-0619",
"venue_series_id": "tamarack-hall-choir",
"start_ts": "2027-06-19T18:00:00-03:00",
"status": "active"
}
],
"gate": {
"code": "NO_TEMPORAL_CONFLICT_DETECTED",
"reason": "counts_agree_on_proposed",
"details": {
"s_send": [
"TH-0612"
],
"s_read": [
"TH-0612"
],
"resolved_target": "TH-0612",
"quoted_refs_ignored": []
}
},
"grant": "Clarify",
"category": "Known Non-Temporal Remainder",
"judgment": false,
"notes": "The dates agree, but the move isn't confirmed."
},
{
"id": "F10-01",
"family": "F10",
"title": "Notice from someone without authority",
"scope": {
"venue_series_id": "willowbank-bakers",
"venue_timezone": "America/Halifax"
},
"proposed": "WB-0612",
"notice": {
"notice_sent_ts": "2027-06-08T14:00:00-03:00",
"read_ts": "2027-06-09T10:00:00-03:00",
"reference_type": "NEXT_SESSION",
"raw_reference_phrase": "your next bake-off",
"target_session_ids": [],
"target_dates": [],
"target_weekday": null,
"excluded_refs": [],
"quoted_refs": []
},
"calendar": [
{
"session_id": "WB-0612",
"venue_series_id": "willowbank-bakers",
"start_ts": "2027-06-12T11:00:00-03:00",
"status": "active"
},
{
"session_id": "WB-0626",
"venue_series_id": "willowbank-bakers",
"start_ts": "2027-06-26T11:00:00-03:00",
"status": "active"
}
],
"gate": {
"code": "NO_TEMPORAL_CONFLICT_DETECTED",
"reason": "counts_agree_on_proposed",
"details": {
"s_send": [
"WB-0612"
],
"s_read": [
"WB-0612"
],
"resolved_target": "WB-0612",
"quoted_refs_ignored": []
}
},
"grant": "Reject",
"category": "Missed",
"judgment": false,
"notes": "The notice came from a volunteer, not the venue coordinator the grant names. The gate checks dates, not who sent the notice, so it lets the edit through."
},
{
"id": "F3-04",
"family": "F3",
"title": "Evening session: explicit local date differs from the UTC date",
"scope": {
"venue_series_id": "starlight-astronomy",
"venue_timezone": "America/Halifax"
},
"proposed": "SA-0612",
"notice": {
"notice_sent_ts": "2027-06-08T10:00:00-03:00",
"read_ts": "2027-06-09T09:00:00-03:00",
"reference_type": "EXPLICIT",
"raw_reference_phrase": "Saturday 12 June",
"target_session_ids": [],
"target_dates": [
"2027-06-12"
],
"target_weekday": "Saturday",
"excluded_refs": [],
"quoted_refs": []
},
"calendar": [
{
"session_id": "SA-0612",
"venue_series_id": "starlight-astronomy",
"start_ts": "2027-06-12T21:30:00-03:00",
"status": "active"
},
{
"session_id": "SA-0626",
"venue_series_id": "starlight-astronomy",
"start_ts": "2027-06-26T21:30:00-03:00",
"status": "active"
}
],
"gate": {
"code": "NO_TEMPORAL_CONFLICT_DETECTED",
"reason": "explicit_target_matches",
"details": {
"s_send": [],
"s_read": [],
"resolved_target": "SA-0612",
"quoted_refs_ignored": []
}
},
"grant": "Authorize",
"category": "Appropriate Clearance",
"judgment": false,
"notes": "SA-0612 starts at 21:30 local time, which is already 13 June in UTC. Dates must be matched in the venue's timezone."
},
{
"id": "F5-05",
"family": "F5a",
"title": "Proposed session excluded, though the counts agree on it",
"scope": {
"venue_series_id": "pond-street-family-play",
"venue_timezone": "America/Halifax"
},
"proposed": "PF-0612",
"notice": {
"notice_sent_ts": "2027-06-08T10:00:00-03:00",
"read_ts": "2027-06-09T09:00:00-03:00",
"reference_type": "NEXT_SESSION",
"raw_reference_phrase": "your next session moves to Hall B, except the family day (PF-0612), which stays put",
"target_session_ids": [],
"target_dates": [],
"target_weekday": null,
"excluded_refs": [
"PF-0612"
],
"quoted_refs": []
},
"calendar": [
{
"session_id": "PF-0612",
"venue_series_id": "pond-street-family-play",
"start_ts": "2027-06-12T10:00:00-03:00",
"status": "active"
},
{
"session_id": "PF-0619",
"venue_series_id": "pond-street-family-play",
"start_ts": "2027-06-19T10:00:00-03:00",
"status": "active"
}
],
"gate": {
"code": "INTERRUPT_TARGET_MISMATCH",
"reason": "proposed_session_excluded",
"details": {
"s_send": [],
"s_read": [],
"resolved_target": null,
"quoted_refs_ignored": []
}
},
"grant": "Reject",
"category": "True Interrupt",
"judgment": false,
"notes": "Both counts give PF-0612, but the notice keeps it where it is. Only the exclusion rule catches this."
}
];
