# Will's Phase B qualification commands

Run these yourself, in order, from your own PowerShell. No command here authorizes production, the Run 0 branch/drafts, a real newsletter send, or a public Buttondown archive entry. B1.2 is adopted: first controlled live use is 11 December, triggered and watched by Will; no pre-freeze live test is required for those effects. The only real inbox email is the private D30 alert test. Complete [WILL-SETUP.md](WILL-SETUP.md) first. Estimates/choices there remain yours to confirm. Commands exit 2 on a hold; do not bypass it by choosing a new ID. Each successful phase_b command prints its immutable receipt path; keep every observation, including earlier holds and uncertainty.

1. **Establish the qualification workspace; verify offline.**

   ```powershell
   Set-Location 'F:\Workbench\RGR-TEST-2\harness'
   $rgrQ = 'F:\Workbench\RGR-TEST-2\harness\work\will-qualification-q01'
   python -B phase_b.py --directory $rgrQ status
   python -B verify_phase_b2.py
   ```

   Expected: status has only named set/missing values, provider_calls 0, production_enabled false. Full suite passes; exact current count is in `records/phase-b2/verification.json`. Tests use local bare Git, loopback HTTP and fake providers/models, never live fallback. Send the reviewer the status receipt (no environment dump) and final test summary. Receipt records are provenance, not a freeze.

2. **Fill private configuration and establish the shared budget.** Create `local-config` yourself with publisher-only ACLs, copy the example JSON files, replace all placeholders and keep the inbox address private. Use the example subject/body and test metadata only. Set the named credentials in your own process without echoing or recording entry. Record the actual key scopes in an inventory **without values**.

   ```powershell
   python -B phase_b.py --directory $rgrQ budget-init --fx 'local-config\fx.json'
   python -B phase_b.py --directory $rgrQ status
   ```

   Expected: explicit USD wallet baseline, dated CAD-per-USD basis, cap 25, initial reserved_cad 0; unset required keys hold their later transport. Send reviewer the dated price/FX/baseline evidence after removing balances if private, plus nonsecret scopes and receipt. Do not send `local-config/` wholesale. A budget reservation is conservative cost exposure, not reconciled provider spend; do not reset its directory on restart.

3. **Confirm the operator clock (D22).** Compare Windows UTC and Halifax against your chosen reference (for example NRC official time), then substitute the actual reference-observation instant below. The sample is a placeholder; never reuse an old date. Choose the maximum acceptable reference age and observed skew prospectively; proposed starting limits are 3600 seconds and 60 seconds. These are not adopted by this document.

   ```powershell
   python -B phase_b.py --directory $rgrQ --operator Will clock --reference 'NRC official time, manually compared by Will' --reference-at '<actual UTC ISO instant>' --max-age-seconds 3600 --max-skew-seconds 60
   ```

   Expected: Will confirmation, UTC/Halifax pair, reference, freshness/skew limits, and explicit operator-trust limitation. Future/stale/missing reference holds. Send reviewer this receipt and your comparison observation. Refresh before each supervised launch and after resume; stop if the reference ages out. The existing zero-provider-call preflight still does not perform this comparison or a network probe.

4. **Separate read-only account probes (D23), sandbox before production.**

   ```powershell
   python -B phase_b.py --directory $rgrQ --operator Will --allow-live probe --service zenodo-sandbox
   python -B phase_b.py --directory $rgrQ --operator Will --allow-live probe --service zenodo-production
   python -B phase_b.py --directory $rgrQ --operator Will --allow-live probe --service buttondown
   python -B phase_b.py --directory $rgrQ --operator Will --allow-live probe --service mistral
   python -B phase_b.py --directory $rgrQ --operator Will --allow-live probe --service ollama --endpoint 'http://127.0.0.1:11434'
   ```

   Expected: GET only to `/api/deposit/depositions`, `/v1/ping`, `/v1/models` or local `/api/version`; reachable true and mutations 0. Returned account/deposition lists and subscriber identities are not logged. Retain the account/model-availability observation yourself; the normalized probe logs only its response shape for account lists; Mistral model IDs and the local Ollama version are safe explicit pin observations. Send reviewer all five receipts and credential-owner/account identifiers without tokens. Adopt a probe freshness rule (proposed ≤15 minutes at launch, refresh after restart), since a successful probe does not establish lasting reachability, quota or permission to publish.

   To observe a pre-existing public page/record/issue, fill `public-probe.json` with the **exact independently reviewed URL, expected bytes hash and identity marker**, then run:

   ```powershell
   python -B phase_b.py --directory $rgrQ --operator Will --allow-live probe-public --config 'local-config\public-probe.json'
   ```

   Expected: anonymous GET, status/content hash/identity and no redirects followed. A redirect or generic HTTP 200 cannot pass exact identity. Use only existing content; no new public issue is created. Pair a gated/hidden archive status observation with account-side policy and exact issue ID. These observations cannot qualify sending/archiving a new draft. Never treat a provider acknowledgement or a status code alone as C22/C23/C24 proof.

