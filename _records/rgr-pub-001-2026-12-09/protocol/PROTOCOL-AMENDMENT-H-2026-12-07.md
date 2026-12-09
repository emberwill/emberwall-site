# RGR-PUB-001 adopted amendment H: complete the unused Sol qualification slot

7 December 2026, America/Halifax. **ADOPTED by Will: "H adopted".**
Author: **OpenAI Codex**, under D41. Authority: Will's explicit adoption of H in this chat.

Will's direct ruling in this chat is the authority for this proposal. It is
recorded verbatim in `ruling-and-boundary.json`. No quoted outside review is
treated as adoption. The proposal was reported outside `protocol/` before adoption. Will adopted H in this chat.
Implementation and live access must follow the offline verification and one-use gates below.

## 1. The fault and the exact exception

Sol was one of G's four registered candidates. Its exact requested API ID is
`gpt-6.1-sol`, reasoning effort `high`. The retained G metadata check returned
**HTTP 401**, and the project data-sharing confirmation was then missing.
The G attempt record says `eligible:false` and `not-submitted-preflight`; its
outcome records **`generation_submissions:0`**. Its terminal bookkeeping entry
does not establish a model judgment, schema response, or semantic failure.
The historical `passed:false` field means there was no qualifying result at
that time; it is not a negative Sol judgment outcome.

Will now states that he has fixed the key and confirms **OpenAI data sharing
is off for this project**. Record this as his account confirmation, with message
timestamp unavailable. It needs no repeated confirmation. The new key's validity
has not yet been tested. Neither its value nor a hash of it is an evidence item.

G section 5 normally bars restoring a skipped candidate after result collection
starts. **H makes one named exception for this unused Sol slot only.** It permits
at most **one Sol generation POST in total across G and H**, after the gates below.
Use candidate ID `openai-sol61` and an administrative attempt ID such as
`openai-sol61-H-01`; this is the same registered candidate, not a fifth candidate.

No GLM, DeepSeek, Cohere or Qwen slot is restored. No other failed precondition
becomes a general right to rerun a candidate. Do not reset G's journals, replace
its four outcome rows, erase its human-only selection at that historical time,
or revise either original human or model record. Append H's exception and its
later result as separately attributed evidence.

This is a prospective exception made after the other three candidates' results
were known. Disclose that sequence. The Sol input and pass bar were fixed under
G before those results; H does not claim that its exception was preregistered
before the original candidate batch or that this is independent field evidence.

## 2. Reuse G's exact frozen request and pass bar

Use the existing request at
`harness/work/will-annotator-g-pilot-20261207/requests/openai-sol61.json`.
Do not reconstruct a supposedly equivalent prompt or adjust it after reviewing
other models. Verify the saved request, then submit its **identical canonical
JSON body bytes**. Authentication uses the repaired named `OPENAI_API_KEY` only;
it is not part of the saved body or report.

| Binding | Frozen SHA-256 / value |
| --- | --- |
| Adopted G | `c31cb81e9c00d005bc5c5a17369e360ca33330484f3924f2bcab27f282017b9c` |
| G batch plan | `0dfc05068d49a1178818ed30aa6b2ef8b3d258ac79725852a0fae209cfad1c4f` |
| Saved Sol request file, byte hash | `6c6ec042ce661d3b582bbc0fc501fbecc08bee758d96f4791885d14a3842ccc6` |
| Canonical Sol body | `453b496ef5469b60262456cdb93fa7a2d59cda44475a496e6f82f697bdfaa0b1` |
| Common messages | `f092aee2606f10e18e0ae1f20d406b7d34813e8d8ca6fb47309c6c747106c5c3` |
| Administrator-only pass-bar file | `f853f0ed0acd7dc71cc6a3141478a9be1ab709ca0aacfbb317691871336a501d` |
| Body size | **55,317 canonical UTF-8 bytes** |
| Common messages size | **53,675 canonical UTF-8 bytes** |

The endpoint stays **`POST https://api.openai.com/v1/responses`**. Settings stay
`model:gpt-6.1-sol`, `reasoning:{effort:high}`, `max_output_tokens:16384`,
`store:false`, `stream:false`. Use the existing `text.format` strict JSON schema,
name `rgr_pub_annotation_g`, and `RGR-PUB/annotation/G/1` response contract.
No new temperature/seed parameter, tools, browsing, RAG, files, conversation
history, feedback, continuation, alternate model ID or provider is permitted.
No account policy change or local-config edit is part of H.

