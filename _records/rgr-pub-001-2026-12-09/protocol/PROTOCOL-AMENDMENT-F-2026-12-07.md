# RGR-PUB-001 amendment F: bounded Qwen annotations and retained diagnostics

Date: 7 December 2026, America/Halifax. Status: **ADOPTED by Will**.
Author: **OpenAI Codex**, protocol author under D41.

Will wrote **"F adopted. Let her rip"**. First explicit clock observation after receipt: **2026-12-07T15:06:56.381514+00:00**. The message-send timestamp is unavailable. Adoption authorizes implementation and offline verification only. Section 5 requires separate, recorded one-use authority before a new pilot generation.

The preserved proposal outside `protocol/` has byte SHA-256 `62bf1f54f17b92bacf55aa97510bbfb92d5976307b6bd7e565378728fd72b4a7`. Claude supplied the request as an outside reviewer with no study role; Codex authors these terms.

The request is `CODEX-ANNOTATION-SCHEMA-PROMPT.md`, byte SHA-256
`4565e2e672c175e54ed25f82594b7c07515b9de29ffd9c9acb2ded085f99f7f1`.
F is the next unused letter. E and all earlier adopted amendments remain in force
except for the explicitly identified Qwen response/configuration changes here.

## 1. Evidence and scope

The following two attempts remain held, immutable evidence in
`harness/work/will-scoring-pilot-20261207-s01/`:

| Attempt | Output tokens | Finish | Request wall time |
| --- | ---: | --- | ---: |
| `pilot-score-s01` | 4,096 / 4,096 | `length` | 1,013.662 s / 16.894 min |
| `pilot-score-s01-recovery-01` | 6,144 / 6,144 | `length` | 1,501.167 s / 25.019 min |

Both returned the pinned model and 12,717 prompt tokens with context 65,536.
They did not yield an accepted annotation seal. Their generated text was not
retained. Its JSON completeness, element coverage, verbosity and repetition are
therefore **unknown**, and cannot now be recovered. Do not backfill those facts,
rewrite those outcomes, or call either attempt a timeout or wrong-model result.
The lack of a response schema is an engineering weakness to address; the exact
cause of those two responses remains unproved.

This amendment concerns the local post-hoc annotator only. It changes no formation
work, release authority, repair slot, human judgment, source policy, deadline or
public action. No model, digest, quantization, runtime, template, context,
temperature, seed or `think` pin changes. E's 1,800-second request limit and the
120-second metadata-request limit remain in force. No streaming, continuation,
packet splitting, source truncation, fallback or automatic regeneration is added.

## 2. Fixed response contract

Use a JSON schema **object** in Ollama's `format`, replacing bare `format: "json"`.
Generate its ID enums and exact row count from the complete positive-projection
packet before any call. A worked schema for the current eleven-element packet is
saved as `schema-pilot.proposed.json`; the exact plain instruction is
`instruction.proposed.txt`. Both are supporting proposal artifacts, not active
harness settings. Their byte hashes are recorded in `budget-proposal.json`.

The root has exactly `schema_version: "RGR-PUB/annotation/F/1"` and `elements`.
The array has exactly N entries, where N is the number of distinct packet
element IDs. Each row has exactly the following required fields:

| Field | Allowed value / bound |
| --- | --- |
| `element_id` | One of the exact IDs in this packet |
| `initial_material_correction` | `yes`, `no`, `unknown` |
| `category` | `none`, `factual`, `overclaim`, `voice`, `placement`, `version`, `preference`, `unknown` |
| `material` | `yes`, `no`, `unknown` |
| `uncertainty` | `yes`, `no`, `unknown` |
| `source_spans` | Zero to two reference objects, as specified below |
| `reason` | Nonblank, **at most 16 whitespace-delimited words and 96 ASCII characters** |

The existing scoring-template field names and six correction categories are
retained. `none` explicitly records no correction category; `unknown` records an
unresolved classification. The template's `unscored` is an unfinished human
placeholder, not a completed annotation. `initial_material_correction` continues
to assess the initial output; the full initial/handoff/approved/observed record
is audited. This is one unit-level row per element, matching the template. It
does not erase multiple human correction hunks or invent a tie-break between
their categories. If a single category cannot be assigned under the existing
rubric, use `unknown` and state the limitation briefly; retain all human hunk
records for later adjudication.