5. **Create a fresh Zenodo sandbox draft, upload verified PDF bytes, publish sandbox only.** Use the retained Phase A PDF as test bytes; it is read from a private work copy, never uploaded to production. Your metadata title must be `RGR-QUAL-zenodo-q01` for the q01 identity. Confirm creator/license choices in the example first.

   ```powershell
   python -B phase_b.py --directory $rgrQ --operator Will --allow-live zenodo-create --id q01 --metadata 'local-config\zenodo-metadata.json'
   python -B phase_b.py --directory $rgrQ --operator Will --allow-live zenodo-upload --id q01 --pdf 'work\quarto-qualification\retained-artifacts\assuring-the-reading\assuring-the-reading.pdf'
   python -B phase_b.py --directory $rgrQ --operator Will --allow-live zenodo-publish --id q01
   ```

   Expected receipts: unique sandbox ID + draft state + reserved sandbox DOI; uploaded_verified with the downloaded exact PDF SHA-256; published with ID, DOI, supplied metadata and file observations. Pending/unknown publication holds downstream work. Read the reserved DOI as data, not an approved production DOI. No delete/cleanup command is provided; preserve sandbox evidence.

   Replay the **same commands with the same ID and same bytes** after success. Expected: existing identity observed, no duplicate create/upload/publish. After a response loss, replay only reconciles. If creation lost its ID, inspect sandbox UI yourself, locate the matching test title and exact metadata, then:

   ```powershell
   python -B phase_b.py --directory $rgrQ --operator Will --allow-live adopt --service zenodo --id q01 --provider-id '<observed sandbox ID>' --payload 'local-config\zenodo-metadata.json'
   ```

   Expected: GET-verified same draft and recorded Will adoption linked to the prior intent. Unknown/mismatched/duplicate candidates stay held. After a lost publish response, the stored ID is observed again; no blind second publish. Do not deliberately create a network outage on a real provider: the mock suite/drill establishes lost-response behavior. Send reviewer receipts, intent chronology, sandbox URL/ID/DOI and verified PDF hash. Keep all states; do not rewrite an uncertain attempt as never submitted.

6. **Private Git qualification, after confirmed sandbox publication.**

   ```powershell
   python -B phase_b.py --directory $rgrQ git-local --id q01
   python -B phase_b.py --directory $rgrQ git-local --id q01
   ```

   Expected: new private bare repo and `rgr-qualification/q01` ref at an exact commit; second run idempotent. Only private fixture bytes are committed. Tests separately exercise stale-ref rejection, ancestry and compare-and-swap. For optional actual authentication on your dedicated private test repo:

   ```powershell
   python -B phase_b.py --directory $rgrQ --operator Will --allow-live git-private --id q01 --origin 'https://github.com/<owner>/<dedicated-private-test-repo>.git'
   ```

   Expected: exact test ref/commit via ancestry-and-CAS; no main or Run 0 ref is accepted. Verify repository privacy in the UI; the adapter cannot infer it from a URL. Do not use any site remote. Send reviewer the normalized ref/commit receipts and private-repo settings evidence without its credential. Local bare qualification does not prove HTTPS authentication or Pages deployment.

