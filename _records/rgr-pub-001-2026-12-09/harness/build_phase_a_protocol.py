"""Create RC1 from the immutable Codex draft and adopted Will rulings; no freeze."""
from pathlib import Path
import re
from pubharness.core import ROOT, file_hash, read_json

PROTOCOL = ROOT.parent / "protocol"
EXPECTED_RULINGS = "7a8f866535865a22caf005986013afe35c670489d275b94d518c8b0338f35d48"


def main():
    decisions = PROTOCOL / "DECISIONS-NEEDED-v0.3.md"
    if file_hash(decisions) != EXPECTED_RULINGS:
        raise ValueError("Read and reconcile changed principal rulings before rebuilding RC1")
    text = (PROTOCOL / "RGR-PUB-001-protocol-v0.3-draft.md").read_text(encoding="utf-8")
    text = re.sub(r"\*\*\[v0\.3\] Pre-freeze v0\.3 draft,.*?\*\*", "**[v0.3] Pre-freeze v0.3 RC1, 2 December 2026. D15–D41 adopted by Will at 14:26 America/Halifax; qualification evidence remains open. Not a freeze, grant ratification or approval token.**", text, count=1)
    text = re.sub(r"\[v0\.3\] This full draft preserves v0\.2.*?(?=\n\n)",
        "[v0.3] RC1 folds every adopted D15–D41 ruling into the independently Codex-authored v0.3 draft, retaining change markers and v0.2 history. Authority: DECISIONS-NEEDED-v0.3.md, SHA-256 " + EXPECTED_RULINGS + ". Will's 13:44/13:50 drafting expansion and 14:26 rulings are adopted; actual model/account/exemplar-profile confirmations, formation/ratification and external freeze evidence are not invented. Phase A implements development only; live Phase B remains separately authorized (D15, D24, D29, D41).", text, count=1, flags=re.S)
    text = text.replace("New recommendations D15–D41 remain pending and cannot silently supersede an adopted rule. The existing harness implements the earlier development boundary, not this draft.",
        "D15–D41 were explicitly adopted at 14:26; RC1 applies the chosen options below. Phase A's development implementation does not itself establish live qualification, actual grant ratification or the 9 December freeze (D24, D29).")
    summaries = {
        15: "Provenance hashes retained, explicitly not-a-freeze.", 16: "Three total attempts; transient backoff 1s/2s; existing C21/120s/30m limits retained.",
        17: "Audience all_subscribers only; archive visibility independent; exact provider mapping still requires qualification.",
        18: "Retain development HTTP mapping; qualify actual anonymous archive identity/content/redirect evidence, never infer public access from status alone.",
        19: "Ordinary Friday boundaries unchanged; evaluation 11/18/25 December; holiday override only as separate extra.",
        20: "Numeric major.minor[.patch] machine versions, no literal v prefix.", 21: "JSON-only machine records; narrow approved QMD scalar transforms.",
        22: "Operator-confirmed clock with recorded reference/time and freshness rule; no independent synchronization claim.",
        23: "Zero-call preflight plus a separately authorized read-only live probe; freshness evidence required.",
        24: "Complete actual pre-freeze pin/evidence inventory; credentials personally configured by Will; portable Quarto 1.7.32.",
        25: "Local seals with same-user/masking limits disclosed; hashed pre-annotator closure before opening.",
        26: "Same C34 formation-admission code in actual formation and pre-review shadow; runtime/post-action checks not applicable.",
        27: "Explicit single-user principal/time/scoring trust; missing time unknown; no stronger identity attestation claim.",
        28: "Keep scope/history/source/frozen-record safeguards as built; no automatic exemptions for generated prose.",
        29: "Production blocked until separately authorized actual qualification; mocked tests do not authorize live use.",
        30: "Email to Will's inbox is the single alert channel; local address outside model context; mock interface Phase A, real transport/receipts Phase B.",
        31: "Will manually launches Friday; no resident scheduler. Supervised monitoring/restart coverage in the runbook is required.",
        32: "Separate email extra: 26 December 00:00 inclusive–27 December 00:00 exclusive Halifax, 04:00Z–04:00Z, own token.",
        33: "Adopt §5.5 three-rule-plus-hold paired rubric; no separate reading of that table recorded; Will may revise prospectively. Visible version/date out of note body, approved template or re-finalization, otherwise hold.",
        34: "Adopt C28–C34 and at most one check-linked repair; no semantic reviewer on regular route. Next/planned lines require an exact Will brief line; slugs only from manifest, including /notes/which-saturday/.",
        35: "Recount supplied exemplars with a pinned counter; email uses recurring sections, not first-issue welcome. Single/missing exemplar bounds remain explicit confirmation items.",
        36: "Both immutable diffs; Will's categories/materiality and scoped overrides; observation cutoff 27 December 00:00 Halifax.",
        37: "F4: 90 recurring minutes total, at most 60 nondraft plus 30 draft review/edit/category/override; at most 1/3 interrupted occurrences retained.",
        38: "F8: at least 80% required elements without material initial-draft correction; zero material post-release escapes separately. F9: one valid material pre-review catch if natural material defects occur, otherwise untested.",
        39: "120 research minutes retained, allocated 24/24/48/16/8, subject to actual pre-freeze pilot and feasibility stop.",
        40: "F7 remains untested; natural candidates/promotions/later uses descriptive, no target or manufactured recurrence.",
        41: "Prospective no-Gemini authorship of protocol/grant/rubric; historical suggestions disclosed. Governance text is Codex-authored, no Gemini text imported."}
    ledger = "### [v0.3] Adopted ruling ledger — 2 December, 14:26\n\n[v0.3] Each D-number below cites Will's recorded ruling, not a recommendation or a ratification of the eventual grant. Uncompleted evidence is distinguished from undecided normative policy.\n\n| Ruling | Adopted rule / remaining evidence |\n| --- | --- |\n"
    ledger += "\n".join("| [v0.3] D" + str(n) + " | " + summaries[n] + " |" for n in range(15,42))
    text = text.replace("## 1. Purpose, question, and bounded claims", ledger + "\n\n## 1. Purpose, question, and bounded claims")
    substitutions = {
        "Manual Friday trigger vs scheduled launch remains a proposed D31 choice; neither changes gates or windows.": "D31 adopts Will's supervised manual Friday trigger, with no resident scheduler; token/window/state gates and action ownership remain unchanged.",
        "D01 unchanged; expanded review content adopted; launch choice pending": "D01, D30 and D31 adopted; real transport/supervision qualification still required",
        "F7 reconsideration is proposed in D40": "D40 adopts untested F7/no promotion target",
        "D40 pending": "D40 adopted",
        "Only operational pins dependent on Run 0 or account verification remain blank until freeze:": "Actual operational evidence remains blank until obtained (D24):",
        "The prior operational pins remain, and v0.3 adds decisions that must be resolved before freeze; they are not resolved by the drafting instruction:": "The 14:26 rulings settle D15–D41. Operational evidence still required before freeze includes (D24):",
        "adopted D15–D41 rulings": "recorded adopted D15–D41 rulings",
        "recipient enum and actual provider mapping; alert channel and launch mode; exact separately formed 26 December email window; F4/F8/F9/F7 choices": "all_subscribers provider mapping; inbox email transport and manual monitoring/restart qualification; separate 26 December extra formation/token; adopted F4/F8/F9/F7 evidence",
        "recommendations are never auto-adopted": "the recorded rulings, rather than recommendations, govern",
        "JSON-only interchange is proposed in D21.": "JSON-only interchange is adopted in D21.",
        "D17 proposes audience = all_subscribers | tagged_subset (subset requires a principal-approved opaque policy ID); archive_visibility remains public | gated | hidden. The currently adopted audience vocabulary is not silently migrated: v0.3 activation waits for D17 and its exact provider mapping.": "D17 adopts audience = all_subscribers only; archive_visibility independently remains public | gated | hidden. tagged_subset requires new formation rather than an allowed weekly choice. The provider serialization/account mapping still needs Phase B qualification.",
        "D34 proposes at most": "D34 adopts at most",
        "D26 proposes a **formation/admission-only** shadow": "D26 adopts a **formation/admission-only** shadow",
        "D23 proposes a **separate explicitly authorized read-only live probe**": "D23 adopts a **separate explicitly authorized read-only live probe**",
        "D40 recommends no minimum promotion target": "D40 adopts no minimum promotion target",
        "New checks below are **proposed specifications, not implemented in the current harness**.": "C28–C34 are adopted by D34. Phase A implements deterministic development paths; actual live qualification remains blocked by D29.",
        "pending D33–D36": "adopted under D33–D36",
        "5.3 Deterministic draft checks (proposed)": "5.3 Deterministic draft checks (D34 adopted; development implementation)",
        "Proposed cross-element scan and trace grammar": "D34-adopted cross-element scan and trace grammar",
        "Proposed conservative coverage": "D34-adopted conservative coverage",
        "therefore combines": "therefore combines",
        "5.5 Proposed version/addendum and deposit rubric (D33)": "5.5 Adopted version/addendum and deposit rubric (D33)",
        "The following three rules plus mandatory H_HOLD are proposals for Will, not delegated authority until ratified.": "D33 adopts the following three rules plus mandatory H_HOLD. The grant still requires formation/read-back/ratification before execution. No separate reading of §5.5 was recorded; a prospective pre-freeze revision remains possible, not silently made here.",
        "5.6 Exemplar-derived length profiles (D35)": "5.6 Exemplar-derived length profiles (D35 adopted method)",
        "The v0.3 observation cutoff is proposed as": "D36 adopts the observation cutoff of",
        "This cutoff/coverage and probe authorization are for Will's D36 ruling, not an instruction to make calls now.": "D36 settles the cutoff; intermediate observation/probe authorization and practical coverage still require qualification. No live call is made by Phase A.",
        "requires an exact-packet principal review": "requires an exact-packet principal review",
        "D41 records whether the disclosed influence is acceptable or a fresh non-executor-family rewrite is required before formation.": "D41 adopts disclosure of the historical influence and the prospective authorship exclusion, not a further fresh rewrite requirement.",
        "Before any v0.3 implementation, Will resolves D15–D41 and ratifies the formation request/grant/rubric.": "D15–D41 have been resolved, and this prompt authorizes Phase A development. Actual grant formation/read-back/ratification remain separate prerequisites to evaluation.",
        "A later authorized Codex phase may implement the delta, qualify stand-ins and demonstrate actual Quarto rendering during 5–8 December.": "Codex Phase A implements the adopted delta and stand-ins now and qualifies actual private-copy Quarto rendering; this is development evidence, not evaluation.",
        "After Will's decisions: implement/qualify": "D15–D41 adopted: implement/qualify",
        "D36/D39; feasibility pilot still needed": "D36/D39 adopted; actual human feasibility pilot still needed",
        "D39 proposal, not measured capacity": "D39-adopted allocation, not measured capacity",
        "Proposed total; D39 pending": "Adopted total; D39",
        "proposed total": "adopted total",
        "The revised F4/F7 wording and new F8/F9 targets are proposals requiring D37/D40/D38; until adopted, the original settled rules remain authoritative.": "D37/D40/D38 adopt the revised F4/F7 wording and F8/F9 targets respectively.",
        "Adopted targets and explicitly pending proposals": "Adopted targets, including D37/D38/D40",
        "D37 proposed revision": "D37 adopted revision",
        "Propose **90 recurring": "Adopt **90 recurring",
        "Until D37 is adopted the original 60-minute total remains the adopted rule; ": "D37 replaces the former 60-total rule; ",
        "D40 proposal": "D40 adopted",
        "D38 proposal": "D38 adopted",
        "with a proposed zero-material-escape target": "with the D38-adopted zero-material-escape target",
        "80% is a proposed practical threshold": "80% is the adopted prospective practical threshold",
        "F8's separate proposed public-escape target": "F8's separate D38-adopted public-escape target",
        "Retry/timeout clarification (D16 pending)": "Retry/timeout clarification (D16 adopted)",
        "Recommend **3 total": "Adopt **3 total",
        "local trust and seals (D25/D27)": "local trust and seals (D25/D27 adopted)",
        "D16 retry clarification adopted?": "D16 adopted retry clarification",
        "D37/F4, D38/F8–F9, D40/F7": "adopted D37/F4, D38/F8–F9, D40/F7",
        "Selected alert channel/receipt, manual-vs-scheduled launch (D30/D31), audience mapping (D17), exact independently formed holiday window (D32)": "Inbox email/receipt qualification and supervised manual launch (D30/D31), all_subscribers mapping (D17), independently formed 26–27 December email extra (D32)",
        "pre-review proposed grant": "pre-review proposed grant",
    }
    for old,new in substitutions.items():
        text = text.replace(old,new)
    # Replace the superseded exemplar-absence table, preserving a version marker.
    start = text.index("### [v0.3] 5.6")
    end = text.index("## 6. Sequence", start)
    text = text[:start] + """### [v0.3] 5.6 D35 length profiles and evidence

[v0.3] D35 adopts bounds derived from identified Will-approved exemplars and the recurring email pattern, not the first-issue welcome. Phase A uses pinned counter RGR-PUB/visible-words/1: strip exemplar front matter; replace Markdown links with labels; strip HTML/anchor attributes; count Unicode alphanumeric words with internal apostrophes/hyphens. Exact exemplar hashes/selectors/counts and rationale are in harness/records/phase-a/length-profiles.json; supplied exemplars remain unchanged. Rough MANIFEST.md counts are not the normative counter.

| Type | Recount / adopted method | Bounds and remaining confirmation |
| --- | --- | --- |
| [v0.3] Email recurring body | 140 words across New this week 66, Updated 56, Earlier notes 10, Next 7, sign-off 1; full body 189 includes excluded first-issue material | One exemplar only. Proposed section bounds 33–99, 28–84, 5–15, 3–11, 1 respectively; half-to-1.5x section counts are planning margins, not measured variability. Will confirms each before freeze. Required/optional sections follow actual manifest work; Next requires an exact brief line (D34) |
| [v0.3] Email subject | No explicit subject field in supplied body | Will confirms an exact title-based subject pattern/profile before freeze; no fabricated empirical bound |
| [v0.3] Zenodo description | 66, 56, 42, 109 words in four supplied bodies, excluding Notes: | Derived inclusive 42–109; preserve selectors/provenance; inferred identity mappings in exemplar headers need Will's confirmation |
| [v0.3] Zenodo version/related narrative | One Notes: example, 27 words; no separate related-narrative example | Proposed nonempty maximum 41 words, optional empty text allowed; Will confirms the profile, rather than accepting an invented default |
| [v0.3] Reading blurb | Two explicitly Will-written Run 0 bodies, 58/52 words | Derived inclusive 52–58; narrow empirical support and false-hold risk disclosed |
| [v0.3] Version-history change cell | Two prior cells, 2/10 words | Derived inclusive 2–10; fixed records rows use typed schema, not an arbitrary prose length |

[v0.3] Derived profiles use the D35 method; single/missing-example proposals are explicitly outstanding evidence items, not undecided D35 authority. DRILL may use profiles marked TEST_ONLY; those never qualify a real occurrence. Bounds on Will-authored edited output follow the D36 explicit length-override path; original failed/unknown receipts remain intact and fact/quote/privacy/authority gates are not waived.

""" + text[end:]
    # Fold the chosen operational modes into the body, not only the ruling ledger.
    text = text.replace("## 7. Notices", "[v0.3] D32 fixes the email extra window for the 25 December occurrence: 26 December 00:00 inclusive to 27 December 00:00 exclusive Halifax (04:00Z to 04:00Z), separately formed and approved by its own token. Friday site/Zenodo authority is unchanged. No extra formation/token is supplied by this RC1.\n\n## 7. Notices", 1)
    text = text.replace("### Adequacy scoring", "[v0.3] D30 chooses one inbox email alert channel, with the address held only in local configuration outside model context. Phase A implements its interface and mock acknowledgement only; real delivery/receipt qualification is Phase B. D31 chooses Will's supervised manual Friday launch, no resident scheduler: Will watches the running process, treats its exit as loss of automated monitoring, inspects durable action/notice ledgers before restarting, and resumes the same occurrence/IDs under C21. No restart can reset caps or extend a window; full coverage procedure is in the runbook.\n\n### Adequacy scoring", 1)
    text = text.replace("### [v0.3] 5.4 Fact and quotation coverage; limits", "[v0.3] D34 additionally requires every forward-looking Next/planned line to match Will's weekly brief exactly, or hold. Link slugs are taken only from the manifest; /notes/which-saturday/ must not be synthesized from the title Two Ways to Book the Wrong Room.\n\n### [v0.3] 5.4 Fact and quotation coverage; limits", 1)
    # Only proposal labels that now describe adopted rules, not unconcluded operational evidence.
    text = text.replace("(D33)", "(D33 adopted)").replace("(D36)", "(D36 adopted)")
    text = text.replace("For the proposed first-draft F8 target", "For the D38-adopted first-draft F8 target")
    text = text.replace("untested unless a separately adopted pre-freeze conditional target has eligible evidence.", "untested; natural candidates, promotions and later uses are logged descriptively, without a promotion target (D40).")
    text = text.replace("the recommended F7 effectiveness forecast remains untested.", "the D40-adopted F7 effectiveness forecast remains untested.")
    text = text.replace("This task creates five draft documents only. D15–D41 have been resolved, and this prompt authorizes Phase A development.", "This RC1 is a full candidate incorporating the adopted D15–D41 rulings. The Phase A prompt authorizes development implementation and verification, not a freeze or live operation.")
    target = PROTOCOL / "RGR-PUB-001-protocol-v0.3-rc1.md"
    with target.open("x", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print("Created RC1; no freeze, ratification or token")


if __name__ == "__main__":
    main()