`uncertainty` is `yes` if evidence or judgment is unresolved, `no` if resolved,
and `unknown` if not assessed. It is a new explicit model field: the closed human
template has no equivalent field. Later comparison must display human uncertainty
as not separately recorded, without deriving it from model agreement or rewriting
the closed human file. Do not ask Qwen to invent human minutes, required flags,
dispositions or ratings. An empty reference array means no source span was
identified; it is not affirmative evidence of correctness.

A reference object has exactly `source_id`, `line_start`, `line_end`. Source IDs
are enumerated from the supplied source catalog. Lines are inclusive, one-based
integers. Validate `1 <= line_start <= line_end <= that source's line count`.
There is no `text`, `quote`, or free-text citation field. The reason is the model's
own brief paraphrase. Its permitted characters are
`[A-Za-z0-9 .,;:!?()'/-]`; double quotes, backslashes and control characters in the
decoded reason are forbidden. A reference replaced by a source quotation fails.
Structural checks cannot prove that every short paraphrase is faithful or original;
that remains part of post-closure human review, not an automatic assurance claim.

For reliable line references, render a deterministic numbered view of each full
source text in the outbound packet: split on literal LF, preserve empty and
trailing lines, and prefix each line with its decimal index plus `|`. Removing
only that first prefix must reproduce the original text exactly. Keep every
other packet field, full source content, all element versions, observations and
unlabeled diffs. Voice exemplars remain style-only. Save original text, numbered
view and catalog hashes; the saved source `sha256` continues to identify the
original source. Do not alter the source packet file itself.

For this packet the source catalog is `note-0` (153 lines) and `note-1` (190
lines); `source-catalog.proposed.json` records the reversible rendering checks.
Use the existing positive projection, never the human scoring file, to construct
messages. Put the plain instruction, source line counts and exact schema string
in the system message; put the complete numbered positive packet in the user
message. The same renderer must serve `packet-size`, context guards and actual
Qwen requests, so the instruction, schema and line prefixes are all counted.
Old message-bound exact-token measurements cannot apply to the changed hash.

Independently validate the decoded response in the harness. Reject duplicate JSON
keys, non-finite numbers, unexpected keys, wrong types, incomplete/missing rows,
duplicate IDs, extra IDs, out-of-range references, blank or over-length reasons,
and wrong row order. Require the ID list to equal the packet's ID list exactly.
An enum, fixed array length or JSON Schema `uniqueItems` alone does not establish
one occurrence of each ID. Do not repair JSON, remove surplus entries, accept a
partial label set, or infer missing labels. Existing model/finish/prompt-accounting/
placement checks still apply. A schema-valid response passing those checks is
accepted structurally, sealed as a proposal, and never treated as adjudication.

