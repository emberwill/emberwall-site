# RGR-PUB-001 amendment B5 for step-11 checks and executor context

Date 5 December 2026, America/Halifax. Status **ADOPTED by Will**.
Will wrote **"B5 adopted"**. First clock observation after receipt was
**2026-12-05 18:48:08.1421368 UTC / 14:48:08.1421368 America/Halifax**.
The exact message send timestamp is unavailable. Effective prospectively from
adoption. The proposed bytes are retained separately with SHA-256
`16e9fa173157bf00a5158abb0374435a875730e6aa94129a4e0e8e4d088eb6b1`.
The prospective adoption language below is preserved from that proposal.

Author **OpenAI Codex**, non-executor-family check and protocol author under D41.

Will instructed Codex to read and carry out CODEX-STEP11-CHECKS-PROMPT.md, whose
SHA-256 is `75ee66d3397f02b496c19fc7523bb5c0459a6762674b565c65322e3d9b93f029`.
The first clock observation after the resumed instruction was
**2026-12-05 18:35:43.0838979 UTC / 14:35:43.0838979 America/Halifax**.
The interface does not expose the message send timestamp. The task prompt records
Will's earlier words at **13:51 Halifax on 4 December 2026**, **"Codex has lots of
usage to do R2 and the step 11 fix."** Claude relayed the diagnosis as an outside
reviewer with no study role. Codex authors the provisions below.

This amendment takes effect prospectively when Will explicitly adopts B5. Its
implementation follows adoption. The original rc1 text and historical check
receipts remain evidence under their recorded versions. The current task
instruction authorizes preparing this proposal and performing the original
offline verification. It does not record adoption of this new text.

## C31 classification payload

Every newly generated classification payload has exactly six string fields.

| Field | Contract |
| --- | --- |
| `rubric_id` | Exactly the pinned `RGR-PUB/v03-rubric/1-Codex` |
| `rule_id` | The selected rule identifier, one of the six leaf IDs below |
| `leaf` | The same selected rule identifier, exactly equal to `rule_id` |
| `content_treatment` | The treatment paired with that leaf |
| `deposit_action` | The deposit action paired with that leaf |
| `version` | D20's numeric version without a prose `v` prefix |

| `rule_id` and `leaf` | `content_treatment` | `deposit_action` |
| --- | --- | --- |
| `R1_INITIAL` | `initial_note` | `new_record` |
| `R2_REVISION` | `revision` | `new_version` |
| `R2_ADDENDUM` | `dated_addendum` | `new_version` |
| `R3_SITE` | `site_only_fix` | `none` |
| `R3_METADATA` | `metadata_only_fix` | `metadata_correction` |
| `H_HOLD` | `hold` | `hold` |

C31 requires all six fields, rejects extra fields, checks `rubric_id` against
the pin, checks `rule_id == leaf`, and applies the existing evidence, version,
retained-decision and treatment/action requirements. Missing `rubric_id` produces
a specific failure. Historical five-field payloads are evaluated as saved and
fail that new requirement. The checker never infers or inserts an omitted ID.
The original step-11 classification will therefore still fail the new C31.

The Gemini JSON response schema and executor context describe each field's
meaning. The pinned rubric ID and permitted selected-rule values are explicit
in the schema sent to the executor. Newly constructed scripted fixtures use
the six-field contract. Existing saved fixtures and handoffs retain their bytes.
The payload contract is identified as `RGR-PUB/classification-payload/B5/1`.

## C32 prefixed version grammar and trace coverage

D20 continues to permit `v0.1` in human prose. Recognize a lowercase ASCII `v`
immediately followed by a complete numeric version with two or three numeric
components, such as `v0.1` or `v1.2.3`. Boundaries must prevent partial matches
inside identifiers, URLs, DOI tokens, longer dotted sequences or malformed
versions. Existing URL and DOI recognition keeps precedence for those tokens.
Bare `v0`, malformed versions and unrelated vocabulary receive no exemption.
Identify this grammar as `RGR-PUB/version-tokens/B5/1`.

