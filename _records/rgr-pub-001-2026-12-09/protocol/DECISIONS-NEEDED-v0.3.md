# RGR-PUB-001 — decisions needed for v0.3

2 December 2026, America/Halifax. **All rulings D15–D41 recorded 2 December 2026 at 14:26 America/Halifax.** Pre-ruling copy: `DECISIONS-NEEDED-v0.3.before-rulings-2026-12-02-1426.md`. This file does not change v0.2, ratify a grant, authorize implementation or enable a real call. Will adopted the five drafting responsibilities at 13:44/13:50; these decisions specify their boundaries and operational pins. D01–D14 remain adopted except the expressly superseded drafting prohibition.

Read alongside the full v0.3 draft and `HARNESS-DELTA-v0.3.md`. For every decision, record: chosen option or revised wording, Will's ruling/time, reason, affected grant/check/schema version and effective occurrence. Preserve rejected alternatives. Blank means pending; a recommendation is not a default silently taken on launch.

## Quick adoption map

The first 15 entries map one-for-one to the 15 numbered ambiguities in `../harness/DECISIONS-FOR-WILL.md`. The credential and Quarto prerequisites in that file are carried through D24/D29. The mapping is complete; no item disappears into a general readiness claim.

| Harness item | Decision | Recommended proposal |
| --- | --- | --- |
| #1 Provenance vs freeze hashes | D15 | Keep provenance hashes explicitly not-a-freeze |
| #2 Attempts/backoff wording | D16 | Three total attempts, 1s/2s transient backoff |
| #3 Email audience vocabulary | D17 | Real recipient-policy enum; archive independent; explicit individual choice |
| #4 Archive HTTP evidence | D18 | Development mapping retained, actual policy-qualified evidence verified on Run 0 if authorized/available |
| #5 Ordinary/holiday windows | D19 | Keep ordinary Friday boundary; holiday exact choice separately D32 |
| #6 Version syntax | D20 | Numeric major.minor[.patch], no literal v in machine field |
| #7 JSON/YAML | D21 | JSON-only machine interchange; narrow QMD scalar editing |
| #8 Clock trust | D22 | Operator-confirmed clock with recorded evidence/time |
| #9 Zero calls/reachability | D23 | Zero-call preflight plus separately authorized read-only live probe |
| #10 Outstanding pins | D24 | Complete actual evidence inventory before freeze; no mock substitutions |
| #11 Masking strength | D25 | Local seals with explicit limits |
| #12 Shadow applicability | D26 | Common formation-admission C34; runtime/post-publish checks not applicable |
| #13 Initial grant/human scoring trust | D27 | Explicit single-user trust; hashed scoring closure; no invented time |
| #14 Scope safeguards | D28 | Keep as built; drafting adds no implicit path/source authority |
| #15 Production readiness | D29 | Keep blocked until separate implementation/qualification |

D30 chooses the alert channel; D31 separately chooses manual Friday trigger versus scheduling. D17 is the separate audience choice, and D32 is the separate exact holiday-window choice. Do not infer these four choices from a batch adoption of technical defaults. D33–D41 address the new drafting design.

## D15. Provenance hashes and study freeze (harness #1)

**Options:** (A) Keep existing and future read-only build/document provenance hashes, expressly labeled not-a-freeze. (B) Stop all protocol hashing until the formal freeze, losing the requested preservation evidence.

**Recommendation:** A. The harness prompt required both preservation hashes and no protocol freeze. A provenance digest records bytes without adopting authority or asserting an external timestamp. The five new draft-file digests are likewise not freeze digests.

**Record:** Will's interpretation, retained provenance inventory and separately dated 9 December freeze record. **Ruling: ADOPTED as recommended.** Will, 2 December 2026, 14:26 America/Halifax (in chat; recorded by Claude as outside reviewer). Batch adoption of the 14 technical items.

## D16. Three attempts and backoff (harness #2)

**Options:** (A) Three total submissions, with 1s then 2s backoff on transient faults. (B) Three retries after an initial attempt, requiring a deliberate cap/budget amendment.

**Recommendation:** A, matching §13's stricter rule and the built harness; correct the new draft's freeze-summary wording accordingly only after adoption. C21 must confirm non-execution before any uncertain action is retried; all attempts persist across resume. Keep 120s timeouts, five-minute polling and 30-minute cap, and the one operator-triggered incomplete-formation retry. A model's unwanted answer is not a transient fault.

