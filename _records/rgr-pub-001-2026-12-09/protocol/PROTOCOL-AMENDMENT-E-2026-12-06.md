# RGR-PUB-001 amendment E: local Qwen request limit and latency evidence

Date: 6 December 2026, America/Halifax. Status: **ADOPTED by Will**.
Author: **OpenAI Codex**, protocol author under D41.

Will wrote **"E adopted"**. First explicit clock observation after receipt: **2026-12-06T11:57:28.306796+00:00**.
The message-send timestamp is unavailable. This amendment applies prospectively.
The original proposal is preserved outside `protocol/`, SHA-256
`2171b983717ab954638943572ce6d2ebe4f0fd9f2a48ec1726f0557c374fede5`. Adoption authorizes section 5 implementation; it does
not itself ratify a grant, freeze the study, or create another attempt/repair slot.
In the same message, Will separately authorized one new sizing measurement
after successful implementation and verification. That measurement authority
is recorded in `harness/records/phase-b2/qwen-timeout-20261206/adoption.json`.

## Authority, facts and preserved evidence

Will instructed Codex to read and carry out `CODEX-QWEN-TIMEOUT-PROMPT.md`,
SHA-256 `491e5d0b82418687b7b63cf249d0489fc7e994f7e1de313208b136a32d5611b8`,
and to propose the amendment outside `protocol/` and report before implementing.
Claude wrote that prompt as an outside reviewer with no study role. Codex
authors this amendment; no Gemini-family model authors or reviews its terms.
E is the next unused amendment letter after D; B1-B6, C and D remain in force.

The prompt records Will's hardware statement of 6 December, 07:40 Halifax:
**Intel i7-13700K, integrated graphics only, no discrete GPU, 64 GB system RAM**.
Qwen therefore runs on the CPU in this setup. This is a recorded hardware
limitation, **not a fault merely because CPU inference is slow**. It does not
make an actual timeout, missing result or missed scoring deadline a success.
The hardware statement is attributed to Will; no new hardware probe was run
to prepare this proposal.

Will retained `qwen3:30B-a3b` and separately adopted the runtime pin
**Ollama 0.40.21**. E changes neither that model nor the digest, quantization,
template, sampling, context, output reserve or runtime selection. The existing
runtime ruling must accompany E in the eventual final grant.

The original sizing record,
`harness/work/will-qualification-q01/qwen-sizing-20261206T112557480807Z/`,
shows all live pins matched, context 65,536 loaded, model allocation
25,631,381,257 bytes (23.8711 GiB), and reported VRAM 0. Its single
`num_predict: 1` request ran from approximately 07:27:34 to 07:29:34 Halifax
and held at the 120-second request limit: wall time **120.010757 seconds**,
exit 2, uncertain transport outcome, no returned completion metadata.
`prompt_eval_count` and load duration remain unknown. Template allowance
verification remains **UNCONFIRMED**.

| Read-only source | Byte SHA-256 |
| --- | --- |
| `CODEX-QWEN-TIMEOUT-PROMPT.md` | `491e5d0b82418687b7b63cf249d0489fc7e994f7e1de313208b136a32d5611b8` |
| Original sizing `sizing-summary.json` | `18571ee1ba6f405f0833c3fc252a8e4d229f28cd694fa8134dea2d45b4ff361d` |
| Original sizing `qwen-sizing-result.json` | `02ed721db082b4e6b6fa9277d0613e8530ec4879fc1c6675f485e1afa625f762` |
| Existing runtime `will-runtime-ruling.json` in that sizing directory | `8a8b9f3d9315db09b4b5dd6ca105c766a5d966c2349ec683732ec7a3a98e68ee` |

Qwen annotation remains post-hoc research scoring, needed by **27 December**.
It does not gate a Friday release. This amendment changes no release window,
approval expiry, notice deadline, polling cap, scoring deadline or study date.

## 1. Local packet-generation request limit

On adoption, set the HTTP request timeout to **1,800 seconds (30 minutes)** for
**authorized local Qwen generation requests carrying the annotation packet**.
The current adapter uses `POST /api/chat` on the approved loopback Ollama
origin. An already-supported and separately authorized packet-carrying
`POST /api/generate` is subject to the same limit; E does not add a new
generation route or authorize another representation of the packet.

The exception requires positive identification of the approved local origin,
generation method/path and pinned Qwen packet request. A matching path alone,
a different model, arbitrary local POST, or caller-supplied timeout value
cannot confer this exception. Existing pin, positive-projection, context and
authority checks precede submission. Qualification measurements require their
own explicit scope and durable intent.