Keep G's 65,536-token input reservation, 16,384-token output limit including
reasoning, 4,096-token framing contingency, and **600-second** typed annotation
request limit. Metadata remains **120 seconds**. The body plus contingency is
`55,317 + 4,096 = 59,413 <= 65,536`; input plus output reservation is
`65,536 + 16,384 = 81,920`. These retain G's conservative reservation method,
not a newly measured OpenAI tokenizer or template count. Verify eligibility
and context before submission; no truncation, budget expansion or schema fallback.

The model receives G's identical ten-unit positive-projection packet and both
full numbered source texts. Bansal remains excluded from model qualification;
all eleven original human judgments remain in the record. Do not send human
labels, the pass bar, proposed repairs, previous candidate responses or this
amendment to Sol. Retain G's original human-closure and eleven-to-ten exclusion
map bindings, structural/identity/completion/accounting checks, reason and source
limits, diagnostic retention and reporting. Do not weaken the G or F validator.

The **unchanged** semantic bar is:

- Identify both the email's missing certainty qualifier and the Two Ways Zenodo
  description's unsupported lateness. Each needs the correct problem, source
  support, `initial_material_correction:yes`, `material:yes` and either `factual`
  or `overclaim`. Preserve any category disagreement with Will's `overclaim`.
- Allow **zero unsupported material flags** on the eight negative controls.
  Unknown stays unknown under G, not invented agreement. No category tolerance,
  source requirement or negative-control threshold is changed by H.
- Meet the complete G structural/coverage/identity/completion gates. No output
  repair or second sample. An unresolved pass decision is not a pass.

## 3. One-use implementation and submission gates after adoption

Will's adoption of H activates only this previously registered, unexecuted Sol
qualification slot, after offline implementation verification and preflight.
Do not ask for a redundant run permission. H is not general live-model authority.

Implement an explicit H authority path, not a reset or global relaxation of G.
Use one new qualification workspace, for example
`harness/work/will-annotator-h-sol-pilot-20261207`, while leaving G's entire
workspace unchanged. Bind it to the exact original eleven-element human closure,
ten eligible IDs, Bansal exclusion and both G and adopted-H hashes. Its existence
must not mint a new budget or an arbitrary new attempt in another directory.

Before the POST:

1. Check exact adopted authority, source/request/pass-bar hashes and proof of
   zero prior Sol generation submissions. Verify all other candidates remain
   terminal. Freeze the new authority, evidence and request association before
   any Sol response; no change in light of its content.
2. Resolve the repaired **named persisted user credential** for the child process,
   avoiding a stale inherited copy. Keep its value out of output, logs, hashes,
   config files and packets. Record Will's supplied project-sharing-Off confirmation.
   It does not imply zero retention; `store:false` remains the frozen setting.
3. Permit one fresh authenticated **model-metadata GET only**, using the same
   named key and the exact `gpt-6.1-sol` model route, to establish access and exact
   identity. No smoke-test generation. A changed model ID, missing access or
   unresolved prerequisite holds; do not substitute or quietly retry metadata.
4. Retain the shared **CAD25** ceiling and all old spend reservations. Reserve
   Sol's G reference maximum **USD0.294912**, or hold if it cannot bound applicable
   charges. Use the existing hash-bound shared FX/spend carry-forward; do not
   reset spending, infer a refund from an error or create a new CAD25 allowance.
5. Durably consume the single H authority **before** the POST, even if transport
   later becomes ambiguous. At most one POST, no automatic retry, SDK retry,
   redirect, continuation, repair, second ID, fallback alias or second sample.

Refusal, length termination, incomplete output, provider schema rejection,
identity/accounting/structural failure, transport ambiguity and failure of the
semantic bar are terminal. Record precondition faults separately from returned
judgment outcomes; neither creates an extra attempt.

Keep unsealed numeric diagnostic counts, hashes, errors and timings on every
outcome, and any received raw response in a closure-gated seal. Bind raw access
to the original frozen human files and exact exclusion map. Preserve diagnostics
before finish/schema checks; raw failure material cannot be used to pick a more
agreeable attempt. Report the new Sol outcome alongside all four original G rows,
the old 401, zero old Sol submissions, new submission count, unknowns and costs.
Practice calibration creates no evaluated-occurrence agreement statistic.

## 4. Precommitted result branches