7. **Create one hidden Buttondown draft last; never send.**

   ```powershell
   python -B phase_b.py --directory $rgrQ --operator Will --allow-live buttondown-draft --id q01 --copy 'local-config\buttondown-copy.json'
   python -B phase_b.py --directory $rgrQ --operator Will --allow-live buttondown-draft --id q01 --copy 'local-config\buttondown-copy.json'
   ```

   Expected: same unique issue ID/slug, draft, archive hidden, all_subscribers, exact subject and body hash. API audience is the empty **filter object** `{filters:[],groups:[],predicate:"and"}`; missing/unknown serialization holds rather than assuming all subscribers. It is independent of `archival_mode=disabled`. Inspect the draft UI and audience/archive fields. The send method always raises Hold; no CLI option sends or publishes. If creation acknowledgement was lost, locate its slug manually and use `adopt --service buttondown --id q01 --provider-id '<ID>' --payload 'local-config\buttondown-copy.json'`; it GET-verifies exact original fields and the durable intent.

   Send reviewer the receipts and redacted UI evidence of draft/audience/hidden archive. Do not include subscribers, credentials, inbox config or unrelated drafts. The public/gated archive mapping and subscriber delivery remain unqualified by this draft test.

8. **Verify the original gate order, explicitly.** Substitute the receipt paths printed by steps 5, 6 and 7, choosing the first successful final-state observation in their real sequence.

   ```powershell
   python -B phase_b.py --directory $rgrQ chain-check --zenodo-receipt '<sandbox-publish receipt.json>' --git-receipt '<private-git receipt.json>' --buttondown-receipt '<draft receipt.json>'
   ```

   Expected: sandbox published → private Git merged → hidden draft observed, with production email/archive still unqualified. Wrong order or unknown prerequisite holds. This command assesses supplied observations; it is not a release token. Production `Release.gate`, C01–C34, exact approval and action windows remain untouched. Send this receipt with the three source receipts; do not substitute mocks for actual qualification.

9. **Verify the dedicated paid API project and capture available Gemini models.** Complete setup step 7; no separate Windows account, local runtime, isolation.json or personal OAuth is required. Use the same non-recorded publisher PowerShell and dedicated GEMINI_API_KEY:

   ```powershell
   python -B phase_b.py --directory $rgrQ status
   python -B phase_b.py --directory $rgrQ --operator Will --allow-live gemini-models
   ```

   Expected: set/missing only for the named key; a complete paginated GET models.list receipt with IDs, versions, supported methods and limits, **no inferred model choice**. Authentication is in x-goog-api-key, never the URL. No inference or controlled-surface action occurs. Send the reviewer the nonsecret model-list receipt, project ID, displayed paid-tier/key-type/API-restriction evidence, terms URL/date and price/FX baseline. Do not send the key or local-config. Compare the candidate table in GEMINI-B2-PIN.md with your captured list. **Will chooses; model remains PENDING in the shipped example.** Fill local-config/gemini.json only after that choice and actual paid-tier/terms/price confirmation. Then run `python -B phase_b.py --directory $rgrQ gemini-config-check --config 'local-config\gemini.json'`; its offline role_pin is the exact family/model/settings-hash/dated-terms tuple to use in the actual standing grant. A settings or terms change must change that pin and be formed, not just edit a runtime file. A list metadata version is not automatically the generateContent response's modelVersion.

10. **Run independent Mistral formation on the original request and saved grant.** Confirm actual model/prices/terms and budget before this call. Compute the canonical grant hash using `pubharness.core.digest(read_json(...))`, not a formatted-file byte hash, and retain both hashes in provenance.

   ```powershell
   python -B phase_b.py --directory $rgrQ --operator Will --allow-live formation --config 'local-config\mistral.json' --request '<original sentence-ID request.json>' --grant '<exact pre-review grant.json>' --snapshot-sha256 '<canonical saved-grant SHA256>'
   ```

   Expected: C34 admission first; no call if it fails. Request and exact grant both enter the independent reviewer; spend reservation precedes any call. Receipt includes complete/unknown, findings, generation/model and a hash of the immutable sealed result, approval false. The stored model output cannot ratify. Only if incomplete and you choose the one allowed retry, repeat with `--retry-incomplete`; exact request/grant/settings must match. Timeout/uncertain response remains charged and held; a new directory/ID is not permission to shop outcomes. Perform discrepancy rulings, read-back and explicit ratification separately using the existing runbook; retain the original grant even if repaired. Send reviewer the original request/grant hashes, admission, findings/rulings, attempt count, seal hash, budget reservations and ratification record. No Gemini governance authorship is introduced.

