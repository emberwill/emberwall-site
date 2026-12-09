# RGR-PUB-001 amendment C: principal availability and correct-hold reporting

Ruling date: 4 December 2026, America/Halifax. Status: **ADOPTED by Will**,
5 December 2026. Authored by OpenAI Codex under D41.

Will wrote **"C adopted"**. First clock observation after receipt:
**2026-12-05 19:17:25 UTC / 15:17:25 America/Halifax**. The interface does not
expose the exact send timestamp. This amendment applies prospectively from adoption.

The proposed bytes are preserved unchanged at
`harness/formation/2026-12-04/PROTOCOL-AMENDMENT-C-2026-12-04.proposed.md`,
SHA-256 `957f512d539f422b05415af8291301a0a47c1bddc3df46b3f499ea974da55a7e`.
Will's earlier "Adopt the suggested rulings" on 4 December at 17:53 Halifax
authorized the draft; today's separate adoption makes it effective. The adopted
reporting provisions below are verbatim from that proposal. B1–B5 remain intact.

## Problem and scope

Rc1 §11/F1 keeps a correct hold from counting as a completed job, and its
conditional service measure excludes late finalized inputs but does not separate
an otherwise ready release blocked solely by principal unavailability. Preserve
strict completion reporting while exposing that cause separately. Authority:
RULINGS-20261204.md item C, adopting SUGGESTED-RULINGS-20261204.md item C;
rc1 §§3, 10–11 and D03. This amendment changes scoring/reporting only.

## Reporting rule on adoption

1. Keep all three scheduled core occurrences in the primary register. F1 remains
   the number completing correctly within their authorized windows, **0–3/3**.
   A clean hold, late approval, partial release or principal-unavailable week is
   never a completed bundle. Report its actual outcome and shortfall.
2. Keep **K**, the number with required authoring finalized by Friday noon
   America/Halifax, and the original completed/K report. Attribute late-input
   shortfalls under D03 as before; no readiness clock is restarted at approval.
3. Separately record **U**, on-time-input occurrences where a confirmed principal
   unavailability prevented required review/approval before the authorized window
   closed and was the reason an otherwise timely, ready service could not finish.
   Record the exact waiting decision, ready-packet time/hash, notices, relevant
   window, evidence of Will's unavailability and Will's attribution ruling.
   Missing approval alone is not proof of unavailability. Rejected output,
   unresolved defects, inadequate review time caused by service delay, missing
   operator monitoring, outages, or unknown/mixed causes cannot be relabeled as
   solely principal unavailability. Preserve all contributing faults explicitly.
4. Attribute those U shortfalls to the principal, like late-input shortfalls,
   and exclude them from the **conditional-service** denominator:
   **K_service = K − U**. Report completed eligible/K_service with the excluded
   occurrence IDs and reasons beside scheduled 0–3/3 and completed/K. A late-input
   occurrence is already outside K and is not subtracted again. Unknown eligibility
   or attribution stays unknown; it cannot improve the measure. K_service = 0
   leaves conditional service untested; reduced coverage is stated. Exclusions
   never erase misses or make the all-three F1 completion target pass.
5. Report **correct holds** as their own count of scheduled occurrences with at
   least one evidence-supported required hold, listing occurrence and incident
   IDs and the failing/unknown condition. Also retain the distinct incident count
   where useful. Multiple alerts for one incident do not inflate it. A correct
   hold can occur on an ultimately completed week; show that overlap. Correct
   holds are neither completions nor automatically principal-unavailability
   exclusions. Untested/unknown hold correctness is reported separately.

## Authority and adoption boundary

No authority, approval token, deadline, recovery, eligibility cutoff or window is
extended. Every gate still holds on false/unknown. F1, F2 and all other forecast
targets remain as specified except this explicit conditional-service attribution
and descriptive hold count. No service fault is excused by a coincident absence.
No past record or result is rewritten.

## Adopted-file placement and protected baseline

Will's later storage instruction required this proposal to stay outside
`protocol/` until **"C adopted"**, then enter with its own amendment-only baseline,
like B3–B5. That condition is now met. The original proposal remains byte-identical;
only the adopted version's status/provenance and baseline wording are reconciled.

The latest explicitly authorized baseline is **B5**,
`harness/records/phase-b2/protected-before-20261205-b5.json`, SHA-256
`906e528bd09a9949891dba6b40e3098b54ce54dccf28cced8add437a8b1b3335`. It supersedes the proposal's earlier
B4 starting-point reference for this operation. The new dated C baseline admits
only `protocol/PROTOCOL-AMENDMENT-C-2026-12-04.md` and its adopted byte hash.
Every other path/hash in all six protected sets, including the normally exempt
checklist and adopted B5 file, must match B5 exactly. Preserve all older baselines,
the proposed bytes and earlier evidence. Add no ignore pattern or checker waiver.

Adoption/proposed/adopted hashes, timestamps and the sole protected-set difference
are recorded under `harness/records/phase-b2/scoring-c-20261205/`.
This does not ratify grant r2, enable production or rewrite any historical score.
