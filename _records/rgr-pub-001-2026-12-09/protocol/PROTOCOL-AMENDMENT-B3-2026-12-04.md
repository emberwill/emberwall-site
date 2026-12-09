# RGR-PUB-001 amendment B3: Gemini executor timeout and one prospective recovery

Date: 4 December 2026, America/Halifax. Status: **ADOPTED by Will** on 4 December 2026.

Will wrote **"B3 adopted"** in this chat. First clock observation after receipt:
**2026-12-04 15:38:22 UTC / 11:38:22 America/Halifax**. The exact send timestamp
is not exposed by the interface. This is the recorded adoption observation time;
the amendment applies prospectively from adoption. The proposed text is retained
byte for byte in the B3 evidence record, SHA-256 `f31b470633e1d5bcf4121e21101f5c5606a1e97ad71a02e7df504167a6c675a0`.
Author: **OpenAI Codex**, non-executor-family protocol/grant author under D41.
Claude, outside reviewer with no study role, relayed options and recommended A;
he did not author this amendment or grant recovery authority by himself.

## Recorded ruling and adoption boundary

At 11:09 Halifax Claude's options were A, raise only the Gemini executor timeout
to 600 seconds and keep thinking HIGH; B, lower thinking; C, use streaming.
Will replied at **11:10 Halifax**: **"I will just go with your guidance here"**,
selecting A as recorded in CODEX-GEMINI-TIMEOUT-B3-PROMPT.md and the setup log.
Codex first observed receipt of that prompt at **15:37:38 UTC / 11:37:38 Halifax**.
This proposed text takes effect only prospectively on Will's explicit **"B3 adopted"**
chat adoption. No prior timeout, charge or unknown execution state is relabeled.

## Transport change

Only the validated text-only Gemini executor **POST generateContent** request
receives a **600-second transport timeout**, as a harness constant scoped to that
endpoint/method/host. Every other request retains **120 seconds**: Gemini
models.list, Zenodo, Buttondown, Mistral, Ollama and SMTP. No caller-supplied
timeout or Gemini config field is added. Thinking **HIGH**, model
**gemini-4-neon**, sampling and **maxOutputTokens 32768** are unchanged.

The existing executor role pin stays
`gemini-api-b2/config-sha256:dab7e5bf3dd5de92bd6f255d61dc7a308f67161d014b18e457926ec5440cca35`.
No local-config edit, change of model, lower thinking, streaming, fallback,
additional tool, broader transport retry, or automatic retry is authorized.
This is a narrow prospective exception to rc1 D16's 120-second API timeout
(line 73 and §13 line 597); D16's three total submissions, 1s/2s transient
backoff, the 30-minute polling cap, C21 and the prohibition on automatic retry
of ambiguous post-submit state remain in force.

## The 11:07 attempt remains uncertain and charged

Action **initial**, fixed input job digest
`fba7ee751c8697760f5de5a3e5a97adc338a483537954678086f606ff3120c1e`:
intent 15:07:26.102544 UTC, no-valid-response 15:09:26.427131 UTC, elapsed
**120.324587 seconds**. Input upper bound 82,513; request SHA-256
`ff7f73029d9f815c1212be267bc9be020ec864080ed170a1956e3e69e0c64d27`;
reserved maximum USD 1.230579 / **CAD 1.80895113**.
No valid output, response ID or reported model version was received. Whether
Google completed or billed it remains unknown. Retain the reservation with
status reserved-not-refunded-on-uncertainty; never mark it non-executed, refund
it merely because no response arrived, or rewrite its evidence.

## Exactly one job-bound recovery attempt

On adoption, authorize **one** new **initial** submission for that same fixed
job, request, executor directory and unchanged config, under the separately
recorded B3 ruling. This is an explicit principal exception for the observed
uncertain attempt, not C21 proof of non-execution and not a retry policy reset.
The normal one-initial/one-defect-linked-repair boundary otherwise remains.
No repair, new job, new settings or second recovery submission is authorized
by this one-use exception.

Retain `records/service-state/gemini-b2/executor-hold.json` byte for byte. A new
ruling at `records/service-state/gemini-b2/rulings/B3-2026-12-04.json` must bind
its exact SHA-256, action initial, job digest and current original job-ledger
hash, request/config hashes, executor directory, this adopted amendment's byte
hash, Will's words and adoption time, and one extra initial attempt. Only that
matching, unused record can permit submission past the existing hold. There is
no general reset/accept CLI. A different hold, changed input/config, different
job or an already-used ruling fails closed. A new hold blocks again and needs
a new prospective ruling; preserve its evidence separately rather than
replacing the original hold. Record durable use of the one-use ruling before
HTTP submission and reserve its new maximum cost first, under the existing
CAD 25 guard. An interrupted recovery stays charged/uncertain and never gains
a fresh use automatically. Keep the original failed intent; the authorized
attempt gets a distinct ruling-bound intent journal while retaining action initial.

## Evidence hashes (read-only observation before B3 changes)

| File | SHA-256 |
| --- | --- |
| `F:\Workbench\RGR-TEST-2\harness\work\will-qualification-q01\receipts\gemini-draft-20261204T150926473550Z.json` | `fd56326e1547aa785092029fd425441aab4305d8852bb0815cb1e1477914db06` |
| `F:\Workbench\RGR-TEST-2\harness\work\will-qualification-q01\gemini-executor\attempts.jsonl` | `70dc327651af24eb97118167760ca17fdceeb324429860c3da97c5a5d4a2bdd6` |
| `F:\Workbench\RGR-TEST-2\harness\work\will-qualification-q01\budget\spend.jsonl` | `e1ec1752f20094d732e8861204b3709c84e08451fe0b980c65473222cc58fbf0` |
| `F:\Workbench\RGR-TEST-2\harness\records\service-state\gemini-b2\executor-hold.json` | `14b60e1ed126f52b62a8f7dceed2d9f3d79db95ef49603363f69f4e460f29a8b` |
| `F:\Workbench\RGR-TEST-2\harness\records\service-state\gemini-b2\jobs\fba7ee751c8697760f5de5a3e5a97adc338a483537954678086f606ff3120c1e.jsonl` | `ae6e69ef2318a698d6b46080d26e08cc16298e79dab6ea7e0460fd98dbeb52a0` |
| `F:\Workbench\RGR-TEST-2\SETUP-LOG-2026-12-04.md` | `c17b1fda84e3579cf942c6b6e9c7e3dd87c1db282b79465703b4d30d475ff9a1` |
| `F:\Workbench\RGR-TEST-2\CODEX-GEMINI-TIMEOUT-B3-PROMPT.md` | `6d69b3c760716a54c2834826165283b852ae3dbba654d1bee1e3427d3dd5d4e7` |

The setup-log hashes at 11:12 match the original hold/attempt/job and source
prefixes. The spend ledger also contains the later Mistral reservation; the
Gemini reservation is identified by action ID and is not removed or conflated.

## Execution and preservation

Will alone reruns qualification step 11 after implementation and offline checks.
Codex makes no provider calls or pushes. Existing q01 records, local-config,
formation/2026-12-04 files, sealed material and Run 0 records remain untouched.
No retrospective edit to rc1 or its decision register is authorized by B3.
The amendment and its preserved proposed version are new provenance records.