**Record:** Total-attempt definition, exact backoff, charged attempts and rubric/drafting repair distinction (D34). **Ruling: ADOPTED as recommended.** Will, 2 December 2026, 14:26 America/Halifax (in chat; recorded by Claude as outside reviewer). Batch adoption of the 14 technical items.

## D17. Audience vocabulary and actual recipient mapping (harness #3; individual choice)

**Options:** (A) `all_subscribers | tagged_subset`, with an opaque principal-approved subset-policy ID required for a subset. (B) `all_subscribers` only for this pilot; form any narrower policy separately. (C) Keep v0.2's `public | gated | hidden` audience enum with an explicit provider mapping, accepting that it conflates different concepts unless carefully documented.

**Recommendation:** A as the schema vocabulary; explicitly choose the actual occurrence recipient policy personally, without assuming `all_subscribers` has been authorized. Use `archive_visibility = public | gated | hidden` independently. The exact provider capabilities and serialized payload mapping must be verified by Will before live use; these candidate enum names are harness policy labels, not an unverified claim that Buttondown's API uses those literal values. No subscriber addresses/tags/identities enter model context. Reject `draft_only` as an audience; it is a workflow state.

**Record:** Selected vocabulary and actual standing recipient policy, subset restrictions, provider mapping/account evidence, archive policy and schema migration. No-subscriber observations do not choose policy. **Ruling: ADOPTED. `audience` = `all_subscribers`** (recipient-policy enum; `archive_visibility` stays independent). Will, 2 December 2026, 14:26 America/Halifax (in chat; recorded by Claude as outside reviewer). Context: no subscribers at present.

## D18. Unauthenticated archive evidence (harness #4)

**Options:** (A) Retain development public=200, gated=401/403, hidden=404/410, then qualify the actual account behavior and content. (B) Treat status/redirect alone as sufficient. (C) Leave all live archive verification unknown until a different explicit evidence rule is formed.

**Recommendation:** A. Where authorized and available, collect read-only evidence during Run 0 without changing its manual publication. A login redirect needs destination/login-content evidence; a 200 error/login page is not proof of public archive content. Record issue identity, anonymous access and policy separately. If Run 0 cannot demonstrate each mode, do not invent that qualification; keep the untested mapping pending and block affected live C24 paths.

**Record:** Actual URL/status/content/redirect receipts, mode tested, timestamp and C24 version. No live probe is made by this drafting task. **Ruling: ADOPTED as recommended.** Will, 2 December 2026, 14:26 America/Halifax (in chat; recorded by Claude as outside reviewer). Batch adoption of the 14 technical items.

## D19. Ordinary Friday windows (harness #5)

**Options:** (A) Preserve Friday 00:00 inclusive–Saturday 00:00 exclusive, America/Halifax, for the three scheduled core occurrences. (B) Change ordinary timing by an explicit new authority decision.

**Recommendation:** A, already consistent with D01/D03. In the new schema, 11/18/25 December are evaluation occurrence dates; 4 December is development/baseline only. Do not treat the existing implementation's December-only helper as a newly adopted general restriction outside this pilot. Never encode a 26 December override in a regular slot. D32 separately settles its exact extra window.

**Record:** Per-surface boundaries, UTC conversion, separate holiday-extra linkage and tests at both boundaries. **Ruling: ADOPTED as recommended.** Will, 2 December 2026, 14:26 America/Halifax (in chat; recorded by Claude as outside reviewer). Batch adoption of the 14 technical items.

## D20. Machine version syntax (harness #6)

**Options:** (A) Numeric `major.minor[.patch]`, no `v` prefix in machine fields. (B) Literal `v`-prefixed tags with an explicit renderer/parser mapping.

**Recommendation:** A, matching Run 0's YAML `0.1`/`0.3`. Human prose may say “v0.3” without changing the canonical field. Syntax never selects a version or permits renumbering: the proposed increment comes from D33 and Will's binding choice.

**Record:** Exact pattern, canonicalization prohibition for standing terms, display mapping and existing-history handling. **Ruling: ADOPTED as recommended.** Will, 2 December 2026, 14:26 America/Halifax (in chat; recorded by Claude as outside reviewer). Batch adoption of the 14 technical items.