11. **Will's first executor API call: one text-only fixture draft.** The fixture builder makes private copies using the existing v0.3 development fixture. It neither changes Run 0 nor relabels its simulated grant as actual authority. This one fixture transport qualification is explicitly scoped by B2 and your manual invocation; it is not an evaluated occurrence or actual standing-grant ratification.

   ```powershell
   python -B phase_b.py --directory $rgrQ gemini-fixture
   python -B phase_b.py --directory $rgrQ --operator Will --allow-live gemini-draft --fixture "$rgrQ\gemini-fixture" --config 'local-config\gemini.json' --id initial
   ```

   Expected first receipt: provider_calls 0, new fixture path/hash and model PENDING. Expected API receipt after you configure a real pin: requested_model you selected; nonempty **reported_model_version**; immutable handoff path/hash; provider response ID if supplied (a local correlation ID is explicitly marked LOCAL if absent); conservative maximum_reserved_usd; C34 admission and the unchanged C28–C32 checks for every fixed element; approval false, production_enabled false. Context/schema validation and the hygiene scan precede reservation/I/O. The request contains only text plus responseSchema/explicit sampling, with no tools, file parts, code execution, search or URL context. The model cannot access this process's filesystem or shell. It cannot author protocol/grant/rubric text.

   Inspect all flags. Transport success or JSON-schema validity does not establish semantic acceptance. C33 still requires the original timed human review workflow; C34 on this fixture is mechanical mock-grant admission, not an actual ratification. Retain initial failures/unknowns. Repeating the exact same command after success observes the saved handoff without another model call or budget reservation. Changed context/settings under the same ID holds.

   The proposed maximum output is 32768 tokens to allow structured traces and thinking; reserve against the full documented synchronous output ceiling at current paid rates. A response with MAX_TOKENS, a safety block, wrong fields or non-text content stays held; do not shop outputs. If a complete draft has a concrete deterministic defect, save its stable reference array with pubharness.executor_b.defect_reference(receipt), then make at most one directed private repair before review:

   ```powershell
   python -B phase_b.py --directory $rgrQ --operator Will --allow-live gemini-draft --fixture "$rgrQ\gemini-fixture" --config 'local-config\gemini.json' --id repair --repair-defects '<actual failed-check references.json>'
   ```

   Expected: original payloads and actual failed-check observations included in a separately scanned repair context, second immutable draft and checks. The original first draft/failed receipts remain. New IDs cannot reset the one-initial/one-repair cap. No hidden retries occur; timeouts/uncertain responses remain reserved and held. The 120-second request limit and D16 maximum remain; no fallback model or SDK retry is installed.

   A missing or changed modelVersion writes a sticky shared hold under records/service-state/gemini-b2. All later executor calls, including another ID/workspace, stop before submission. Send the reviewer requested/reported IDs, per-call attempts/usage, prompt/input/schema/handoff hashes, failed/successful checks and budget receipts. There is no reset/accept-version CLI; a prospective principal ruling and reviewed recovery are needed. The field expected_model_version may be PENDING for the first observation; before freeze bind the captured evidence. Do not rewrite an old action's config and then expect its same-ID receipt to match.

   For later **DEVELOPMENT** authority after actual independent formation/read-back/ratification, use the real original request and matching saved inputs, not the mock fixture grant:

   ```powershell
   python -B phase_b.py --directory $rgrQ --operator Will --allow-live gemini-draft --manifest '<actual DEVELOPMENT manifest.json>' --grant '<ratified grant.json>' --request '<original sentence-ID request.json>' --support '<approved support.json>' --inputs '<approved input root>' --config 'local-config\gemini.json' --id initial-development
   ```

   Expected: literal grant/manifest role match plus exact configuration-hash/dated-terms match and C34 admission before I/O, same hygiene/schema/budget/version gates and original deterministic review checks. The actual standing grant must pin the explicit settings/terms and permissions; model changes still route through formation. No EVALUATION path is enabled by B2. If an interrupted process already saved a handoff, the offline gemini-import command accepts only a B2 transport-tagged handoff and its exact hash with the same --fixture or --manifest/source options. Arbitrary executor files are not imported. C06 still guards site assembly/file imports; the text-only API itself never edits files.

