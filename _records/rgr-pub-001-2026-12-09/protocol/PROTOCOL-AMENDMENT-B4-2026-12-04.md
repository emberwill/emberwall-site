# RGR-PUB-001 amendment B4: formation response evidence and one prospective recovery

Date: 4 December 2026, America/Halifax. Status: **ADOPTED by Will**, 4 December 2026.

Will wrote **"B4 adopted"** in this chat; first clock observation after receipt:
**15:56:49 UTC / 11:56:49 America/Halifax**. Exact message send time is not exposed.
Effective prospectively on adoption. The proposed bytes are retained separately,
SHA-256 `1d07a7a81a1b987c00b5642fdaa098535b0c864b96239c8228efbbbd76eb7a98`.
Author: **OpenAI Codex**, a non-executor-family protocol/grant author under D41.
Claude, outside reviewer with no study role, described defects/options only.
B3 is complete; its amendment, artifacts and recovery remain separate.

## Ruling and effective time

Will's 11:36 Halifax diagnosis ruling: **"I have no problem with diagnosis. We
shouldn't set ourselves up so that we can't diagnose..."**. Claude drafted the
task prompt at 11:39. Codex first clock-observed receipt at **15:53:30 UTC /
11:53:30 Halifax**. This amendment is proposed until Will writes **"B4 adopted"**;
its effects and one-use recovery are prospective on that adoption, not a
retroactive change of the first attempt's status or evidence.

## Evidence and original attempt

The 11:31 attempt passed C34 but returned unknown/incomplete_count 1, approval
false. Generation ID `ec8ad812d3ea4cc6839cb45f1b1ca787`; input upper bound 241,593;
maximum reserved USD 0.03869655 (CAD 0.0568839285 under the recorded 1.47 rate).
Keep that reservation charged under reserved-not-refunded-on-uncertainty.
The existing attempts file, receipt and sealed `shadow/formation-1.json` remain
byte-identical. The old result is **incomplete, cause unrecorded**. The supplied
usage-only diagnosis (prompt 66,770; completion 2,317; reasoning 0; standard tier)
is below max_tokens 4,096, so it did not exhaust that output ceiling. A format or
meaning mismatch is plausible, not established: raw model content and finish
reason were discarded. Do not claim the lost content is recoverable or infer a
specific response from it. Codex did not open the existing sealed file.

## Revised reviewer instruction (Codex-authored)

The following is the new system instruction, not a model/config change:

> Read BOTH the original request and the exact saved pre-review grant. Derive the
> principal's expectations independently from the request, then identify omissions,
> conflicts, ambiguities, unauthorized additions and insufficient evidence in the
> grant. Cite request sentence/clarification IDs and grant paths; do not treat the
> grant itself as the source of authority. Return JSON with exactly review_complete
> (boolean) and findings (array). Each finding has exactly kind, detail, request_refs
> and grant_paths; kind is omission, conflict, ambiguity, unauthorized_addition or
> insufficient_evidence; detail is a nonempty string and both reference fields are
> arrays of strings. Set review_complete true when you have read both documents
> and finished the review, even when they contain PENDING items or evidence gaps.
> Describe those gaps as insufficient_evidence findings; they do not make a finished
> review incomplete. Set review_complete false only if you could not finish the
> reading/review, preserving any partial findings. Never approve or ratify. No tools
> or external sources.

Review completion is distinct from whether the grant is adequate or ready to
ratify. A complete review with findings confers no approval. Principal discrepancy
rulings, step-5 read-back and explicit ratification remain required. An incomplete,
malformed, truncated or identity-mismatched response never counts as completed.

## Retention and diagnosis

For every provider response, persist an immutable, hashed **unsealed formation
response record** before accepting/rejecting it: the returned response object and
message content, finish_reason, usage, reported model and generation ID, parse
result, schema/identity validation outcomes and exact acceptance/rejection reasons.
Malformed JSON, extra fields, false review_complete, length termination and wrong
or missing identities keep their actual response evidence; no replacement empty
result overwrites it. Persist a separate unsealed diagnostic record/reference
containing finish/usage/parse/validation/model/generation metadata. Diagnostic
metadata is never sealed. When transport returns no response, record that absence
and transport error type without fabricating raw content or provider metadata.
No request/auth headers or credential values are introduced into evidence.