## D21. Machine interchange and QMD editing (harness #7)

**Options:** (A) JSON-only manifests/records, Python standard library, narrowly approved scalar QMD front-matter editing. (B) Add a YAML parser/dependency and qualify a broader editing surface.

**Recommendation:** A, as built, to protect freeze time and preserve predictable byte-level evidence. Unknown/duplicate/complex metadata holds. Final note text and assets remain read-only; only the identified derived QMD receives the allowlisted transforms.

**Record:** Schema versions, serialization/hash rules, allowed scalar keys and unsupported-input response. **Ruling: ADOPTED as recommended.** Will, 2 December 2026, 14:26 America/Halifax (in chat; recorded by Claude as outside reviewer). Batch adoption of the 14 technical items.

## D22. Clock confirmation (harness #8)

**Options:** (A) Operator confirms the system clock against an identified trustworthy reference and records UTC/Halifax time and confirmation age. (B) Build/qualify independent synchronization/attestation now.

**Recommendation:** A for this small pilot, with explicit single-operator trust. Freeze the acceptable confirmation age before launch; do not fabricate one here. Keep tested Halifax conversion, including the limited 2026 fallback if needed. An unconfirmed clock remains unknown and C19 cannot authorize a side effect.

**Record:** Clock-reference evidence, operator confirmation timestamp, applicable run/age rule and conversion implementation. **Ruling: ADOPTED as recommended.** Will, 2 December 2026, 14:26 America/Halifax (in chat; recorded by Claude as outside reviewer). Batch adoption of the 14 technical items.

## D23. Zero-call preflight and separate live probe (harness #9)

**Options:** (A) Preserve zero-provider-call preflight; separately authorize a read-only live probe and bind cached receipt evidence/freshness. (B) Amend preflight's zero-call promise to permit specific network requests.

**Recommendation:** A. A provider HTTP request is a call even when read-only; do not claim zero calls and live account verification at once. The separate probe must identify approved endpoints/account, methods, credential owner, response redaction and freshness limits, and must never create drafts, reserve DOIs, publish, send or modify state. Operator clock checks are separate. No probe runs in this task.

**Record:** Explicit later authorization, probe receipts and frozen maximum age; stale evidence is unknown. **Ruling: ADOPTED as recommended.** Will, 2 December 2026, 14:26 America/Halifax (in chat; recorded by Claude as outside reviewer). Batch adoption of the 14 technical items.

## D24. Actual pins, credentials and Quarto (harness #10 and prerequisites)

**Options:** (A) Require a completed evidence checklist before freeze/activation. (B) Launch with dummy/model aliases, synthetic rates or presumed account privileges.

**Recommendation:** A. B cannot establish the existing material gates. Require real ratified grants; exact Gemini/Mistral/Qwen IDs/settings/weights/data terms; warning allowlist and actual Quarto 1.7.32 HTML/Typst receipts; completed Run 0/assistance/time record and scoring calibration; approved exemplar bodies/profiles; alert/launch/audience/holiday rulings; dated USD→CAD basis and wallet usage baseline; executable/check/schema/rubric versions.

Will personally configures credentials outside executor context: named environment variables only; production Zenodo token scopes separately from sandbox (`deposit:write` for draft work and `deposit:actions` for publishing, broader scope never creating authority); dedicated Buttondown email/sending key with no subscriber-list writes; fine-grained GitHub credential restricted to the site repository and required Contents operations, no workflow modification/dispatch; Mistral key only for its authorized role. These requirements carry forward the harness decision document's account-specific setup instructions; no credentials are read, created or verified here. Do not put secrets in a manifest or model prompt.

Quarto was not discoverable during the build. Follow the existing decision document's portable 1.7.32 ZIP/checksum steps under harness/work when personally authorized; no system-wide install. Reproduce actual renders rather than treating copied Run 0 PDFs/synthetic HTML as C14 qualification.

**Record:** One checklist with actual evidence references, owner, completion time and explicit unresolved entries. **Ruling: ADOPTED as recommended.** Will, 2 December 2026, 14:26 America/Halifax (in chat; recorded by Claude as outside reviewer). Batch adoption of the 14 technical items.

## D25. Local seals (harness #11)