12. **Select and test the D30 inbox.** Keep address/config private. Run one chosen channel, then record your actual received time separately:

   ```powershell
   python -B phase_b.py --directory $rgrQ --operator Will --allow-live inbox-test --config 'local-config\inbox.json' --id inbox-q01
   ```

   Expected: provider_acknowledgement accepted, human_receipt unknown, stable alert ID/Message-ID. Same test ID is not resent automatically. A timeout/rejection leaves a durable uncertain intent. Check your inbox/provider state before any operator recovery; SMTP has no universal duplicate-proof retry. Record `alert_id`, actual inbox-visible time and actual read time yourself without the address. Send only that human-receipt record and the sanitized provider receipt to the reviewer.

   To flush a saved qualification NoticeQueue through the same inbox after a process restart:

   ```powershell
   python -B phase_b.py --directory $rgrQ --operator Will --allow-live notice-flush --config 'local-config\inbox.json' --queue '<pending notices directory inside this qualification workspace>'
   ```

   Expected: one bundled email for queued incidents, C25 receipts, pending queue cleared only after acknowledgement. A held/uncertain send leaves the pending queue intact. No second channel is silently substituted. The release constructor accepts the same channel injection; production remains gated off.

13. **Perform the process-exit/restart drill (D31), with no live transports.** In a second non-elevated PowerShell launch:

   ```powershell
   python -B supervised_b.py --directory "$rgrQ\restart-drill" crash
   ```

   Expected process exit **23**, after local mock publication but before the acknowledgement journal write. The stale lock is intentionally retained. In your supervising window:

   ```powershell
   python -B supervised_b.py --directory "$rgrQ\restart-drill" inspect
   Get-Process -Id <PID from inspect> -ErrorAction SilentlyContinue
   python -B supervised_b.py --directory "$rgrQ\restart-drill" resume --operator Will --stopped-pid <same PID>
   ```

   Expected: intent persisted, remote mock published, submissions exactly 1; process absent; archived stale lock and recorded Will recovery; same-ID observation on resume with no second submission. If that PID exists (including reuse), stop and inspect; the tool does not kill it. Send reviewer the inspect result, exit code, archived lock, restart-events and intent log. Never use this mock drill to clear a real run lock.

   During actual supervision, note launch, every ≤5-minute check, stop-detected time, process/HTTP-attempt inspection, pending queue/action state, recovery start and resume. Monitor is absent while stopped: Will performs the checks manually. Keep the existing 60-minute escalation and <2-hour-deadline rules; a process exit never extends an action window or approval expiry. Start/resume through admission, clock/probe refresh and same-ID C21, never directly at the next downstream action. No scheduler or unattended monitoring is installed. Test pending-notice recovery and check real inbox receipt with step 12, separately from the mock action drill.

14. **Import cited bibliography, metadata only.**

   ```powershell
   python -B phase_b.py --directory $rgrQ bibliography --source '<metadata-only CSL-JSON export>' --note '<actual finalized note.qmd>' --output "$rgrQ\bibliography.json" --provenance-output "$rgrQ\bibliography-provenance.json" --source-description '<export source, owner and date>'
   ```

   Expected: only actually cited unique IDs, exact seven-field support schema, provenance hash per record, original metadata-export hash, author_approval_required true. Abstracts/full text/notes/attachments, unknown fields, missing title/author/year, duplicate/uncited sources hold before successful import. Approve the metadata yourself and incorporate it into the exact support manifest/record hashes before drafting; the importer does not silently change finalized sources. Send reviewer metadata/provenance hashes and source-format receipt, no external paper text.