| Request | Timeout after E adoption |
| --- | ---: |
| Authorized local Qwen packet generation, as scoped above | **1,800 seconds** |
| Ollama `GET /api/version`, `GET /api/tags`, `POST /api/show`, `GET /api/ps`, and every other Ollama request outside that exception | **120 seconds** |
| Validated Gemini executor generation under B3 | **600 seconds** |
| Gemini models.list, Mistral, Zenodo, Buttondown, SMTP and every other request | **120 seconds** |

Implement the exception as a narrowly scoped harness constant, with the
existing default still 120 seconds and the B3 constant still 600 seconds.
Add no general timeout override or timeout field to local-config or the
grant/manifest schema. Do not broaden hosts, endpoints, tools or live authority.

The 1,800-second setting belongs to **one request**, including model loading,
prompt processing and generation up to the full configured output reserve;
there are no additional 1,800-second allowances for individual phases.
Retain the transport's existing timeout semantics and record observed wall
time separately. This does not authorize streaming, continuation calls,
truncation, splitting, fallback or an enlarged output reserve.

This is a prospective, local-Qwen-only exception to D16's 120-second request
limit and B3's statement that Ollama retains 120 seconds. All unrelated D16/B3
terms remain in force.

## 2. Numerical basis and qualification limit

The largest source-based packet measured for this proposal has a conservative
input bound of **54,267 tokens**, calculated as 50,171 canonical-message UTF-8
bytes plus the 4,096 template/special-token allowance. The standing output
reserve is **4,096 tokens**:

`54,267 + 4,096 = 58,363 <= 65,536 <= 262,144`.

The first inequality covers the standing reserve; the last uses the observed
architecture limit. It does not establish actual tokenization, template
overhead or latency. The one-token measurement and the standing 4,096-token
reserve are distinct.

A 120-second request proved too short to return even that one-token
measurement on this CPU-only machine. The reported allocation and 64 GB RAM
describe capacity, not measured prompt/output throughput. There is no returned
token count or load timing from which to derive a measured full-output bound.

Propose **1,800 seconds**, a **15-fold** increase over 120 seconds, as a
prospective engineering ceiling for CPU loading, the full packet and the
full reserve. For scale, a planning allowance of 600 seconds for loading and
prompt processing would leave 1,200 seconds for 4,096 output tokens:
`4,096 / 1,200 = 3.4133...` output tokens/second. This split is illustrative,
not a measured rate, separate phase cap or guarantee of completion.
The 30-minute ceiling is a deliberate starting judgment under the supplied
hardware facts and missing throughput evidence.

Qualification must report actual performance. A longer timeout alone proves
neither feasibility nor acceptable annotation quality. If the largest allowed
packet and full reserve still cannot complete within the adopted limit and
scoring schedule, record the result and seek a prospective scope or timing
amendment. Do not silently shorten the packet, lower coverage, change model,
extend the deadline or select outputs using human labels.

## 3. Attempts, uncertainty and the historical sizing call

**No new attempt or retry allowance is created.** E changes the time available
to one otherwise-authorized attempt, not how many attempts may be made.
Existing intent identity, C21 reconciliation, total-submission ceilings,
transient backoff, one-initial/one-directed-repair limits where applicable,
budget accounting and held/uncertain-call rules remain unchanged. A timeout
does not prove non-execution or permit an automatic second submission.

Preserve the entire q01 directory, the 07:2x held sizing result, its consumed
intent and attempt journal, all hashes, and all unknowns byte for byte. Do not
reopen that identity, erase its hold, claim that it completed under E, recover
missing counts by inference, or relabel it as never submitted. Whether its
server-side work completed after the client timed out remains unknown.

After E adoption and implementation, **only a further explicit request from
Will** may authorize one new sizing measurement. That is a separately
identified, newly dated engineering attempt linked to the original hold and
E's exact adopted hash. Store its new intent and evidence outside the
unchanged q01 directory, for example
`harness/work/qwen-timeout-E-sizing-e01/`. Do not reuse or clear q01's consumed
marker or use a new ID to bypass an annotation hold or reset a scoring job.

Before that separately authorized measurement, verify pins, use the
harness-exact positive-projection messages, bind packet/messages/request/
config hashes, record the chosen timeout and one-use authorization durably,
and use `num_predict: 1` only for the engineering measurement. Keep only
counts, hashes, timings, placement and sanitized errors; discard generated
text. Neither adoption nor implementation runs that measurement.
No annotation or repair slot is granted.

## 4. Evidence for every submitted Qwen generation attempt

Record generation latency and placement independently of whether a valid
annotation or sealed result is produced. Bind the following metadata to the
durable attempt identity and exact request:

1. Start and completion/error observation times, selected timeout, monotonic
   request wall time, packet/messages/request/config hashes, model/digest/
   runtime/template pins, context and configured output reserve. Record
   whether the model was already loaded if observed; otherwise mark it unknown.
