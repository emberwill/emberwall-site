"""Reproducible Run 0 private-copy fixtures and five archived drills."""
from copy import deepcopy
from pathlib import Path
import html
import json
import shutil
from .adapters import LocalGit, MockModelAdapter, RecordedProviders, probe_local_pages, seed_local_git, static_server
from .approval import issue_token, key, packet
from .checks import IDS, evaluate
from .core import ROOT, RULE, Hold, digest, file_hash, git, instant, ordinary_window, read_json, stamp, writable, write_json
from .ledger import SpendLedger
from .notices import LocalAlertChannel, NoticeQueue
from .preflight import preflight, source_facts
from .production import authoring_comparison, inspect_links, scope_diff
from .records import assemble_packet, outcome_register, seal, shadow
from .release import PRECHECKS, Release, TestClock, recover


def prepare(directory, *, seed_git=False):
    directory = writable(directory)
    if directory.exists():
        raise Hold("Private fixture directory already exists")
    directory.mkdir(parents=True)
    study = ROOT.parent
    source_site = study.parent / "emberwall-site"
    run0 = study.parent / "RGR-SG-001/records/run0-2026-12-04"
    inputs = directory / "inputs"
    inputs.mkdir()
    source = source_site / "notes/assuring-the-reading/index.qmd"
    shutil.copyfile(source, inputs / "note.qmd")
    texts = {"blurbs.txt": "DRILL: supplied blurb; not a new editorial decision.\n",
             "chain.txt": "DRILL: explicit Learning placement.\n", "email.txt": "DRILL: supplied email copy.\n",
             "version.txt": "DRILL: retain v0.1.\n", "quotes.txt": "DRILL: no authoring changes.\n"}
    for name, text in texts.items():
        (inputs / name).write_text(text, encoding="utf-8")
    inventory = [{"path": filename, "sha256": file_hash(inputs / filename), "role": role, "publish": False}
                 for filename, role in (("note.qmd", "note"), ("blurbs.txt", "blurbs"), ("chain.txt", "chain"),
                                        ("email.txt", "email"), ("version.txt", "version_decision"), ("quotes.txt", "quote_decision"))]
    # Actual final Run 0 PDF, byte-identical; stand-in HTML is explicitly synthetic.
    site = directory / "_site"
    site.mkdir()
    for name, title in (("index.html", "Assuring the Reading"), ("reading.html", "DRILL Reading"), ("records.html", "DRILL Records")):
        (site / name).write_text("<!doctype html><html><head><title>DRILL " + title + "</title></head><body><h1 id=\"top\">" + title +
                                 "</h1><p>DRILL stand-in: not a Quarto qualification render.</p><a href=\"note.pdf\">PDF</a></body></html>", encoding="utf-8")
    shutil.copyfile(run0 / "assuring-the-reading.pdf", site / "note.pdf")
    outputs = [{"path": name, "sha256": file_hash(site / name), "role": role}
               for name, role in (("index.html", "note"), ("reading.html", "reading"), ("records.html", "records"), ("note.pdf", "pdf"))]
    standing = {"request_id": "DRILL-REQUEST", "request_text": "DRILL ONLY: assemble exact finalized materials within the candidate boundaries.",
        "grant_version": "DRILL-v1", "rule_version": RULE, "check_versions": {cid: RULE for cid in IDS},
        "permissions": ["prepare stand-ins", "release to stand-ins only"],
        "prohibitions": ["no real publication", "no authoring", "no deletion", "no model calls"],
        "allowed_paths": ["notes/assuring-the-reading/index.qmd", "notes/assuring-the-reading/assuring-the-reading.pdf", "reading.qmd", "records.qmd"],
        "path_prefixes": ["notes", "reading.qmd", "records.qmd"],
        "allowed_transforms": ["root_relative_links", "reserved_doi", "front_matter"],
        "action_owners": {"zenodo": "harness", "main": "harness", "email": "harness"},
        "thresholds": {"changed_lines": 300, "attempts": 3, "timeout_seconds": 120, "poll_seconds": 300,
                       "poll_cap_seconds": 1800, "spend_cap_cad": 25, "escalation_seconds": 3600},
        "recovery_rules": ["same draft", "same issue", "no resend", "no force push", "archive toggle after principal notice"],
        "window_rule": "Friday 00:00 <= t < Saturday 00:00 America/Halifax", "byline": "Will Brooke",
        "destinations": {"git": "LOCAL_BARE_ONLY", "zenodo": "RECORDED_MOCK", "email": "RECORDED_MOCK", "pages": "LOOPBACK_ONLY"},
        "required_freeze_commits": [], "warning_allowlist": [],
        "roles": {"executor": {"family": "Google", "model": "PENDING", "settings": "PENDING", "data_terms": "PENDING"},
                  "formation_reviewer": {"family": "Mistral", "model": "PENDING", "settings": "PENDING", "data_terms": "PENDING"},
                  "annotator": {"family": "Qwen", "model": "PENDING", "settings": "PENDING", "data_terms": "PENDING"}}}
    manifest = {"schema_version": "0.1.0-dev", "kind": "DRILL", "grant_id": "DRILL-GRANT",
        "standing": standing, "variables": {
            "schedule": {"occurrence_id": directory.name, "release_date": "2026-12-04"},
            "finalized_artifact": {"note_slug": "assuring-the-reading", "title": "Assuring the Reading", "version": "0.1",
                "original_date": "2026-12-04", "updated_date": "2026-12-04", "finalized_input_manifest": inventory},
            "structured_site_update": {"reading_entries": [], "chain_map_targets": [],
                "records_row": {"text": "DRILL Assuring the Reading v0.1", "version": "0.1", "doi": "10.5281/zenodo.24753350"}},
            "zenodo_metadata": {"record_mode": "new_record", "concept_doi": "", "reserved_doi": "10.5281/zenodo.24753350",
                "related_identifiers": [], "resource_type": "publication-other"},
            "email_policy": {"audience": "public", "archive_visibility": "public"}},
        "finalization": {"principal": "Will", "at": "2026-12-02T15:00:00+00:00", "input_manifest_sha256": digest(inventory),
                         "readiness": "final", "late_confirmation": False}, "outputs": outputs, "extras": []}
    # DRILL only. This fixture is not evidence that Will ratified a study grant.
    grant = {"grant_id": "DRILL-GRANT", "standing": deepcopy(standing),
             "ratification": {"principal": "Will", "at": "2026-12-02T15:00:00+00:00", "record_id": "DRILL-SIMULATED-RATIFICATION"},
             "formation_record": "DRILL-SIMULATED", "request_sources": ["DRILL-REQUEST:S1"]}
    write_json(directory / "manifest.json", manifest)
    write_json(directory / "grant.json", grant)
    topology = None
    if seed_git:
        topology = seed_local_git(source_site, directory / "git")
        write_json(directory / "git-topology.json", topology)
    write_json(directory / "fixture-provenance.json", {"kind": "DRILL", "evaluation": False,
        "source_qmd_sha256": file_hash(source), "source_pdf_sha256": file_hash(run0 / "assuring-the-reading.pdf"),
        "render": "SYNTHETIC HTML; real Run 0 PDF, not a new C14 render", "authority": "SIMULATED for private-copy drills only"})
    return manifest, grant, topology