**If Sol passes G unchanged:** it is the only qualifying candidate and becomes
the proposed research annotator for prospective final-grant formation under G+H.
Retain the other candidates' failures and Sol's earlier non-run entry. Keep G's
input/masking/closure policy, Will's final adjudication authority and Bansal's
human-only exception. Passing this pilot is not general accuracy or grant
ratification. The largest intended study packet still needs the existing
qualification. Do not rewrite grant r2.

**If Sol fails the one permitted generation:** stop and **propose removing the
post-hoc source audit from this study**, with slipped-error measures reported as
**untested**. This replaces G's prospective human-only-scoring fallback. Do not
roll over to a human-only post-hoc audit, restore another model, grow the list,
alter the bar or request a more favorable Sol sample.

A renewed preflight fault means **no Sol judgment**, with zero generation
submissions, not a semantic failure. It permits no silent retry or human-only
rollover. If this one-use exercise consequently yields no qualifying Sol result,
prepare the same audit-removal proposal on feasibility grounds, explicitly
distinguishing the access fault from model performance.

The fallback is a **commitment to propose a scope amendment**, not authority to
remove the audit automatically. Report it for Will's adoption before changing
study scope or report logic, and before evaluated observations. Pending that
decision, do not declare audit coverage complete, default to human-only scoring
or activate a final grant whose measurement claims remain unresolved.

The precommitted fallback proposal must:

- Remove the planned retrospective whole-bundle source audit, including the
  repeat human source judgments and model labels intended to discover missed
  defects in edited and accepted-as-is outputs. Do not replace it with an
  equivalent unrecorded human task.
- Mark **slipped source-error / missed-defect measures and the systematic
  zero-material-escape assessment untested**. No source audit is not evidence of
  no slipped errors. Missing audit scores/denominators are not zero, agreement,
  clean output or a quality pass. Separate observed operational acceptance/edit/
  rejection counts from untested source-audited quality; make the corresponding
  F8 quality/escape claim limits explicit in that later amendment.
- Preserve every observed correction, first/handoff/approved/released hash,
  operational review disposition, mechanical check, later public observation,
  owed notice and timing record. Retain known catches and faults as observations;
  do not turn incomplete source-audit coverage into a complete F9 natural-defect
  denominator or a claim that none occurred. Map dependent forecast fields and
  their untested/unknown coverage explicitly in the later scope proposal.
- Keep ordinary source verification during approval, actual public-defect
  handling, publication gates, incident/notice judgments, formation checks and
  D's service-time accounting. This removes a research audit task, not ordinary
  care in approving or correcting public work. No F1–F7 target or operating rule
  is silently waived by the fallback.
- Preserve all original G/F/Qwen practice outcomes and the known 27.2190514333
  pilot research minutes, including the five-minute estimate. Propose any
  prospective research-work/allocation changes explicitly; do not subtract
  already spent time, assume unknown time was zero, or quietly spend the unused
  source-audit allocation elsewhere.

H itself leaves G's **246** research minutes and **24/150/48/16/8** allocations,
D's **240** service minutes, the **CAD25** ceiling and all other authority intact.
It changes only the unused Sol exception and the precommitted fallback branch.

## 5. Protected lineage, verification and final report

At implementation use the latest explicitly adopted protected lineage. The
current parent is G,
`harness/records/phase-b2/protected-before-20261207-g.json`, SHA-256
`98a6e4e7856eeba0186e8f7961241a6b1e7668645186a813ecc5f12a1d03325e`.
Copy its entries and add only the adopted H filename/hash to the protocol
dictionary. Preserve every parent entry, all six protected sets and the checklist;
no changed protected file may be rehashed into permission. Old G/F baselines and
verification evidence stay unchanged.

Add targeted offline tests for the original zero-submission fault classification,
exact G body/messages/schema/pass-bar reuse, only-one-Sol authority, stale-key
handling without leakage, no other candidate restoration, cap carry-forward,
closure/exclusion binding, failure diagnostics, no retry on ambiguity, and the
success/failure/fault branches. Preserve all original assertions and G's validators.
Run `python -B verify_phase_b2.py` in non-elevated PowerShell, putting new outputs
under H's records directory. Report actual counts and protected results; G's
historical **406 passing tests** are not a claim about unimplemented H.

The final grant must incorporate H, the actual Sol result and either its selected
annotator contract or a separately adopted audit-removal scope/claim amendment.
G's original human-only result remains historical evidence; it is not the active
fallback under this ruling. No r2, formation, original pilot, seal or private
config is changed by preparing this proposal. No pushes.

**H adopted. The one unused Sol slot is active only after successful offline verification
and its stated preflight gates. No redundant run permission, retry or other candidate is authorized.**