2. Returned `prompt_eval_count` and `eval_count`, and returned
   `load_duration`, `prompt_eval_duration`, `eval_duration` and
   `total_duration` when available. Preserve provider duration units and
   derived seconds. Do not replace actual counts with the requested reserve.
3. One post-attempt `GET /api/ps`, still limited to 120 seconds, including after
   an error or incomplete response when the process remains available. Record
   matching model/digest, allocated `context_length`, `size` and
   `size_vram`, with observation time. Record CPU/GPU placement only to the
   extent supported by those fields and the hardware evidence. These
   allocation figures are not peak process RAM measurements.
4. The response/finish status, validation disposition and sanitized error type
   when present. After timeout, transport error, unavailable placement or a
   missing response field, store the unavailable metric as unknown/null with
   its reason. Do not reconstruct it from an old call or make another
   generation request to fill the record.

Record available metadata before acceptance checks can discard an otherwise
invalid response. Metrics must survive a non-stop finish, malformed result,
identity mismatch or transport exception without converting any of those
conditions to success. Missing required context/placement verification still
holds acceptance. A failed metadata request does not authorize an automatic
retry or another generation. If the process crashes before a terminal record,
retain the pre-submit intent and identify the missing terminal observations
on inspection rather than inventing them.

Do not log credentials, addresses, raw response/error bodies or generated text
in this metrics record. Existing annotation sealing, human-label masking,
scoring closure, unsealing restrictions and output-validation rules remain
unchanged. A count below the conservative bound alone does not verify the
template allowance or exclude truncation. E does not change
`template_allowance_verified_by` from **UNCONFIRMED**.

## 5. Adoption, protected baseline and implementation sequence

**Proposal-stage stop:** create this proposal and supporting proposal evidence
only, outside `protocol/`, then report to Will. Do not implement, rebaseline,
run the verifier or make live calls before adoption.

After Will writes **"E adopted"**:

1. Preserve these proposed bytes and their hash. Record the adoption words and
   first observed UTC/Halifax timestamp without inventing a message-send time.
   Place the adopted form at
   `protocol/PROTOCOL-AMENDMENT-E-2026-12-06.md`, recording any status/adoption
   additions separately from the preserved proposal.
2. Build E's **own amendment-only protected baseline** on the current latest D
   baseline:
   `harness/records/phase-b2/protected-before-20261205-d.json`,
   SHA-256
   `f66b0df859adcc9f4d5e70ba980a423e988883bd77ddd7805e79da4d5d5c5ca1`.
   D already includes B6 and C. Verify the authorized latest baseline again
   before proceeding; never roll a later intervening adopted baseline back.
   Copy the parent dictionary and add only E's adopted protocol path/hash,
   in a new `protected-before-20261206-e.json`. Every other path/hash in all
   **six protected sets**, including D, B6, C and the normally exempt checklist,
   must match the parent exactly. Preserve every earlier baseline. Do not
   regenerate the parent from current disk bytes or add broad exemptions.
3. Implement only the scoped local-Qwen generation timeout and attempt-metrics
   change in the transport/annotator path, with the corresponding narrow
   offline regressions and documentation. Update the verifier's explicit
   newest-baseline selection and direct new verification outputs to
   `harness/records/phase-b2/qwen-timeout-20261206/`. Preserve pre-existing
   verification outputs before any replacement. Historical one-off q01
   helpers, q01 evidence, sealed material, grant r2, formation files and
   local-config files are unchanged.
4. Use fake transports to verify the 1,800/120/600-second boundaries, including
   `POST /api/show`, other/non-Qwen local calls and Gemini models.list.
   Verify success/error/incomplete-response metrics, unknown fields on
   timeout, allocated-context checks, and that no extra generation or retry
   occurs. Preserve existing check versions, acceptance gates, seals,
   historical regressions and attempt identities; add no waiver to obtain a
   passing suite.
5. Run **`python -B verify_phase_b2.py`** from `harness/`. Report the actual
   test count, failures/errors/skips, all six protected-set results, the sole
   E baseline addition, and proposal/adopted/parent-baseline/new-baseline and
   implementation-file hashes. Report back without a live sizing call.
   Only Will's subsequent explicit request can trigger the separately
   identified engineering measurement described in section 3.

The final grant must incorporate E's adopted hash and narrow timeout scope,
alongside Will's **Ollama 0.40.21** runtime ruling and the eventual qualified
settings/template evidence. Record that outstanding requirement; **do not edit
grant r2 or any formation file** to simulate final formation, read-back,
ratification or freeze.

No pushes, live publication, repair slots, `qwen-annotate`, q01 changes, sealed
material changes, local-config edits or automatic-update setting changes are
authorized by this proposal or its implementation sequence.