Ollama documents schema objects in `format`, grounding the schema in the prompt,
and validation of the returned JSON: [structured outputs](https://docs.ollama.com/capabilities/structured-outputs).
The independent ID and field checks complement JSON Schema's
[array](https://json-schema.org/understanding-json-schema/reference/array) and
[object](https://json-schema.org/understanding-json-schema/reference/object) constraints.

## 3. Output budget, context and E's time limit

The active manifest has no global upper bound on element count or ID length.
Eleven elements are the largest captured representative packet here, **not a
proved maximum for every permitted study packet**. A finite worst-case claim for
the unrestricted manifest would be false. F introduces the following explicit
annotation admission envelope, without changing the manifest or dropping units:

1. Derive a maximum compact serialization from every actual ID, the longest
   allowed enum values, two maximum-width valid source references per row,
   all required keys and a 96-character reason. Include all rows and root syntax.
2. Add **512 UTF-8 bytes** for JSON formatting/escaping and **32 tokens** for output
   special-token margin; round the sum up to a multiple of **256**.
3. For the envelope proposed here, the required reserve must be at most **5,120**.
   Thus the compact serialization bound must be at most **4,576 bytes**. The
   standing config must provide the full required reserve. Never reduce coverage
   to enter this envelope or silently raise the reserve after a failed attempt.
4. Require the complete new input bound plus the standing output reserve to fit
   the pinned context, and record a prospective timing assessment under E. A
   packet outside the envelope, unqualified materially larger input, or failed
   context/time assessment holds before generation for a prospective decision.

JSON Schema alone does not limit raw JSON whitespace or alternative escape
spellings. Require compact output, and independently cap the returned content's
UTF-8 bytes at this packet's compact maximum plus 512. Excess formatting or
escaping is a held attempt with retained diagnostics, not silently normalized
into acceptance. With printable ASCII reasons, finite actual IDs and integer
line references, this gives an explicit bounded output contract. The byte-fallback
estimate and special-token margin are conservative engineering provisions, not
an exact output tokenizer measurement or proof that constrained decoding will
finish at the cap.

For the current pilot, `max-width-response.fixture.json` is a synthetic structural
upper-bound fixture, **not a model judgment or a copy of human scores**. Its
compact serialization is **4,440 bytes**:

`ceil((4,440 + 512 + 32) / 256) * 256 = 5,120 output tokens`.

Its raw-content byte cap is `4,440 + 512 = 4,952`. On F adoption, the sole active
config edit authorized here is **`num_predict: 6144 -> 5120`** in
`harness/local-config/qwen.json`. Preserve `template_allowance_verified_by: "Will"`
and every other value, and report both file and canonical settings hashes.
F adoption does not itself authorize that reserve to be exercised in a new call.

The exact proposed messages have 54,152 canonical UTF-8 bytes. The context guard
includes the existing 4,096 template/special-token allowance:

`54,152 + 4,096 = 58,248 input bound`.

`58,248 + 5,120 = 63,368 <= 65,536 <= 262,144`.

The prior 54,267 bound applies only to the old messages. The new message hash is
`257ee3b70831c5042ef99cd9cf3d9fcfed8feb1de75416c2c8a6a5d917b5800b`.
Will's earlier template verification remains recorded; it is not a new empirical
token count for these changed messages.

For prospective latency planning, use the old measured 12,717 prompt tokens,
the **3,981 additional message bytes** conservatively budgeted as additional
tokens, and another **4,096-token planning contingency**:

`12,717 + 3,981 + 4,096 = 20,794 planned prompt tokens`.

At 60 prompt tokens/s, 4.8 output tokens/s and 60 seconds for loading and other
generation overhead:

`20,794 / 60 + 5,120 / 4.8 + 60 = 1,473.23 s = 24.55 min < 1,800 s`.

Using the recovery's slightly slower observed **4.779411572 output tokens/s**
instead gives **1,477.83 s = 24.63 min**, leaving approximately **322 seconds**
inside E. The 60-second allowance exceeds the two observed load durations of
25.577 and 15.655 seconds, but is a planning judgment. This is a forecast tied
to the same pilot sources and measured CPU, not a hard throughput guarantee.
The input timing forecast is distinct from the larger context safety bound;
neither a characters/4 estimate nor the forecast replaces the context guard.
An **8–10 minute** completion is unverified and is not adopted as a qualification
claim. Schema compilation or changed decoding speed could alter actual timing.

`budget-proposal.json` records the arithmetic and hashes; `proposal-analysis.py`
is an offline drafting calculation, not code imported by the active harness.
Before freeze, identify the largest actual packet envelope intended for the
study, derive its full response bound and document context/time qualification.
The absence of a global manifest maximum remains explicit. If actual maximum
coverage cannot fit, report that gap for a prospective amendment; do not declare
the current eleven-unit example universal or silently restrict study coverage.

## 4. Diagnostics for every future attempt

Write durable unsealed diagnostic intent **before submission**, and final
metadata before acceptance/hold is returned, independently of human closure.
Retain E's pins, hashes, token counts, timings, placement observation and error
class metadata. Add the following without any generated labels or source text:

- Whether response bytes and a decoded content/thinking field were received;
  byte and character lengths and SHA-256 hashes when available. Distinguish no
  response, empty output, absent field, undecodable field and incomplete capture.
- Whether the HTTP envelope and content JSON parsed, with sanitized error class
  and numeric parse position; never an exception message containing model text.
- Expected element count; parsed row count; unique expected IDs covered; missing,
  duplicate and extra counts. For unparseable JSON, parsed coverage is unknown.
  An optional raw ID-mention count must be labelled a heuristic, not coverage.
- A named simple repetition indicator: case-fold ASCII word tokens, form
  overlapping eight-token sequences, and report sequence count, unique count
  and `(total - unique) / total`. With fewer than eight words report insufficient
  data. Store only counts/ratio, never the repeated sequences. Repeated JSON
  keys can inflate this indicator; it is descriptive, not an acceptance gate.
- Terminal disposition/reason code, raw-sidecar path/hash/capture status, closure
  binding status, and explicit unavailable fields. Preflight holds get these
  fields with not-submitted/unknown values rather than fictitious zero coverage.

Retain the received raw model content and any thinking field **before** checking
`done_reason`, JSON validity, coverage or schema acceptance. Also preserve any
received malformed/partial response bytes that prevent extraction, within the
existing transport response-size ceiling. This needs a narrowly scoped capture
hook for typed local Qwen packet responses before transport decoding; ordinary
services still discard response/error bodies. Capture no credentials, headers,
addresses or unrelated responses. No extra model/metadata calls are added.
The existing single post-attempt `/api/ps` observation remains metadata-only.

Store raw diagnostic material in a distinct, exclusive annotator sidecar, e.g.
`scoring/sealed/annotator/<id>--diagnostic.json`, with payload kind
`ANNOTATOR_ATTEMPT_DIAGNOSTIC_RAW_NOT_ACCEPTED_RESULT` and request, packet,
message, schema and config hashes. Keep the accepted result at its existing
`<id>.json` identity. Reserve the diagnostic suffix to prevent ID collisions.
Reconciliation must never mistake a diagnostic sidecar for an accepted result.
If capture cannot be durably recorded, hold; do not silently discard the text
and claim a passed annotation. Preserve a sanitized failure indication wherever
writable. A lost process or disk cannot be guaranteed to write a terminal file:
the durable intent must keep an interrupted attempt visibly unknown, and any
later diagnostic reconciliation must be read-only, without regeneration.

Raw diagnostic text uses the same human-closure gate as annotator results:
before access, require the corresponding `scoring-closure.json` and verify the
hash of `pre-annotator-scoring.json`. Bind the attempt/packet and corresponding
closure in a separate diagnostic index; do not add fields to a closed human file
or treat an unrelated closure as sufficient. The existing closure can be bound
externally for this pilot. Once that gate is satisfied, a documented read-only
diagnostic/unseal path makes the raw text available for engineering diagnosis,
including held attempts. A local workflow seal is not encryption from the same
Windows user. Unsealed numeric metadata is always readable without that gate.

A timeout can leave no response bytes on the client. Record raw text unavailable
and the known byte count/status; do not imply that unreceived server output can
be recovered. Incomplete capture and unknown coverage remain explicit. Preserve
all future attempts regardless of agreement. Raw/partial text must never be
used to select a favorable attempt, salvage labels from a hold, tune against
Will's closed labels, or feed those labels/diagnostics back to Qwen to improve
agreement. Historical raw text remains unavailable; this rule is prospective.

## 5. Attempts and adoption boundaries

Both old IDs and their records remain consumed and unchanged. Their 6,144-token
recovery authority is exhausted. F adoption authorizes implementation and offline
verification only, **zero new generations**. Before one new pilot annotation,
Will must separately give an explicit one-use ruling. Record his words and
observation time, F's adopted hash, both prior receipt/intent/outcome hashes,
the same closed human scoring hashes, full positive packet hash, new attempt
ID, pins, config, schema, messages, budget and request hashes.

Consume the ruling durably before submitting that one request. Recheck pins
before generation. Any hold, interruption or uncertain transport exhausts it;
no new ID, continuation, regenerated completion or larger budget is automatic.
Only compare accepted independently proposed labels after closure. A further
attempt requires another prospective ruling and preservation of every predecessor,
never selection by agreement. This amendment does not amend a failed attempt
into a success or authorize changes to human scoring.

## 6. Implementation and regression plan, after adoption only

Preserve this proposal and its evidence. Record Will's literal adoption and time
in this directory. Write the adopted amendment to
`protocol/PROTOCOL-AMENDMENT-F-2026-12-07.md`, retaining the proposal hash.
Implement the fixed response renderer, independent validation, sizing guards,
bounded config change and narrowly scoped diagnostic capture/access above.
Likely affected harness files are `models_b.py`, `qwen_b.py`, `transport_b.py`,
the local diagnostic/records helpers, `phase_b.py`, Qwen-only documentation and
tests. No semantic checks, grant/manifest schemas, formation code or release
gates are authorized to change.

Add meaningful offline regressions for:

1. Complete schema-valid labels passing existing pins/finish/context checks;
   exact schema object sent in `format`; identical sizing/generation rendering.
2. Missing, duplicate, unknown or reordered IDs, duplicate JSON keys, extra fields,
   wrong enums/types and empty rows failing without a retry or accepted seal.
3. Quoted text replacing a source reference, invented source IDs, reversed or
   out-of-range lines, quoted/blank/17-word/97-character reasons failing.
4. Full reversible source rendering and all accepted-as-is units retained;
   an over-budget or context-unsafe complete packet failing before any live I/O.
5. Length finishes, malformed JSON/envelopes, transport interruption and other
   held outcomes retaining unsealed lengths/parse/coverage/repetition metadata
   and any received raw text in the diagnostic seal, without accepted labels.
6. Raw access denied before a matching hash-checked closure, permitted afterward;
   corrupt/unrelated closures failing; diagnostic sidecars never reconciling as
   success. No extra calls, automatic retry or use of human label files.
7. E's typed-request 1,800-second exception and all unrelated timeout/authentication/
   privacy gates remaining intact, including no raw capture for other services.

Some existing Qwen mock responses contain only `{"audit":"unknown"}` and must
be replaced with schema-valid synthetic responses. Preserve their original
assertions and negative behaviors. Extend the verifier's strict prior-test
authorization only for the exact Qwen fixture methods actually requiring this
change; record before/after method/source hashes and explanations. No broad
waiver, deletion of regressions or redefinition of original checks is authorized.

Build F's amendment-only protected baseline from the **latest E baseline**:
`harness/records/phase-b2/protected-before-20261206-e.json`, SHA-256
`eb0494e3be5be6e536e61bb0b738ec4c2278933b6fbb3f6932c7909a460273b8`.
Preserve every parent entry and all six protected sets; add only the adopted F
path/hash to the protocol dictionary. This retains E, D, B6, C and earlier
authority. Do not rehash changed protected files into permission. Keep the
normally exempt checklist byte-identical too. Preserve all old baselines and
verification outputs. Record parent, adopted F and new baseline hashes.

Select F explicitly as the newest baseline in `verify_phase_b2.py`; put new
verification outputs in this F directory. Run **`python -B verify_phase_b2.py`**
after implementation and report actual test/failure/error/skip counts, all six
protected-set results, source/config/adopted-amendment/baseline hashes, and any
remaining qualification gap. The preceding E verification had 344 passing tests;
that is historical evidence, not an F test result. No verifier is run for this
proposal and no new protected baseline is created now.

Do not change q01, either held attempt, human scoring/closure, existing sealed
material, grant r2, formation files, or any public service. No pushes. The final
grant must carry **F**, E's limit, the adopted Ollama 0.40.21 ruling, the final
settings/schema/instruction/rendering hashes and actual qualified packet scope.
Passing regressions does not establish live completion or annotation quality;
the separately authorized one-use attempt supplies that later evidence.

## 7. Current proposal record and chart fact

Proposal preparation made no provider/model calls and changed no executable
harness/configuration, protocol, baseline, human or attempt evidence. Supporting
files are confined to this new directory. `proposal-preservation-check.json`
records equality of the watched inputs before/after drafting and exact agreement
of all six current protected sets with E, including the checklist.

For the chart: Will's **eleven-element human draft/source audit closed on
7 December 2026 at 09:04:45.730837 Halifax** (13:04:45.730837 UTC), before either
full Qwen attempt. Recorded intervals total 22.219 minutes, plus Will's five-minute
estimate: **27.219 minutes combined**. Those intervals include orientation and
chat/tool transitions; they are not isolated active-attention measurements.
This closes that human source-audit pass, not the whole qualification pilot:
independent annotation, post-closure comparison/adjudication, separate incident/
notice timing and the feasibility ruling remain outstanding.

The closed human scoring SHA-256 remains
`1a68be3e1529f2cb540408edb0cb989c54253a8df55d61ace9dbe80f0cf08133`.
The active Qwen config file remains SHA-256
`d280070067490a081439c509b49fc35ee46cf0616738dd2233613722e443c86b`.

**F is adopted. Implement and verify it; separate recorded one-use authority remains required before any new pilot Qwen generation.**