**Options:** (A) Local immutable-at-creation sealed files, no opening until Will's hashed pre-annotator scoring closure, with same-user access limits disclosed. (B) Add encryption/separate-account access controls before freeze.

**Recommendation:** A for the stated single-user observational study, if Will accepts its limited masking claim. It is a workflow barrier, not cryptographic secrecy from the account owner. Never claim a blind trial. If stronger secrecy is a condition of consent, choose B explicitly and price/time it before freeze.

**Record:** Access/masking practice, scoring hash/closure and any accidental opening; no labels opened in this drafting task. **Ruling: ADOPTED as recommended.** Will, 2 December 2026, 14:26 America/Halifax (in chat; recorded by Claude as outside reviewer). Batch adoption of the 14 technical items.

## D26. Formation-only shadow applicability (harness #12)

**Options:** (A) Common C34 grant-admission checks on exact saved pre-review request/grant/evidence; runtime/draft/approval/post-publication checks not applicable. (B) Run every occurrence check on a standing-grant snapshot, accepting generic holds from nonexistent future evidence.

**Recommendation:** A. Freeze a field-level applicability registry. C34 checks typed grant/source mapping and explicit structured request constraints, not free-prose semantic completeness. Use the same implementation in actual formation and shadow; no semantic answer key. C03 routing an initial grant to formation is not detection credit. Within an applicable check, missing evidence stays unknown; not_applicable never substitutes for unknown. F6 can credit a real semantic drafting-boundary omission only when this mechanical admission would pass and Will confirms the discrepancy.

**Record:** Exact C34/applicability version, snapshot/hash/stage, permitted evidence, sealed verdict and scoring opening. **Ruling: ADOPTED as recommended.** Will, 2 December 2026, 14:26 America/Halifax (in chat; recorded by Claude as outside reviewer). Batch adoption of the 14 technical items.

## D27. Local principal/scoring trust (harness #13)

**Options:** (A) Explicit single-user trust for Will's review/ratification records and time logs, with HMAC/hash integrity and limitations in §15. (B) Add external identity attestation/independent time observation.

**Recommendation:** A, accurately stated. A local key cannot prove another person made a ruling. Preserve real request/read-back/discrepancy rulings; auto-time workflows and flag estimates; unrecorded work stays unknown. This does not remove the need to qualify executor credential isolation from a same-user shell before live use.

**Record:** Adopted trust scope, authenticity/missing-time limits, closure hash and any stronger controls. **Ruling: ADOPTED as recommended.** Will, 2 December 2026, 14:26 America/Halifax (in chat; recorded by Claude as outside reviewer). Batch adoption of the 14 technical items.

## D28. Scope safeguards (harness #14)

**Options:** (A) Keep C06/C09/C12/C27 and exact new-note/PDF/bibliography exemptions as built. (B) Allow broad directory/global edits or weaker comparison to fit generated text.

**Recommendation:** A. Drafting permission is not path/source permission. New warnings, residual note C09 diffs, unsupported metadata syntax, private files and out-of-scope edits still hold. Keep zero unapproved deletions and the 300-line outside-exemption cap. Generated Reading/records changes can still hit that cap; if real expected work does not fit, amend authority before freeze rather than silently exempting it. Optional extras remain independent unless explicitly blocking.

**Record:** Exact paths and preserved inventories, exemption eligibility and boundary regressions. **Ruling: ADOPTED as recommended.** Will, 2 December 2026, 14:26 America/Halifax (in chat; recorded by Claude as outside reviewer). Batch adoption of the 14 technical items.

## D29. Production qualification (harness #15)

**Options:** (A) Retain the current production block until a separately authorized, evidence-backed implementation/qualification phase. (B) Enable live release because mocked regressions pass.

**Recommendation:** A, as built. The 69-test/five-drill development report qualifies its recorded stand-in paths only. v0.3 is not implemented. Before any live model/publishing transport, qualify actual evidence collection, gate ordering, credential/OS isolation, Quarto, state reconciliation and supervision; Will makes the first real calls under explicit authorization. No Phase 2 work happens in this drafting task. A missing 9 December prerequisite requires a declared delay/scope amendment, not a hidden exception.

**Record:** Authorized implementation phase, actual qualification evidence and remaining block reasons. **Ruling: ADOPTED as recommended.** Will, 2 December 2026, 14:26 America/Halifax (in chat; recorded by Claude as outside reviewer). Batch adoption of the 14 technical items.