The prefix is presentation syntax. The complete numeric core is a factual
version and needs exact contiguous trace coverage to an allowed source version
or the manifest version. A trace covering the numeric core of `v0.1` and the
exact source span `0.1` is valid. A trace of a complete `v0.1` to that same
complete source text is also valid. Existing valid fact-kind traces covering
the complete numeric core retain their coverage. The saved step-11 traces use
this numeric-core form. A prefix alone, a partial numeric component, unrelated
surrounding prose or a coincidental substring inside a longer version cannot
establish version coverage.

Source snapshots and roles still pass their existing integrity and authority
checks. Exact numeric equality is required. An absent permitted version, such
as `v0.2` with only `0.1` authorized in the manifest and sources, is a failure.
A fabricated trace, changed source snapshot or mismatch between traced numeric
cores is a failure. Missing coverage for an otherwise authorized version remains
unknown under the existing evidence rule. A permitted source version elsewhere
does not provide coverage without a valid trace for the output occurrence.

The vocabulary scan recognizes the complete grammatical version token as one
unit and applies the version coverage rule to it. It no longer treats the
`v0` fragment of a valid `v0.1` as an independent vocabulary item. CONNECTIVES,
its hash and `RGR-PUB/connectives/1` retain their exact bytes and contents.
Other number, quotation, privacy, URL and forward-brief rules keep applying.
C30's dependency on C32 receives the same prospective version identification.

## C28 section format and executor instruction

The executor receives the exemplar's literal recurring section conventions,
including the required punctuation and where a note title appears.

```text
New this week: **<approved title>**
Updated: **<approved updated-note title>**, now version <approved version>
Earlier notes: <approved Markdown links>
Next, planned for <brief-authorized date>: <brief-authorized title>.
Will
```

The manifest's required and allowed section inventory governs which sections
appear. A Next line still needs exact weekly-brief authority. The title-based
subject policy and existing length profiles continue to apply. Numeric profile
measurements and format instructions can be supplied independently of a
same-work voice example.

C28 keeps rejecting Markdown headings and other differently formatted section
markers. When a known marker appears in another form, report its actual line
with the specific failure reason, for example
`section marker format differs from exemplar: '## New this week'`.
The existing required/allowed marker validation remains effective for genuinely
missing or extra sections. Detect malformed markers even when a valid required
marker also appears elsewhere. Preserve duplicate-section failures.
Heading syntax receives no new permission from B5.

## Same-work exemplar exclusion and the qualification limitation

The audit reconstructs the exact original context and response schema with
hashes matching the saved handoff. That context contained **zero voice
exemplars**. Its only supporting-manifest entry was `support.json`, typed as
bibliography. The finalized note's front matter contained a description exactly
equal to the approved Zenodo description. Both the drafted Zenodo description
and a contiguous paragraph of the drafted email reproduce it exactly. The
drafted Reading blurb also equals the existing excerpt supplied in
`prior_records`. The source of this reuse is established by the input bytes.
The proposed voice-exemplar explanation in the task prompt is unsupported for
this particular request.

Nevertheless, every newly built fixture, pilot packet and occurrence model
context must exclude approved output exemplars associated with any current
work. Association is by work or note identity across versions and alternate
output filenames. A combined email associated with multiple works is excluded
when any represented work is current. The builder records which candidate
exemplars were excluded and why. The normal occurrence context builder applies
the same exclusion before model projection, and model projection checks the
result again so a caller cannot reinsert a same-work exemplar. The practice
annotation packet excludes exemplars of either of its current works.

Implementation uses the manifest's current note slug, title, note URL and
available predecessor work/concept identity, together with the approved
exemplar's recorded title mapping and note links. File renaming and a changed
version do not remove an identity match. Existing confirmed mappings and
front matter are read as evidence. Their protected source files are preserved.
Unknown exemplar identity is recorded and excluded from model voice context
until its association can be established from approved evidence. No replacement
voice text or new source is invented.

