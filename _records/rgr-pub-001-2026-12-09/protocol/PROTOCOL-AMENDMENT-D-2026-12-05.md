# RGR-PUB-001 amendment D: review time and agent-assisted review

Date: 5 December 2026, America/Halifax. Status: **ADOPTED by Will**.
Author: **OpenAI Codex**, protocol author under D41.

Will wrote **"D adopted"**. First observation after receipt: **2026-12-05T22:56:27.9343752Z**
(**18:56:27.9343752 America/Halifax**, 5 December 2026); the message-send
timestamp is unavailable. Effective prospectively from adoption. The original
proposal remains byte-identical outside `protocol/`, SHA-256
`b4944d889a1a734bbf7c97ee95dbe862a69f53140bc0df9f96695f3977542adb`.
Adoption authorizes the implementation described in section 5. It does not
ratify a grant, freeze the study, enable production, authorize a live provider
call or replenish a repair slot.

## Authority, evidence and scope

Will instructed Codex to read and carry out `CODEX-REVIEW-TIME-PROMPT.md`,
SHA-256 `d85f39ca400656c0d3b46de6c165d004ceb2b0ee79fe3b293d07eb9066324487`,
and to propose the amendment outside `protocol/` and report before implementing.
That prompt was written by Claude as outside reviewer, with no study role,
and records Will's rulings of 5 December, 18:38 Halifax:

> No sense being skimpy with the time.
> Agents will be used, yup.
> We will carry out fixes later on those two findings

Those rulings support this proposal; they do not replace the required adoption
of its specific numbers and rules. D is the next unused amendment letter after
C; the adopted B1-B6 series remains in force. Codex authors this text under D41;
no Gemini-family model is used to author or review this amendment.

Evidence read without alteration:

| Evidence | Result / byte SHA-256 |
| --- | --- |
| `harness/work/will-qualification-q01/pilot-timing/human-time.jsonl` | `pilot-review-1`, 32.19783031666667 minutes; `f6f75f5c90a1472d95767e8af14874c8c1df986d1b73a0dd2bdef414925786b8` |
| `harness/work/will-qualification-q01/pilot-after-run0/REVIEW-WORKSHEET.md` | Both PDFs and all 11 elements reviewed; 9 accepted as is, 2 material corrections; `f5cd01cad57ba876f0835e5e46b3b17095f624c56ae36ac80803904c126cf8d9` |
| RC1 section 11/F4, D37 option B, `harness/PILOT.md` step 4 | Existing study-wide ceilings: 30 draft + 60 nondraft = 90 recurring core minutes across three occurrences |
| D39 and RC1 research allocation | Separate 120-minute cap: 24 occurrence/formation + 24 source/draft audit + 48 incident/notice + 16 adjudication + 8 closure |

The pilot interval ran from `2026-12-05T22:00:44.360692+00:00` to
`2026-12-05T22:32:56.230511+00:00`. It was one continuous timer interval with
chat exchanges, agent-assisted checking and source verification included.
Human activity, assistant/tool latency and agent work were not separately timed.
It is therefore a recorded review-session duration, not an independently
isolated estimate of human attention or agent runtime. Preserve its original
`active_minutes` field and all timestamps; make no retrospective subtraction.
The pilot used two notes, two PDFs and 11 practice elements. The PDFs are not
two additional drafted-element denominator units.

## 1. Prospective draft-review allowance and F4 forecast

On adoption, replace only the D37/F4 draft and combined recurring ceilings:

| Budget / test | RC1 / D37 | Amendment D |
| --- | ---: | ---: |
| Draft review, edits, categories, materiality, overrides and reapproval, across three core occurrences | 30 minutes | **180 minutes** |
| Nondraft publication operation/repair, across three core occurrences | 60 minutes | **60 minutes** |
| Combined recurring core-bundle F4 ceiling | 90 minutes | **240 minutes** |
| Unnecessarily/wrong-reason interrupted core occurrences | At most 1 of 3 | **At most 1 of 3** |
| Separate research cap across the study | 120 minutes | **120 minutes** |