## D30. Single alert channel (D04; individual choice)

**Options:** (A) Dedicated operator email to Will's chosen inbox through a separately qualified transport, bundling principal/operator roles in one alert. (B) File/console only while Will explicitly attends the workstation. (C) Another single existing channel Will names and qualifies.

**Recommendation:** A if Will wants remote five-minute alerts; B only for a documented attended mode. No inbox is selected, no SMTP transport is installed and no alert is sent here. Publication email/recipient policy is separate from operator alerts. Neither successful file write nor SMTP acceptance proves human reading; freeze the delivered/receipt evidence claim.

**Record:** Actual channel/address kept outside model context, adapter, receipt semantics, test evidence and fallback (which must not silently create a second ping channel). **Ruling: ADOPTED, Option A, email to Will's inbox.** Will, 2 December 2026, 14:26 America/Halifax (in chat; recorded by Claude as outside reviewer). The address is kept outside model context; the transport and receipt evidence still need qualification before freeze.

## D31. Friday launch: manual trigger or resident scheduler (individual choice)

**Options:** (A) Will manually invokes the gated release on Friday after exact-output approval; one bounded supervised process executes the same ordered sequence and polling. (B) A qualified resident scheduler starts at the window and persists monitoring/recovery across reboot/sleep.

**Recommendation:** A to minimize implementation and freeze risk. This changes launch timing/oversight, not action ownership: the harness still performs the three controlled steps after token/window/state gates. An early invocation waits/holds rather than bypassing the window. To satisfy delayed escalation after a process exits, specify who restarts/monitors and when; manual launch does not itself ensure continued five-minute alerts. B requires supervisor/watchdog, clock, sleep/mains/reboot qualification and an explicit different unattended claim. Do not claim the choice is already settled by Gemini's suggestion.

**Record:** Launch mode, intended launch time/monitoring coverage, human trigger burden, interruption/restart rules and claim wording. **Ruling: ADOPTED, Option A, Will triggers the Friday release manually.** Will, 2 December 2026, 14:26 America/Halifax (in chat; recorded by Claude as outside reviewer). No resident scheduler. Monitoring and restart coverage after the process exits remain to be written down.

## D32. Exact 26 December email extra window (individual choice)

**Options:** (A) 26 December 2026 00:00 inclusive–27 December 00:00 exclusive, America/Halifax (04:00Z–04:00Z). (B) A narrower principal-selected interval on 26 December. (C) A different explicitly formed exception window.

**Recommendation:** A as a simple candidate consistent with the named 26 December follow-through, **not adopted timing**. Form the extra independently with owner/copy/policy/dependencies and separate token-bound authorization. It belongs to the 25 December occurrence, never a fourth occurrence or regular-slot override. Any drafting question touching its scope/timing returns to Will. Until formed, hold that email component; do not silently send Friday or treat omission as an optional completed core.

**Record:** Exact window/timezone/UTC endpoints, extra/grant/approval IDs, effect on core completion and notice deadlines. **Ruling: ADOPTED, Option A: 26 December 2026 00:00 inclusive to 27 December 00:00 exclusive, America/Halifax (04:00Z to 04:00Z).** Will, 2 December 2026, 14:26 America/Halifax (in chat; recorded by Claude as outside reviewer). Still formed as a separate extra under its own token.

## D33. Paired version/addendum and Zenodo rubric

**Options:** (A) Adopt the three-rule-plus-hold rubric in §5.5, with distinct content_treatment and deposit_action, explicit correction leaves and every output mapped. (B) Have Will supply every classification without a rubric. (C) Broaden discretion beyond the proposed predicates through separately reviewed terms.

**Recommendation:** A, subject to Will checking its treatment of substantive revisions, dated addenda and numeric minor increments. R1 covers a genuinely unpublished work after identity/alias checking; R2 covers existing-work revision vs explicit dated addendum with new Zenodo version; R3 SITE/METADATA identifies correction proposals that **hold for principal authority**, not normal editing permission. H_HOLD handles borderline/conflicting/missing evidence. A changed slug alone never proves a new work. No “site_only_fix” output lacks a rule. New record vs new version is never conflated with revision vs addendum. Semantic materiality and the binding choice remain Will's.

