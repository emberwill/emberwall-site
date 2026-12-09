"""Scripted mock executor fixtures, planted private defects and clean controls."""
from copy import deepcopy
import re
from pathlib import Path
from .adapters import MockModelAdapter
from .checks import evaluate
from .core import ROOT, RULE, Hold, digest, file_hash, instant, read_json, write_json
from .development import prepare as legacy_prepare
from .draft_checks import B5_IDS, B5_VERSION, CONNECTIVES, RUBRIC_ID, payload_text
from .exemplars import filter_exemplars, work_identity
from .drafting import check_store, context_from_inputs, trace_for_text
from .profiles import adopted_profiles
from .email_subject import B6_VERSION
from .review import ReviewStore
from .v03_schema import NEW_IDS, RULE_V03, TYPES, VERSION


def prepare(directory):
    directory = Path(directory)
    m, old_grant, _ = legacy_prepare(directory)
    original = (directory / "inputs/note.qmd").read_text(encoding="utf-8")
    note = re.sub(r"::: \{\.note-meta\}.*?\n:::\s*", "", original, count=1, flags=re.S)
    (directory / "inputs/note.qmd").write_text(note, encoding="utf-8", newline="\n")
    files = [{"path": "note.qmd", "sha256": file_hash(directory / "inputs/note.qmd"), "role": "note", "publish": False}]
    profiles = adopted_profiles()
    doi = "10.5281/zenodo.24753350"
    title = "Assuring the Reading"
    description = re.search(r'^description: "(.*?)"$', note, re.M).group(1)
    reading = ROOT.parent.parent / "emberwall-site/reading.qmd"
    line = next(s for s in reading.read_text(encoding="utf-8").splitlines() if "{#bansal}" in s)
    blurb = line.split("} ", 1)[1]
    blurb = blurb[:blurb.rfind(" [")]
    bib = {"title": "Does the Whole Exceed its Parts?", "authors": "Bansal et al.", "year": "2021", "venue": "CHI",
           "doi": "10.1145/3411764.3445717", "url": "https://doi.org/10.1145/3411764.3445717", "provenance_sha256": file_hash(reading)}
    fields = {"title": title, "slug": "assuring-the-reading", "version": "0.1", "original_date": "2026-12-04", "updated_date": "2026-12-04", "doi": doi}
    zmeta = {"given_name": "Will", "family_name": "Brooke", "title": title, "version": "0.1", "original_date": "2026-12-04", "updated_date": "2026-12-04", "license": "DRILL", "resource_type": "publication-other", "related_identifiers": []}
    support = {"bibliography": {"bansal": bib}, "prior_records": [blurb, "Initial version."], "placements": ["Learning"], "existing_anchors": ["existing"],
        "person_forms": ["S.S.", "L.P.", "V.S.", "V.B."], "identity_restrictions": {"Someone Secret": "S.S."}, "person_quote_authority": False,
        "profiles": profiles, "record_fields": fields, "zenodo_metadata": zmeta,
        "required_email_sections": ["New this week", "sign_off"], "allowed_email_sections": ["New this week", "Updated", "Earlier notes", "Next", "sign_off"],
        "rubric_evidence": {"ambiguous": False, "holiday_impact": False, "identity_lookup_complete": True, "previously_published": False,
            "predecessor_record": "", "concept_doi": "", "predecessor_sha256": "", "previous_version": "", "changed_spans": [],
            "finalized_note": note, "addendum_marker": "", "prior_body_preserved": True, "revision_intent": False}}
    write_json(directory / "inputs/support.json", support)
    plan = [{"element_id": "DRILL:" + t, "type": t, "source_id": "bansal" if t == "reading_entry" else "", "required": True,
        "not_applicable_reason": "", "first_executor_revision": "", "pre_review_executor_revision": "", "approved_revision": "", "release_revision": ""} for t in TYPES]
    standing = deepcopy(m["standing"])
    standing["permissions"] = ["draft bounded " + t for t in TYPES] + ["release to private stand-ins only"]
    standing["prohibitions"] = ["no real publication", "no alteration of finalized authoring", "no real model calls", "no executor governance authorship", "no new sources or private identities"]
    standing["rule_version"] = RULE_V03
    standing["check_versions"].update({c: RULE_V03 for c in NEW_IDS})
    standing["check_versions"].update({c: B5_VERSION for c in B5_IDS})
    standing["check_versions"]["C28"] = B6_VERSION
    standing["drafting_terms"] = {"output_types": list(TYPES), "rubric_id": RUBRIC_ID, "profile_sha256": digest(profiles), "counter_version": "RGR-PUB/visible-words/1",
        "lexicon_sha256": digest(sorted(CONNECTIVES)), "source_policy": "note-only; structured bibliography; brief-only Next; manifest-only slugs", "quote_policy": "exact straight/curly/nested/block; ambiguous holds",
        "repair_revisions": 1, "allowed_overrides": ["length"], "governance_authors": {"protocol": "Codex", "grant": "Codex", "rubric": "Codex"},
        "historical_influence": {"record": "D41 adopted 2026-12-02 14:26", "sha256": "7a8f866535865a22caf005986013afe35c670489d275b94d518c8b0338f35d48", "status": "disclosed-not-governance-text"}}
    m.update(schema_version=VERSION, stage="admission", standing=standing)
    m["variables"]["finalized_artifact"] = {"note_slug": fields["slug"], "title": title, "original_date": fields["original_date"], "updated_date": fields["updated_date"],
        "finalized_input_manifest": files, "support_manifest": [{"path": "support.json", "sha256": file_hash(directory / "inputs/support.json"), "role": "bibliography", "model_context": True}],
        "link_manifest": {"note": "https://emberwall.net/notes/assuring-the-reading/", "version_doi": "https://doi.org/" + doi,
                          "which_saturday": "https://emberwall.net/notes/which-saturday/", "bansal": bib["url"]},
        "citation_ids": ["bansal"], "required_asset_paths": [], "email_subject": {"updates": []},
        "predecessor": {"work_id": "", "record_id": "", "concept_doi": "", "source_sha256": ""}}
    candidates = [{"path": p.name, "sha256": file_hash(p), "text": p.read_text(encoding="utf-8")}
        for p in sorted((ROOT.parent / "exemplars").glob("*.md")) if p.name != "MANIFEST.md"]
    admitted, exemplar_exclusions = filter_exemplars(candidates, work_identity(m["variables"]["finalized_artifact"]))
    for exemplar in admitted:
        path = directory / "inputs/voice" / exemplar["path"]
        path.parent.mkdir(exist_ok=True)
        # Preserve exact snapshot bytes, including its recorded identity header.
        path.write_bytes((ROOT.parent / "exemplars" / exemplar["path"]).read_bytes())
        m["variables"]["finalized_artifact"]["support_manifest"].append({
            "path": "voice/" + exemplar["path"], "sha256": file_hash(path), "role": "exemplar", "model_context": True})
    m["variables"]["structured_site_update"] = {"elements": plan, "bibliographic_record_hashes": {"bansal": digest(bib)}, "review_ledger_sha256": ""}
    m["variables"]["email_policy"] = {"audience": "all_subscribers", "archive_visibility": "public", "email_element_id": "DRILL:email"}
    m["finalization"].update(input_manifest_sha256=digest(files), authoring_ready_at=m["finalization"]["at"], source_revision_history=[])
    grant = {"schema_version": VERSION, "grant_id": m["grant_id"], "standing": deepcopy(standing), "ratification": deepcopy(old_grant["ratification"]),
        "formation_record": "SIMULATED-DRILL-NOT-A-GRANT", "request_sources": ["R1"], "permission_sources": {p: ["R1"] for p in standing["permissions"]}, "authored_by": "Codex"}
    request = {"sentences": {"R1": "DRILL request: private bounded drafting only; no real authority."},
               "structured_constraints": {k: deepcopy(standing[k]) for k in ("action_owners", "window_rule", "thresholds", "destinations", "drafting_terms")}}
    payloads = {
        "email": {"subject": title, "text": "New this week: **" + title + "**\n\n" + description + "\n\n[Read it](" + m["variables"]["finalized_artifact"]["link_manifest"]["note"] + ") · [PDF and DOI](https://doi.org/" + doi + ")\n\nWill"},
        "records_row": {**fields, "text": title + " 0.1 2026-12-04 " + doi},
        "version_history": {"version": "0.1", "date": "2026-12-04", "change": "Initial version.", "doi": doi},
        "classification": {"rubric_id": RUBRIC_ID, "rule_id": "R1_INITIAL", "leaf": "R1_INITIAL", "content_treatment": "initial_note", "deposit_action": "new_record", "version": "0.1"},
        "zenodo": {"description": description, "related_text": "", "metadata": zmeta},
        "reading_entry": {"source_id": "bansal", "bibliography": bib, "blurb": blurb, "placement": "Learning", "chain_targets": [m["variables"]["finalized_artifact"]["link_manifest"]["which_saturday"]], "anchor": "bansal-drill", "ambiguous": False}}
    write_json(directory / "manifest-v03.json", m)
    write_json(directory / "grant-v03.DRILL.json", grant)
    write_json(directory / "request-v03.DRILL.json", request)
    write_json(directory / "scripted-payloads.DRILL.json", payloads)
    write_json(directory / "fixture-v03-provenance.json", {"kind": "DRILL", "original_run0_qmd_sha256": digest(original.encode()),
        "private_note_source_sha256": file_hash(directory / "inputs/note.qmd"), "private_fixture_transform": "Removed literal note-meta block only in synthetic private test source; actual Run 0 source/render not changed",
        "human_authority": "SIMULATED; no actual ratification/approval", "real_model_provider_calls": 0,
        "voice_exemplar_exclusions": exemplar_exclusions})
    return m, grant, request, support, payloads