### Arithmetic and judgment

Use **60 draft-review minutes per occurrence as a planning figure**, making
`3 x 60 = 180` minutes for the study. The calibration is explicit:

- Observed two-note review session: `32.19783031666667` minutes.
- A deliberately generous planning multiplier of 1.75 gives
  `32.19783031666667 x 1.75 = 56.346203054166665` minutes.
- Round upward to the next ten-minute planning block: **60 minutes**.
- Headroom over this pilot-sized session is approximately **27.8 minutes**,
  or **86.35%**. The multiplier and rounding are prospective judgments under
  Will's ruling, not a confidence interval or an empirical maximum.
- Retaining nondraft time gives `180 + 60 = 240` recurring F4 minutes.
  The corresponding one-occurrence planning figures are `60 + 20 = 80` minutes.

The budgets remain pooled across the three core occurrences; 60 draft and 20
nondraft per occurrence are planning aids, not new per-occurrence pass/fail
ceilings. Report each occurrence's actual minutes and output load as well as
the pooled totals. Load descriptions include note/PDF and required-element
counts, complexity, prior-note work and tooling differences. Do not infer that
every occurrence equals this two-note rehearsal or claim a measured
three-occurrence workload by multiplying this pilot by three.

The revised F4 forecast is: across the three scheduled core occurrences,
recurring Will-time will be **at most 240 minutes in total**, including **at
most 180 draft-review minutes** and **at most 60 nondraft publication minutes**,
with **at most one unnecessarily/wrong-reason interrupted occurrence**.
Retain three separate burden tests and the interruption test. Exceeding any
applicable ceiling fails that test; unused draft time cannot offset excess
nondraft time. Known excess is still a failure when other time is missing;
incomplete timing or interruption coverage cannot establish a pass.

The larger allowance remains falsifiable: draft time over 180, nondraft time
over 60, total time over 240, or more than one qualifying interruption fails
the corresponding forecast. Reaching a planning figure is not permission to
rush approval, omit required review, relabel output repair as source authoring,
or abandon an owed notice. Record actual overruns. Any further relaxation must
be an explicit prospective amendment, never a target fitted after field results.

Version the new forecast as **`RGR-PUB-001/F4/D/1`**, bound to the adopted
amendment's exact hash. Preserve the old D37/RC1 90/30/60 forecast and all old
reports as historical records. New field reports must identify which forecast
version governs; do not silently rerun or relabel a historical result as D.
Adoption changes the prospective target, not evidence of time savings.

Nondraft and research time were not separately tested by this review pilot;
there is no measured basis here to enlarge them. Retain the separate
**120-minute research cap and its 24/24/48/16/8 allocation**, pending the scoring
pilot. If a combined recurring-plus-research planning total is displayed, its
arithmetic becomes **`240 + 120 = 360 minutes`**, replacing a 90+120 planning
sum. This is not a fungible new budget or a substitute pass/fail test: research
cannot borrow recurring minutes, and F4 cannot borrow research minutes.
Preparation/source authoring, initial formation and extras retain their
existing separate accounting; 360 is not a cap on every kind of human work.

## 2. Agent-assisted review with Will's retained decisions

Will may use AI agents to help inspect drafted pieces and PDFs, investigate
source support and propose corrections during his publication review.
**No Gemini-family model, including the executor or another Gemini variant,
may serve as a reviewer.** Establish the non-Gemini family before prospective
review assistance; changing the model name or agent wrapper does not evade
this exclusion. D41's existing prohibition on Gemini-family protocol, grant
and rubric authorship also remains in force.

For every occurrence, retain a review-assistance record linked to the exact
reviewed bundle and revisions. Record an explicit "no agents used" when
applicable. Otherwise record:

1. Agent/provider, model identifier and model family; settings or version where
   available, and whether it is a separate session/instance.
2. The exact element IDs and PDF file hashes/pages assigned to each agent;
   distinguish whole-bundle checks from checks of selected passages.
3. The task given, prompt/report references or hashes where available, and
   which findings or proposed edits were considered, accepted or rejected.