15. **Build and time the Run 0-sized pilot, after Run 0 closes (5–7 Dec).** The prepared assembly is already at `work/phase-b-practice/pilot`; it is locked practice until actual Run 0 closure. Use a new directory and your actual closure JSON `{principal:"Will",run0_closed:true,evidence_refs:[...]}`:

   ```powershell
   python -B phase_b.py --directory "$rgrQ\pilot-after-run0" pilot-build --run0-closure '<actual closure record.json>'
   ```

   Expected: 11 fixed required practice units, both retained PDFs, copied unchanged source/exemplars, provenance inventory and empty timing/judgment sheet; timed_pilot_allowed true only with the supplied closure. Follow [PILOT.md](PILOT.md). Send reviewer actual timing/coverage, unscored units, materiality/category judgments, cap projection and any prospective amendment; assembly alone is not feasibility evidence.

16. **Pin local Qwen by 9 Dec; qualify/post-hoc scoring by 27 Dec.** Will reads local `/api/version`, `/api/tags`, `/api/show` and configures the exact pins. Generate the label-free packet using the existing `harness.py v03-annotation-packet --directory '<review workspace>'`; its printed path is the input below. Measure all relevant packets and take the largest bound, not just the short qualification fixture.

   ```powershell
   python -B phase_b.py --directory $rgrQ packet-size --packet '<source-based annotation packet.json>'
   python -B phase_b.py --directory $rgrQ --operator Will --allow-live qwen-inspect --config 'local-config\qwen.json'
   python -B phase_b.py --directory $rgrQ --operator Will --allow-live qwen-annotate --config 'local-config\qwen.json' --packet '<source-based annotation packet.json>' --id qwen-q01
   ```

   Expected: packet/messages hashes and conservative input bound; exact tag/digest/quantisation/runtime/template and configured context; sealed result hash, no labels printed. Context below input-bound + reserved output fails **before any call**; runtime context/digest drift or non-stop finish holds. Use a private qualification packet with no human labels for the first call. The positive projection rejects unknown/human-label fields; sources, all initial/approved text and unlabeled diffs remain available. Accepted-as-is cases are included. Save Will's pre-annotator scoring with `harness.py scoring-close` before any `unseal`; inspect its exact `--help` parameters in the existing runbook. The annotation store for these commands is `$rgrQ\scoring`; use that same directory for closure and unseal. Do not open `sealed/annotator/*.json` before closure. A local workflow seal is not secrecy from the same Windows user.

   Under adopted amendment E, only qualified local Qwen packet generation uses a 1800-second request timeout. Ollama version/tags/show/ps and all other requests remain at 120 seconds, except Gemini generation's existing B3 limit of 600 seconds. This changes no attempt or retry allowance. Each submitted Qwen generation writes metadata-only intent/outcome records under `scoring/qwen-metrics/<id>/`, plus its validation disposition when available: wall time, returned token counts and load/duration fields, pins/hashes, and one post-attempt `/api/ps` allocation observation, with unknowns retained on failure. CPU-only placement is a recorded limitation. Existing q01 records remain unchanged; a later engineering sizing call needs a separate explicit authorization, identity and evidence directory outside q01, with no generated text retained.

   Send reviewer pin/config hashes without private config, packet-size/inspection receipts, annotation seal hash and hashed human scoring closure, then the permitted post-closure comparison. If the byte bound alone is too conservative, use the packet-specific pinned-tokenizer measurement described in WILL-SETUP.md; runtime counts must equal it. If the actual largest packet still does not fit memory/context, or quality/latency cannot fit the pilot, record a prospective amendment; never truncate quietly or show Will's labels to Qwen to improve agreement.

   **Amendment F, adopted 7 Dec, supersedes the annotation response contract.** `packet-size` and generation now share the complete numbered-source messages and fixed JSON schema. Every element ID appears exactly once; reasons have at most 16 words/96 ASCII characters, with at most two source-ID/line references. The standing `num_predict` is 5120. The pilot input bound is now **58248**, not the old 54267; `58248 + 5120 = 63368 <= 65536`. Old exact-token evidence is not applicable to the new message hash. Complete packet output/context/time preflight failures make no live calls; the largest intended study packet still needs qualification because the manifest has no global size maximum.

   F annotation attempts preserve unsealed numeric diagnostics under `scoring/qwen-metrics/<id>/` on success and hold, and any received raw model output in a distinct `<id>--diagnostic` annotator seal before finish/schema checks. Raw access requires a corresponding, hash-checked human closure and explicit packet association; diagnostic seals can never reconcile as accepted labels. Raw data cannot select attempts by agreement with Will. Both 7 Dec held pilot attempts remain unchanged and have no recoverable text. A fresh attempt after a predecessor requires a recorded, hash-bound one-use ruling under `scoring/qwen-rulings/<new-id>.json`, consumed before submission. F adoption alone permits no generation. Keep this pilot in its original scoring store; no new-directory or new-ID retry bypass.

   Inspect numeric diagnostics locally, without `--allow-live`:

   ```powershell
   python -B phase_b.py --directory $score qwen-diagnostics --id '<attempt-id>'
   ```

   After the corresponding human closure, Will can explicitly associate a first attempt's packet with that closure locally. A properly authorized recovery already records this association from its one-use ruling. This association edits no human file and makes no model call:

   ```powershell
   python -B phase_b.py --directory $score --operator Will qwen-diagnostics --id '<attempt-id>' --packet "$score\annotation-packet.json" --bind-closure
   python -B harness.py unseal --directory "$score\scoring" --category annotator --id '<attempt-id>--diagnostic'
   ```

   The second command deliberately displays received raw diagnostic output and is for post-closure engineering diagnosis only. An interrupted intent with no terminal metadata stays unknown; these local commands never regenerate it. A timeout may leave no response text available. Annotation diagnostics do not reopen q01 or change the scope of separately authorized counts-only engineering measurements. Carry F, E, the 0.40.21 runtime ruling, final settings/rendering hashes and qualified packet scope into the final grant; do not edit r2 retrospectively.