The authorized finalized note and necessary factual/history evidence continue
to be supplied in their declared roles. The observed reuse of its description
and prior-record prose must be disclosed. **This step-11 draft cannot be used as
evidence of drafting quality.** Its value for this task is offline regression
evidence about checks on a preserved real draft.

## Implementation, verification and offline re-check after adoption

Assign `RGR-PUB-001/checks/B5/1` to revised C28, C30, C31 and C32 receipts and
new fixture check-version declarations. Other check identifiers retain their
existing version. Record the classification contract and version grammar IDs
in the relevant observations. Preserve every original receipt.

Regression coverage includes all of the following cases.

- Correct six-field classification passes, with the existing retained-decision
  holds exercised. Missing or wrong rubric ID, mismatched rule/leaf and wrong
  treatment/action fail. Newly built schema descriptions reach the wire schema.
- Both permitted version forms have complete trace coverage. An invented
  `v0.2`, a partial or mismatched trace and fabricated source evidence fail.
  Missing coverage stays unknown. Invalid version fragments, URLs and DOIs
  retain their appropriate rules. The connective inventory hash is unchanged.
- Plain exemplar section lines retain their expected behavior. Heading-form,
  decorated and duplicate markers fail. Missing sections fail. Executor context
  carries the exact format even when no email voice exemplar is available.
- The fixture builder, ordinary occurrence context and pilot packet exclude
  current-work exemplars. Renamed files, earlier versions, combined emails and
  matching predecessor identities remain excluded. Confirmed other-work
  examples survive. Direct reinsertion at model projection is rejected.

Implement only the targeted source and fixture/test changes needed for these
provisions. The verification runner records explicitly authorized changes to
the affected check source hashes, while retaining the historical original hash
comparison and continuing to enforce all unrelated check/schema/release hashes.
It must not broadly disable its preserved-check assertions. Archive the current
verification, inventory and test log before each replacement run. Run
`python -B verify_phase_b2.py`, retain its actual test count and output, and require
the protected sets to pass against the current authorized baseline.

After adoption, put the adopted amendment in
`protocol/PROTOCOL-AMENDMENT-B5-2026-12-05.md` and preserve these proposed bytes
separately. Give that amendment its own new protected baseline, following the
B3/B4 pattern. Its sole protected-set difference from the B4 baseline is the new
adopted amendment path and exact hash. Every other protected byte, including
the normally exempt checklist, must match. Preserve all prior baselines.

Re-check the saved step-11 handoff offline using its original payloads, traces
and original source/context snapshots. Write new receipts under this task's
record directory. Bind each to the original handoff byte and canonical hashes,
original receipt hash, adopted B5 hash, relevant implementation hashes and new
check versions. Evaluate the saved evidence directly because the new executor
context has a different digest. Do not re-import the handoff as a newly generated
job, replace traces, insert `rubric_id`, edit headings or consume a repair slot.
Report each resulting pass, fail or unknown with its reason. C28 must retain
the heading-format failure and C31 must report the missing rubric ID. The valid
saved numeric-core traces should resolve the `v0` vocabulary gap without
changing other evidence judgments.

Record Will's adoption words and first clock observation, all before/after
hashes, regressions, verification output and new offline receipt paths in
`harness/records/phase-b2/STEP11-CHECKS-20261204.md`. That requested filename
refers to the qualification day. Record the actual implementation dates.

This task authorizes zero live provider calls and zero pushes. The one-initial
and one-defect-linked-repair job cap still governs. B5 authorizes no repair or
new provider attempt. The q01 evidence, private configuration, sealed material
and formation/R2 files retain their bytes. The amendment changes no provider
model, generation setting, transport allowance or standing publication authority.