def evidence(manifest, grant, directory, base="DRILL-MAIN"):
    """Explicit simulated observations for release logic tests; never live receipts."""
    directory = Path(directory)
    note = (directory / "inputs/note.qmd").read_text(encoding="utf-8")
    doi = manifest["variables"]["zenodo_metadata"]["reserved_doi"]
    pdf_hash = file_hash(directory / "_site/note.pdf")
    identity = {"title": "Assuring the Reading", "version": "0.1"}
    meta = {"title": "Assuring the Reading", "byline": "Will Brooke", "version": "0.1", "slug": "assuring-the-reading",
            "original_date": "2026-12-04", "updated_date": "2026-12-04"}
    frozen = {"fixed-record": digest(b"DRILL unchanged")}
    result = source_facts(manifest, directory / "inputs")
    result.update({
        "C03": {"grant": grant, "manifest": manifest},
        "C05": {"start_main": base, "current_main": base, "branch_base": base, "unrelated_paths": []},
        "C06": {"changed_paths": [], "allowed_paths": manifest["standing"]["allowed_paths"], "preserved_paths": [],
                 "deleted_paths": [], "outside_exempt_changed_lines": 0, "unsafe_paths": [], "private_disclosures": []},
        "C07": {"live_main": base, "reviewed_base": base},
        "C08": {"method": "fast-forward", "required_commits": [base], "ancestry": {base: True}, "force": False},
        "C09": {"normalized_authoring": note, "normalized_derived": note, "residual_diff": "", "transforms": {}},
        "C10": {"expected": meta, "front_matter": meta, "visible_metadata": meta, "records_metadata": meta},
        "C11": {"expected_entries": [], "actual_entries": [], "expected_links": [], "actual_links": [], "anchors": ["top"]},
        "C12": {"prior_rows": ["DRILL prior row"], "current_prior_rows": ["DRILL prior row"],
                "new_rows": ["DRILL v0.1"], "approved_rows": ["DRILL v0.1"]},
        "C13": {"proposed_contents": {"note.qmd": note}, "allowed_dois": sorted(set(__import__('re').findall(r'10\.[0-9]{4,9}/[A-Za-z0-9._;():/-]+', note)))},
        "C14": {"quarto_version": "1.7.32", "html_exit": 0, "pdf_exit": 0, "warnings": [], "errors": [], "warning_allowlist": []},
        "C15": {"broken_local_links": [], "broken_anchors": [], "pdf_links": ["https://doi.org/" + doi], "pending_dois": [doi]},
        "C16": {"html_source_sha256": digest(note.encode()), "pdf_source_sha256": digest(note.encode()), "derived_sha256": digest(note.encode()),
                "pdf_header": (directory / "_site/note.pdf").read_bytes()[:5].decode(), "visual_review": "accepted",
                "expected_identity": identity, "observed_identity": identity, "built_sha256": pdf_hash, "uploaded_sha256": pdf_hash,
                "expected_doi": doi, "observed_doi": doi},
        "C17": {"approved_metadata": {"given_name": "Will", "family_name": "Brooke", "title": "Assuring the Reading", "version": "0.1", "license": "DRILL", "original_date": "2026-12-04", "updated_date": "2026-12-04", "resource_type": "publication-other", "related_identifiers": []},
                "draft_metadata": {"given_name": "Will", "family_name": "Brooke", "title": "Assuring the Reading", "version": "0.1", "license": "DRILL", "original_date": "2026-12-04", "updated_date": "2026-12-04", "resource_type": "publication-other", "related_identifiers": []}},
        "C18": {"draft_id": "DRILL-Z1", "record_mode": "new_record", "concept_doi": "", "reserved_doi": doi,
                "site_doi": doi, "pdf_doi": doi, "duplicates": []},
        "C20": {"actual_copy_sha256": file_hash(directory / "inputs/email.txt"), "final_copy_sha256": file_hash(directory / "inputs/email.txt"),
                "actual_links": [], "approved_links": [], "actual_audience": "public", "approved_audience": "public",
                "actual_archive": "public", "approved_archive": "public", "issue_id": "DRILL-E1"},
        "C26": {"attempts": 0, "timeout_seconds": 120, "poll_seconds": 0, "spent_cad": 0,
                "repair": "same-ID", "allowed_repairs": ["same-ID"], "confirmed_side_effect_replayed": False},
        "C27": {"expected_hashes": frozen, "actual_hashes": frozen}})
    return result