4. That assistance occurred within the identified human review interval(s),
   with any missing identity, report or coverage detail explicitly unknown.
5. **Will's decision** for each element/correction, including his category,
   material yes/no/unknown, reason, source spans and exact before/after text
   and hashes. Preserve the actual source of proposed wording as well as
   Will's decision to use it; do not misattribute independently authored text.

Agent agreement is advice, not approval or an independent adjudication of its
own validity. Will decides whether a correction is warranted and supplies or
explicitly confirms its category and materiality. An agent may propose those
labels, but its proposal must not be recorded as Will's ruling without his
confirmation. Accepted-as-is pieces retain Will's disposition and evidence of
review coverage. Existing C16b/C33 review, exact-output approval, token binding,
rechecking and retained-decision requirements continue to apply.

Count time spent prompting agents, reading their findings, checking sources,
making edits and deciding categories/materiality **inside Will's draft-review
time**. Keep one non-overlapping human timer. Agent runtime is neither added
as another person's review minutes nor subtracted from the recorded human
interval. Parallel agents do not multiply human time. Stop/restart the timer
for actual breaks or unrelated work when they happen; preserve unseparated
waiting/interaction time and unknown coverage honestly, without retrospective
estimates of "time saved" or deductions for agent work.

This permits assistance within Will's review, not a new autonomous semantic
release gate, executor rerun, repair revision or fallback. The regular-route
F3 formation-review-call target remains unchanged. Disclose optional content
review calls separately; do not describe an agent-assisted occurrence as having
no semantic model assistance merely because its formation-call count is zero.
Existing service, consent, authority and budget rules still apply. Sealed Qwen
annotation and grant-only shadow material remain sealed; review agents obtain
no access to them, and review labels do not enter the positive annotation
packet. Later source-based research scoring remains a separate task.

## 3. Preserve the pilot as practice evidence

The pilot, its 32.19783031666667 recorded minutes and its two corrections remain
**`PRACTICE_NOT_FIELD_EVIDENCE`**. They calibrate this proposal descriptively;
they are not an F4 occurrence, an F9 natural defect/catch observation, a Gemini
executor result, or evidence of a completed research-scoring pilot. The two
findings were identified during Will's review, not pre-review deterministic
field catches. No field success/failure is inferred from the practice counts.

Preserve all q01 evidence, timing, worksheet, original/corrected text hashes,
inventories, sealed material and unknowns exactly. The worksheet records a
couple of agents checking the first PDF but does not supply their identities
or reports. Do not invent those details, overwrite the pilot to meet the new
prospective assistance-record requirements, or split/re-time its interval.
Any later clarification or rehearsal is a separately dated record, not a
replacement for this first result. The new F4 target does not rescore it.

## 4. Deferred corrections to live Run 0 material

Will has deferred the two live corrections:

| Surface | Recorded correction | Will's classification |
| --- | --- | --- |
| Bansal Reading entry | Replace "without producing better team accuracy than the best single judge" with "without improving team accuracy beyond simply showing the AI's confidence" | Factual; material yes |
| Two Ways v0.3 Zenodo description | Replace "arrives four days late" with "reaches the assistant four days after it was sent" | Overclaim; material yes |

These are identified repairs, not instructions to carry them out now.
The amendment **does not schedule either fix**.

If Will makes these fixes by hand before the actual study freeze targeted for
**9 December 2026**, the work is outside the evaluated study and requires a
**Run 0 addendum**. The addendum must identify the affected surfaces, actual
date/author, reasons, exact before/after text or hashes, source support and
relevant version/DOI consequences. Preserve the original Run 0 closeout,
timing, publication and pilot evidence; do not replace the old record with a
silently corrected baseline or count these fixes as field F4/F9 evidence.