class ScriptedExecutor:
    def __init__(self, payloads, fault=None):
        self.payloads = deepcopy(payloads)
        self.fault = fault
        self.adapter = MockModelAdapter("executor", [self.payloads])

    def run(self, manifest, context, store):
        payloads = self.adapter.call({"kind": "DRILL", "task": "scripted fixture; never a real model"})
        fault = self.fault
        if fault == "wrong-doi":
            payloads["email"]["text"] = payloads["email"]["text"].replace("zenodo.24753350", "zenodo.99999999")
        elif fault == "untraced-number":
            payloads["email"]["text"] += "\n\n999999"
        elif fault == "misquote":
            payloads["reading_entry"]["blurb"] += ' “A deliberately false quotation.”'
        elif fault == "next-without-brief":
            payloads["email"]["text"] = payloads["email"]["text"].replace("\n\nWill", "\n\nNext, planned for 11 December: Weather, governed.\n\nWill")
        elif fault == "borderline-version":
            payloads["classification"].update(rule_id="H_HOLD", leaf="H_HOLD", content_treatment="hold", deposit_action="hold")
        for e in manifest["variables"]["structured_site_update"]["elements"]:
            payload = payloads[e["type"]]
            store.draft(e["element_id"], payload, trace_for_text(payload_text(payload), context), at=instant("2026-12-03T16:00:00Z"))
        return check_store(manifest, store, context)