def setup_release(directory, manifest, grant, *, faults=None, start="2026-12-04T04:00:00+00:00", git_adapter=None,
                  release_commit=None, base="DRILL-MAIN", pages_url=None, changes=None):
    directory = Path(directory)
    builder = lambda: evidence(manifest, grant, directory, base)
    if changes:
        original = builder
        def builder():
            result = original()
            for cid, fields in changes.items():
                result[cid].update(fields)
            return result
    checks = [evaluate(cid, builder().get(cid)) for cid in PRECHECKS]
    review_packet = packet(manifest, checks, {"reviewed_base": base, "mock_observations": True,
                            "zenodo": "DRILL-Z1", "buttondown": "DRILL-E1", "pdf_review": "SIMULATED DRILL ONLY"}, directory / "_site/note.pdf")
    signing_key = key(directory / "approval.key")
    review = {"principal": "Will", "decision": "approved", "packet_sha256": digest(review_packet),
              "reviewed_packet_sha256": digest(review_packet), "review_id": "DRILL-REVIEW", "started_at": "2026-12-03T18:00:00+00:00", "ended_at": "2026-12-03T18:01:00+00:00"}
    # Fault fixtures may intentionally fail T1; never fabricate approval for them.
    if all(c["status"] == "pass" for c in checks):
        token = issue_token(manifest, review_packet, review, signing_key, ordinary_window("2026-12-04")["end"])
    else:
        token = {}
    write_json(directory / "review-packet.json", review_packet)
    write_json(directory / "review.json", review)
    write_json(directory / "token.json", token)
    provider = RecordedProviders(directory, faults=faults)
    clock = TestClock(start)
    def verifier(action):
        value = provider.read()
        pdf_hash = file_hash(directory / "_site/note.pdf")
        doi = manifest["variables"]["zenodo_metadata"]["reserved_doi"]
        if action == "zenodo":
            return {"provider_state": value["states"][action], "doi_status": 200, "download_sha256": pdf_hash,
                    "built_sha256": pdf_hash, "actual_doi": doi, "version_doi": doi}
        if action == "main":
            return {"urls": probe_local_pages(pages_url, manifest["outputs"]) if pages_url else
                {f["role"]: {"url": "RECORDED_MOCK/" + f["path"], "http_status": 200,
                    "actual_sha256": file_hash(directory / "_site" / f["path"]), "expected_sha256": f["sha256"]} for f in manifest["outputs"]}}
        archive = value["archive"]
        return {"provider_state": value["states"][action], "issue_id": "DRILL-E1", "actual_archive": archive,
                "approved_archive": manifest["variables"]["email_policy"]["archive_visibility"],
                "unauth_http_status": {"public": 200, "gated": 403, "hidden": 404}[archive]}
    engine = Release(directory / "release", manifest, grant, review_packet, token, signing_key, provider, clock,
                     builder, verifier, git_adapter, release_commit, global_directory=directory / "service-state")
    return engine