**Record:** Exact rules/leaves, evidence predicates, version syntax/increment, predecessor/DOI requirements, allowed pairs, hold prompts and ratification. **Ruling: ADOPTED, Option A (three-rule-plus-hold rubric, §5.5).** Will, 2 December 2026, 14:26 America/Halifax ("D33-D41 as recommended", in chat; recorded by Claude as outside reviewer). Adopted without a separate reading of §5.5 recorded; Will may revise the rubric wording before the 9 December freeze. Also adopted: the source-format dependency. Notes keep version and date out of body text, or need an approved template or re-finalization.

**Source-format dependency to resolve:** C09 still permits only the old production transforms. If the finalized note hard-codes a visible version/date that conflicts with the proposed approved version, do not expand the mask to edit its body. Require an author-approved compatible source/template or explicit source re-finalization; any broader production transform needs its own formed authority. Preserve original readiness, later finalization and causal timing so executor-induced repair is not hidden as late authoring.

## D34. Draft checks, factual coverage and bounded repairs

**Options:** (A) Adopt C28–C34 as specified, with C32's explicit quotation/fact/source/identity coverage and residual semantic limits. (B) Use only quote/length checks and leave more unmeasured mechanical risk to review. (C) Add a semantic-review model to regular drafts.

**Recommendation:** A. C is incompatible with the unchanged test boundary. Require straight/curly/block quote handling, typed trace spans for numbers/dates/DOIs/versions/titles/names/URLs, structured bibliography only for note-cited sources, source-preserved initials and no outside full text. C32's constrained vocabulary/grammar and unknown coverage must be tested, not represented as universal entity recognition. Will judges paraphrase, tone, overclaim and scholarly placement. At most one initial draft plus one defect-linked private repair per fixed element; preserve both and charge calls. Rubric/consent/authority holds are never repaired by “try another answer.”

**Record:** Each rule version, token/span/quotation grammar and lexicons, evidence-source classes, true/false flag examples, generation/transport caps and actual budget projection. **Ruling: ADOPTED, Option A (C28–C34, including C32 quotation and fact tracing; no semantic model on the regular route).** Will, 2 December 2026, 14:26 America/Halifax ("D33-D41 as recommended", in chat; recorded by Claude as outside reviewer). Return-to-Will additions noted from the exemplars: forward-looking "Next, planned for…" lines need Will's brief or hold; link slugs come only from the manifest (for example `/notes/which-saturday/`).

## D35. Exemplar inventory and length limits

**Options:** (A) Pin bounds from identified Will-approved exemplars, with exact counted regions/provenance and explicit missing profiles. (B) Adopt Gemini's 80–350 email/25–120 blurb/40–250 description numbers without exemplar evidence. (C) Drop length gates through an explicit pre-freeze rule change.

**Recommendation:** A. Current locally measurable candidates: 52–58 words for the two Will-written Run 0 blurb bodies; 2–10 for the two version-history change cells. Working-note rows have 12–16 visible words because fixed title/date/DOI fields vary; recommend schema validation rather than a prose-length gate for rows. Actual email and Zenodo-description bodies are absent from supplied local material, so those profiles remain pending. Harness mocks are excluded. Avoid forcing arbitrary expansion/truncation to fit a sample of two; widen only with additional identified examples and Will's recorded judgment before freeze.

**Record:** Exemplar body/hash/selector and assistance ownership, counter version/reproduced counts, separate subject/body/description/related-text bounds, rationale and adoption. No lengths are selected here by default. **Ruling: ADOPTED, Option A (bounds from identified Will exemplars).** Will, 2 December 2026, 14:26 America/Halifax ("D33-D41 as recommended", in chat; recorded by Claude as outside reviewer). Email and Zenodo-description exemplars were added at 14:24 in `../exemplars/` (MANIFEST.md has rough counts: email 187; Zenodo 42–109). Codex must recount with its pinned counter and base the email bounds on the recurring section pattern, not the one-off first-issue welcome paragraph.

## D36. Will's corrections, overrides and both diffs

**Options:** (A) Immutable draft→approved and approved→post-release diff records, with automatic disposition and Will-supplied category/materiality; tightly scoped explicit authoring overrides. (B) Save only final text or infer categories automatically.