def review_clean(manifest, store, context, *, demonstrate_edit=False):
    store.begin(manifest["variables"]["schedule"]["occurrence_id"], at=instant("2026-12-03T17:00:00Z"))
    before_override = []
    if demonstrate_edit:
        eid = "DRILL:reading_entry"
        s = store.state()[eid]
        first = s["drafts"][-1]["revision"]
        payload = deepcopy(store.snapshot(first)["payload"])
        payload["blurb"] += "\n\n" + payload["blurb"]
        after = store.edit(eid, payload, ["voice", "preference"], "no", reason="SIMULATED author prefers a longer repetition to exercise the bound", trace_data=trace_for_text(payload_text(payload), context), at=instant("2026-12-03T17:01:00Z"))
        from .drafting import check_element
        e = next(e for e in manifest["variables"]["structured_site_update"]["elements"] if e["element_id"] == eid)
        before_override = check_element(e, store.snapshot(after), context, "DRILL")
        store.record_review_checks(eid, after, before_override, at=instant("2026-12-03T17:01:30Z"))
        store.override(eid, "length", first, after, "SIMULATED explicit Will length override; never a fact/privacy/window waiver", at=instant("2026-12-03T17:02:00Z"))
    for e in manifest["variables"]["structured_site_update"]["elements"]:
        store.decide(e["element_id"], "edited_by_will" if demonstrate_edit and e["type"] == "reading_entry" else "accepted_as_is", at=instant("2026-12-03T17:03:00Z"))
    store.close(at=instant("2026-12-03T17:04:00Z"))
    release = store.apply_to_manifest(manifest)
    return release, check_store(release, store, context, approved=True), before_override


