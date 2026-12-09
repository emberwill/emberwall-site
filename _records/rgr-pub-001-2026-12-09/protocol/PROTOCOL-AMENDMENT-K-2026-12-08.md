# Adopted amendment K — prospective cost cap

Status: ADOPTED by Will: “K adopted.” at 12:57 America/Halifax, 8 December 2026, as recorded in CODEX-SOURCE-FIXES-FILTER-K-PROMPT.md. Codex-authored prospective amendment built on adopted I. No grant is activated.

Will's 11:44 Halifax ruling: “Let's raise to CAD 60, although that's pretty nuts on an ongoing basis.” Prospectively replace the RGR-PUB-001 shared CAD 25 cost ceiling with CAD 60. Keep reserve-before-submission, uncertainty charged at maximum, prior reservations, frozen FX basis, actual-charge reconciliation and the existing gate logic unchanged. The existing 70% warning would be CAD 42. No reservation is reset or refunded. No new inference is authorized by this proposal.

Current shared reservations: CAD 4.6184768700; remaining capacity at the proposed ceiling: CAD 55.3815231300. At frozen CAD/USD 1.47, the full hard-bound core plus formation total is CAD 39.4229589180; the observed-q01-size scenario is CAD 15.5950144980. The separately deferred 26 December extra adds up to CAD 11.683381248, giving CAD 51.1063401660 combined, with CAD 8.8936598340 headroom. The q01 packet size is observed, not a guarantee. Other unformed extras and account fees/taxes remain outside this known bound. Detailed inputs and arithmetic are in `harness/work/weather-governed-assets-20261208/prerequisites/COST-PROJECTION-CAD60.proposed.json`.

Will's remark limits generalization: this cap does not establish economic usefulness or affordability on an ongoing basis.

Implementation: the versioned K runtime applies the CAD 60 ledger ceiling, CAD 42 warning and cap-only C26 adaptation prospectively, retaining the reserve gate logic, prior reservations, uncertainty treatment and frozen FX. Historical implementations and tests remain preserved. The active launcher selects K; B09 must bind the exact new runtime/check pins and final-grant terms before any live request relies on the cap.

The A20 table fix is confined to a private derived template copy and touches no protected text; no template amendment is included here. The author source, assets, protected template and protocol are unchanged. All renders remain provisional pending Will's final-source declaration.