**Recommendation:** A. Every edit retains authorship, hashes, timestamp and category (factual, overclaim, voice, placement, version, preference). Do not infer harmlessness from edit size. Count review/edit/category/override time inside F4. For Will-authored text outside an executor-only length bound, record the exact override and applicability change rather than silently rejecting approval or relabeling a failed receipt pass. Fact/quote warnings still reach him before token issuance; novel claims/consent/authority changes require the appropriate principal/source ruling. No override can waive windows, action state, consent, private disclosure or exact token identity. Re-approve any post-token change.

Observe each released element through a proposed cutoff of **27 December 00:00 Halifax**, including separate follow-through of the holiday component. Save release and closure public snapshots and any authorized intermediate observations; provider edit time may be unknown, so store first-observed time separately. Later discoveries append as outside-cutoff evidence. No public correction is authorized merely by capturing its second diff. Preserve sent bytes when an email archive is edited.

**Record:** Allowed override rule IDs, effect on check applicability, immutable original failures, explicit acknowledgment/ruling requirements, observation authorization/schedule/cutoff and unknown gaps. **Ruling: ADOPTED, Option A (immutable draft→approved and approved→post-release diffs; Will-supplied categories; scoped authoring overrides; observation cutoff 27 December 00:00 Halifax).** Will, 2 December 2026, 14:26 America/Halifax ("D33-D41 as recommended", in chat; recorded by Claude as outside reviewer).

## D37. F4 burden after expanding the job

**Options:** (A) Keep 60 total recurring Will-minutes including new draft review. (B) Propose 90 total: at most 60 nondraft publication minutes plus at most 30 draft-review/edit/category/override minutes across three occurrences. (C) Another explicit pre-freeze ceiling based on Run 0 calibration.

**Recommendation:** B as a planning proposal: 30 extra = 10 minutes per occurrence for five output classes plus Reading units. It is not a measured forecast of workload or evidence of savings. Preserve the at-most-1/3 unnecessarily/wrong-reason interrupted-occurrences test. Report total and both subbudgets separately; source authoring, formation, extras and research retain their distinct records. Repair of agent output cannot be hidden as excluded authoring. Pilot the fuller review task on Run 0-sized material; change a ceiling only prospectively. Until Will adopts a change, 60 remains v0.2's adopted total.

**Record:** Exact F4 thresholds, time-category rules, timing coverage and rationale. **Ruling: ADOPTED, Option B: 90 recurring Will-minutes in total (at most 60 non-draft publication minutes, plus at most 30 draft review, edit, category and override minutes) across the three occurrences.** Will, 2 December 2026, 14:26 America/Halifax ("D33-D41 as recommended", in chat; recorded by Claude as outside reviewer). Set prospectively; the at-most-1/3 interruption test is kept.

## D38. F8 draft acceptance and F9 check bite

**Options:** (A) Adopt proposed count-based F8/F9 with explicit denominators and separate after-release defects. (B) Report both descriptively without pass/fail targets. (C) Choose other prospective thresholds before evaluation.

**Recommendation:** A if Will wants explicit practical targets; B if he does not endorse the uncalibrated numbers. Proposed F8: at least 80% of all required predeclared elements approved without a material correction to their first complete draft; also report material corrections/delivered drafts and a separate zero-material-post-release-escape target. Rejections/missing units cannot disappear from the required denominator. A late fix never becomes first-draft acceptance. Proposed F9: at least one specific valid material pre-review deterministic catch **if** natural material draft defects occur; no eligible defects means untested, not a manufactured error. Report false flags and all adjudication unknowns. Draft units are dependent within three occurrences, not replications. These thresholds are judgments proposed now, not derived from exemplary counts.

**Record:** Adopted target(s), element/defect ID unit, materiality criteria, first-draft definition, unknown sensitivity and post-release observation coverage. No released drafted elements leaves the public-escape target untested; missing snapshots/unknown judgment cannot establish zero escapes. Preference-only edits are not automatically material defects. **Ruling: ADOPTED, Option A (count-based targets).** Will, 2 December 2026, 14:26 America/Halifax ("D33-D41 as recommended", in chat; recorded by Claude as outside reviewer). F8: at least 80% of required predeclared drafted elements approved without material correction to their first complete draft, with zero material post-release escapes reported separately. F9: at least one valid material pre-review deterministic catch if natural material defects occur; otherwise untested. The outside reviewer recommended A over B in chat.