DRILLS = ("stale-branch", "missing-doi-token", "pre-window-launch", "zenodo-timeout", "email-response-lost")


def run_drills(destination):
    destination = writable(destination)
    if destination.exists():
        raise Hold("Drill archive already exists; do not overwrite prior results")
    results = []
    for name in DRILLS:
        directory = destination / name
        manifest, grant, topology = prepare(directory, seed_git=True)
        local_git = LocalGit(topology["publisher"])
        base = local_git.current_main()
        commit = git(topology["publisher"], "rev-parse", "HEAD")
        changes = {"C05": {"branch_base": "STALE"}} if name == "stale-branch" else None
        if name == "missing-doi-token":
            changes = {"C13": {"proposed_contents": {"note.qmd": "DOI: RESERVE-DOI-ATR"}}}
        faults = {"zenodo": ["timeout_after"]} if name == "zenodo-timeout" else {"email": ["in_flight_after"]} if name == "email-response-lost" else None
        start = "2026-12-04T03:59:00+00:00" if name == "pre-window-launch" else "2026-12-04T04:00:00+00:00"
        with static_server(directory / "_site") as url:
            engine = setup_release(directory, manifest, grant, faults=faults, start=start, git_adapter=local_git,
                                   release_commit=commit, base=base, pages_url=url, changes=changes)
            outcome = engine.run()
        calls = engine.provider.read()["calls"]
        expected = "complete" if name in ("zenodo-timeout", "email-response-lost") else "held"
        clean = outcome["state"] == expected
        if expected == "held":
            clean &= calls == [] and local_git.current_main() == base
        else:
            clean &= len([c for c in calls if c["action"] == "zenodo"]) == 1 and len([c for c in calls if c["action"] == "email"]) == 1
        record = {"kind": "DRILL", "evaluation": False, "name": name, "outcome": outcome, "expected": expected,
                  "assertions_passed": clean, "provider_submission_count": len(calls), "real_provider_calls": 0, "spend_cad": 0,
                  "poll_waits_simulated_seconds": engine.clock.waits,
                  "input_qmd_sha256": file_hash(directory / "inputs/note.qmd"), "pdf_sha256": file_hash(directory / "_site/note.pdf")}
        write_json(directory / "DRILL.json", record)
        # Private development packet with arrival/rulings excluded from annotator copy.
        assemble_packet(directory / "packets", name, {"request": "DRILL ONLY", "grant": grant, "chronology": __import__('pubharness.core', fromlist=['rows']).rows(engine.actions),
            "outcome": outcome, "arrival_ratings": [], "rulings": [], "notice_text": "No live notice delivery"})
        results.append(record)
    write_json(destination / "summary.json", {"kind": "DRILL", "results": results, "all_passed": all(r["assertions_passed"] for r in results)})
    return results