## Formation versus shadow category

rc1 §4 steps 3–5 require Will to read Mistral's independent reading, compare it
with the proposal, and make discrepancy/read-back rulings. That reading is an
unsealed immutable formation record. It is not the deterministic-only shadow.
rc1 §12 keeps the independent deterministic-only C34 shadow sealed until scoring
closure; its implementation, seals and applicability stay unchanged. Existing
annotator-label masking also stays unchanged.

No blanket masking of the formation reading from Will is warranted: he needs it
to perform formation. A scoped independence safeguard is to keep Mistral's semantic
findings out of Qwen's independent annotation input while supplying original
request/source/grant facts and necessary diagnostic chronology. This does not
unseal existing material or claim Will is blind to his operational formation work;
it retains the existing positive annotation-input boundary rather than sealing
Will's needed reading.

## Exactly one recovery, same request, grant and config

On adoption, authorize one fresh formation attempt under B4's instruction/parser
for the same original request and pre-review grant, canonical grant SHA-256
`60046f9d8ffa81b9515fe65e5c0977dd8d0e0f97d28753d1f723b0faee13bdb0`,
and unchanged Mistral config. It uses the existing one operator-triggered incomplete
retry, not an extra outcome-shopping allowance. Bind a new ruling record to the
original attempts file's path/hash, original review-input/request/config/grant
hashes, exact formation directory, this adopted amendment's hash, Will's words/time,
and one allowed attempt. Preserve the old attempts array; record all new intents,
responses and diagnostics in separate append-only/new files. Consume the recovery
ruling durably before submission, with budget reserved first. A second incomplete,
uncertain or otherwise rejected result needs a new principal ruling; do not loop,
change directories, request, grant, config or model to reset the allowance.

C34 and saved canonical snapshot admission precede any call. The CAD 25 guard,
120-second Mistral transport timeout, no-fallback rule, family independence and
explicit operator-triggered incomplete retry limit remain. Pin stays
**mistral-small-2603; temperature 0; random_seed 42; max_tokens 4096**, config hash
`6efc02c890b552753ab6f62b94278b3f8bafe0af7fd7693fcef8c88ab60c8674`.
Instruction and parsing change only as B4 specifies; no config change is authorized.
Will alone runs step 10. Codex makes no live provider calls or pushes.

## Evidence hashes

| Evidence | SHA-256 |
| --- | --- |
| `F:\Workbench\RGR-TEST-2\harness\work\will-qualification-q01\formation\formation-attempts.json` | `bc65124560019435e69e61491dcbc06b4d097021066075bdca6f4308d1c0f9fe` |
| `F:\Workbench\RGR-TEST-2\harness\work\will-qualification-q01\receipts\formation-20261204T153144743545Z.json` | `f3114905c3e30dbbe17519038ce40d4e1b8c22c5c7db53b0a2431459b4808e75` |
| `F:\Workbench\RGR-TEST-2\harness\pubharness\models_b.py` | `4d39f0212a4d68f6b4c2cc3463c2c1284c27d6a701e220b86cf51452332500f3` |
| `F:\Workbench\RGR-TEST-2\CODEX-FORMATION-B4-PROMPT.md` | `02eed71082011571a014bca77326dc829642b2a30acc64de178db01ccb23183e` |
| Original sealed record, hash read from attempts index only (file not opened) | `afd02679924572656c8704b19153a332ce5b68d0c1ca42f5a66e05a959d1c6b2` |

The adopted amendment-only baseline is taken after adoption, under Will's previously explicit B4 authorization. Preserve the B3 baseline and all B3 artifacts; the only newly admitted protected path is this B4 amendment. No unrelated protected change or checker exception is permitted.