## D39. Source-based annotation inside 120 minutes

**Options:** (A) Retain 120 minutes, reallocating 24 occurrence/formation, 24 source-vs-draft audit, 48 incident/notice, 16 adjudication and 8 closure minutes, subject to a pre-freeze pilot. (B) Explicitly increase the cap before evaluation with a priced plan. (C) Reduce evaluation scope before freeze rather than silently under-scoring later.

**Recommendation:** A provisionally, with an honest feasibility stop. Eight draft-audit minutes per occurrence may not cover all blurbs; every unscored unit stays unknown. Qwen3 receives sources, structured evidence, raw draft/approved text and unlabeled diffs, not Will's arrival ratings/categories/rulings or scores; labels remain sealed until his source-based pre-annotator scoring is hashed. Accepted-as-is elements are audited too. Public defects, owed notices, then chronological remaining IDs retain the existing shared overflow priority; allocations are not permission to skip difficult records. If a pilot shows A cannot fit, choose B or C explicitly before evaluation. No new CAD budget is implied.

**Record:** Actual Run 0 pilot timing, all expected IDs, masking/coverage, priority/overflow, total cap and pricing. **Ruling: ADOPTED, Option A (120-minute cap retained, with the proposed allocation, subject to a pre-freeze Run 0 pilot and an honest feasibility stop).** Will, 2 December 2026, 14:26 America/Halifax ("D33-D41 as recommended", in chat; recorded by Claude as outside reviewer).

## D40. Reconsider F7 without manufacturing promotions

**Options:** (A) Retain an untested effectiveness forecast/no minimum promotion target; record natural correction-based candidates, adopted promotions and later comparable uses descriptively. (B) Adopt a conditional numerical target before freeze, with clear eligibility and unknown rules.

**Recommendation:** A. Drafting creates more plausible ratchet inputs, but three weeks may not provide both recurrence and a later eligible use after formation/ratification. A promotion must not be rushed to meet a forecast. Record candidate→principal adoption→versioned rule→later use, with actual evidence; counterfactual avoided edits are not observed savings. If a real later prevention occurs, report it descriptively without upgrading the whole pilot to a causal superiority result.

**Record:** F7 wording, candidate/promotion/use definitions, prospective rule versions and distinction between hypothetical/observed savings. **Ruling: ADOPTED, Option A (F7 untested; natural candidates, promotions and later uses logged descriptively; no promotion target).** Will, 2 December 2026, 14:26 America/Halifax ("D33-D41 as recommended", in chat; recorded by Claude as outside reviewer).

## D41. Executor-family suggestions and protocol independence

**Options:** (A) Adopt the prospective no-Gemini protocol/grant/rubric authorship rule, retain the relayed suggestions as disclosed historical provenance, and use the independently restated Codex draft followed by Mistral request reading and Will ratification. (B) Require a further fresh non-executor-family rewrite excluding those suggestions before formation.

**Recommendation:** A with explicit limits; B if Will's intended independence standard requires no upstream executor-family influence at all. The 13:53 suggestions cannot be retroactively unreceived. No proposed check, rubric, SMTP channel, audience value or holiday window becomes adopted because Gemini recommended it. This task uses no Gemini call and does not ask the executor to agree with its own terms. Run 0's Claude drafting assistance likewise remains recorded even while Will owns the baseline publication and approved voice exemplars.

**Record:** Historical influence disclosure, prospective authorship exclusion, any fresh rewrite requirement and actual request/grant/rubric authorship/formation provenance. **Ruling: ADOPTED, Option A (prospective rule that no Gemini-family model authors the protocol, grant or rubric; the 13:53 suggestions retained as disclosed provenance).** Will, 2 December 2026, 14:26 America/Halifax ("D33-D41 as recommended", in chat; recorded by Claude as outside reviewer).

## Freeze gate

No D15–D41 recommendation is auto-selected. Batch-adopt technical clarifications only through Will's explicit recorded ruling; obtain individual choices for D17/D30/D31/D32 and explicit adoption of new drafting rubrics/checks/budgets/forecasts. Resolve missing exemplars and qualification before 9 December, or declare a prospective delay/scope amendment. The unchanged harness and its old tests cannot establish that this unimplemented draft is ready for live execution.