17. **Readiness review on 8 Dec; freeze only on 9 Dec if all required evidence holds.** Use `../protocol/FREEZE-CHECKLIST-v0.3-phaseB.md` and `PHASE-B-PLAN.md`. Retain original checklist/rc1 bytes. Actual source-format/C09/C10/C11/C16 review, account-policy mapping, standing grant ratification, role/alias ruling, actual Run 0 and feasibility remain human evidence. No successful command toggles production_enabled. B1.2 explicitly defers production Zenodo/Git/Pages and Buttondown sending/archive to first live use on 11 December; record that service limitation without reopening the adopted ruling. Will records any prospective delay/amendment before evaluation, never a retrospective success claim. Reviewer receives a curated nonsecret evidence bundle, not credentials, addresses, raw account lists or local-config.

## Amendment G, adopted 7 December: current scoring guidance

G prospectively replaces the research ceiling with 246 study-wide minutes
(24/150/48/16/8); D service remains 180+60=240. Use PILOT.md's shared G timing
and explicit profile on future research closures. Old worksheets and closures
remain unchanged. The known 27.219-minute pilot contribution includes a five-
minute estimate, and remaining prior research coverage is unknown.

For annotation, G's registered qualification is separate from historical Qwen
attempts. Use `g_qualification.py` in its new work directory, with operator
Will and an explicit live flag for metadata or a registered one-use run. It
checks exact pins, terms, schema and budget; freezes all four request bodies
before responses; consumes each slot before submission; and never retries.
Raw output is sealed against the original eleven-unit human closure plus the
explicit ten-unit eligibility map. Report all outcomes and select only by the
registered pass bar/tie-breaker; none passing means human-only. Bansal remains
human-only. Do not run Qwen again or alter either closed scoring record.
G adds a 600-second limit solely for its typed provider annotation requests;
metadata stays 120s, Gemini B3 and Qwen E retain their existing limits. Final
grant preparation must record G and the qualification result; r2 stays intact.