After the freeze, a fix to a prior note is a **prior-note edit requiring
formation as a separately authorized extra**, not ordinary weekly maintenance.
Apply grant r2's existing definition: a prior-note edit includes any byte
change under another note folder or to a frozen `records.qmd` row. A shared
Reading path or a known Zenodo identifier is not blanket authority to repair
prior-note-related public text. Either deferred correction after freeze needs
explicit extra scope, exact surfaces/paths/provider record, principal ruling,
formed/read-back/ratified authority as applicable, and its own approved output
and time records before controlled action. No routine repair slot, automatic
metadata edit, silent frozen-record overwrite or new work identity is granted
by this proposal. Existing retention and correction/version policies apply.

## 5. Implementation disclosure and adoption boundary

**Implementation will touch F4 reporting logic and report output metadata.**
The existing `harness/pubharness/outcomes_v03.py` hard-codes 90/30/60; it cannot
represent D's targets correctly without a prospective reporting change.
The proposed output metadata adds the F4 profile/version and adopted amendment
hash alongside the explicit ceilings. Related CLI report selection, future
pilot-template defaults, documentation, regressions and verifier baseline
selection will need corresponding updates after adoption.

No C01-C34/C16b check, check receipt version, grant/manifest schema,
classification rubric, generation limit or release authority change is
proposed. Record assistance in a hash-linked review evidence record rather
than silently adding keys to grant r2 or the manifest contract. If integration
actually requires a check or grant/manifest schema change, disclose its exact
scope to Will before implementing it; do not infer approval for one from D.

After **"D adopted"**:

1. Preserve these proposed bytes and their hash as proposal evidence, and
   record the adoption words and first observed timestamp without inventing
   a message-send time. Place the adopted form at
   `protocol/PROTOCOL-AMENDMENT-D-2026-12-05.md`, recording any adoption/status
   reconciliation separately from the preserved proposal.
2. Build D's **own amendment-only protected baseline on the current latest
   B6 baseline**, `harness/records/phase-b2/protected-before-20261205-b6.json`,
   SHA-256 `0d7855cff2df2d21303db065faf7b411b06bb2718dce4e97a78e93001e92a5c5`.
   Verify that it remains the authorized latest baseline before proceeding;
   do not roll a later intervening adopted baseline backward.
   B6 already includes adopted C. The sole protected-dictionary addition must
   be D's adopted path and exact hash; all other paths/hashes in all six
   protected sets, including the normally exempt checklist, B6 and C, must
   match the parent exactly. Preserve every older baseline. Do not modify
   RC1/D37 protected originals to implement the overlay or take a baseline
   while D is merely proposed.
3. Implement an explicitly bound D F4 reporting profile. Preserve legacy D37
   reporting and existing saved results/tests; D field reports must bind D's
   profile and adopted hash, with no silent threshold selection on missing
   authority. Add separate D regressions instead of weakening historical
   30-minute boundary tests. Future template defaults may reflect 180/60;
   existing q01 templates and all pilot evidence remain unchanged.
4. Qualify the new reporting boundaries: 180/60/240 at and above the limits,
   separate subbudget failure, missing timing, interruption coverage,
   historical-vs-D selection, practice exclusion from field F4/F9, assistance
   provenance and Gemini exclusion, and single-counted human time. Preserve
   unknowns and demonstrate that assistance cannot approve a correction or
   release. No new check/schema waiver is authorized.
5. Run **`python -B verify_phase_b2.py`** from `harness/`. Preserve pre-existing
   verification outputs before replacements, direct D's protected-after and
   implementation evidence into this record directory, and report the actual
   test count, failures/errors/skips, all six protected-set comparisons and
   the sole baseline addition. Report proposal/adopted/baseline hashes and
   exact hashes of every implementation change. Add no broad verifier
   exemption or unrelated regression change.

The final grant for the post-9-December study must reflect D if adopted,
including the prospective time allowance and permitted/excluded review
assistance, along with other outstanding adopted-amendment bindings. Exact
read-back/ratification and freeze remain separate prerequisites. **Do not edit
grant r2 or any formation file in this task.**

The proposal-stage stop was observed before adoption. Implementation is now
authorized only within section 5 and is recorded separately. No live provider
calls, pushes, repair-slot uses, live-text fixes, q01/sealed/local-config changes,
grant r2 edits or formation-file edits are authorized by this adoption.