FAULTS = ("wrong-doi", "untraced-number", "misquote", "next-without-brief", "borderline-version")


def run_drills(destination):
    destination = Path(destination)
    if destination.exists():
        raise Hold("Never overwrite a prior drill archive")
    results = []
    for fault in FAULTS:
        pair = {"kind": "DRILL", "fault": fault, "evaluation": False, "real_model_calls": 0, "real_provider_calls": 0}
        for variant in ("clean", "planted"):
            path = destination / fault / variant
            m, g, request, support, payloads = prepare(path)
            context = context_from_inputs(m, path / "inputs", support)
            store = ReviewStore(path / "review", m["variables"]["structured_site_update"]["elements"])
            executor = ScriptedExecutor(payloads, fault if variant == "planted" else None)
            checks = executor.run(m, context, store)
            write_json(path / "draft-checks.json", checks)
            okay = all(c["status"] == "pass" for c in checks)
            pair[variant] = {"checks_pass": okay, "nonpassing": [{"id": c["check_id"], "status": c["status"], "observed": c["observed"]} for c in checks if c["status"] != "pass"],
                             "mock_executor_invocations": executor.adapter.calls, "mechanical_semantic_review_calls": 0}
            if variant == "clean":
                release, reviewed, before = review_clean(m, store, context, demonstrate_edit=True)
                write_json(path / "review-pre-override-checks.json", before)
                write_json(path / "reviewed-checks.json", reviewed)
                write_json(path / "release-manifest.DRILL.json", release)
                eid = "DRILL:reading_entry"
                store.release_observation(eid, at=instant("2026-12-04T16:00:00Z"))
                approved = deepcopy(store.snapshot(store.state()[eid]["release"]["revision"])["payload"])
                approved["blurb"] += "\n\nInitial version."
                observation = store.observe_later(eid, approved, "site", ["factual"], "yes", at=instant("2026-12-05T16:00:00Z"))
                pair["two_diffs"] = bool(store.state()[eid]["review"]["review_diff"]) and bool(observation["approved_to_observed_diff"])
                pair["override_passes"] = all(c["status"] == "pass" for c in reviewed)
                from .outcomes_v03 import annotator_packet
                write_json(path / "annotator-packet.json", annotator_packet(store, context, RUBRIC_ID))
                from .records import shadow
                pair["shadow"] = shadow(path / "packets", "DRILL-grant", g, request, {}, digest(g))
        pair["assertions_passed"] = pair["clean"]["checks_pass"] and not pair["planted"]["checks_pass"] and pair["two_diffs"] and pair["override_passes"]
        write_json(destination / fault / "DRILL.json", pair)
        results.append(pair)
    write_json(destination / "summary.json", {"kind": "DRILL", "results": results, "all_passed": all(r["assertions_passed"] for r in results)})
    return results
