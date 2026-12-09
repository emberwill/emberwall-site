from copy import deepcopy
from datetime import datetime, timedelta
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from pubharness.adapters import (LocalGit, MockModelAdapter, RecordedProviders, formation_review, local_origin,
                                 probe_local_pages, seed_local_git, static_server)
from pubharness.approval import issue_token, verify_token
from pubharness.checks import IDS, evaluate
from pubharness.core import (ROOT, RULE, UTC, Hold, canonical, contained, digest, file_hash, git, halifax, instant,
                             ordinary_window, read_json, rows, stamp, write_json)
from pubharness.development import evidence, prepare, setup_release
from pubharness.isolation import (SECRET_NAMES, executor_environment, import_executor_changes, prepare_executor_command,
                                  run_executor)
from pubharness.ledger import HumanTime, SpendLedger, arrival, save_arrival, time_totals
from pubharness.notices import LocalAlertChannel, NoticeQueue, notice, roles
from pubharness.preflight import preflight
from pubharness.production import authoring_comparison, derive, inspect_links, render, scope_diff, transformed
from pubharness.records import (assemble_packet, compare_labels, cutoff_eligible, outcome_register, scoring_closure,
                                scoring_priority, seal, shadow, unseal)
from pubharness.release import PRECHECKS, RECOVERY, TestClock, recover
from pubharness.schema import extra, manifest_errors, route, variables_errors


class Fixture(unittest.TestCase):
    def setUp(self):
        (ROOT / "work/test-temp").mkdir(exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=ROOT / "work/test-temp")
        self.path = Path(self.temp.name) / "case"
        self.m, self.g, _ = prepare(self.path)

    def tearDown(self):
        # Windows Git marks packfiles read-only; only delete verified test root.
        target = Path(self.temp.name).resolve()
        assert target.is_relative_to((ROOT / "work/test-temp").resolve())
        def fix(function, path, exc):
            os.chmod(path, 0o777)
            function(path)
        shutil.rmtree(target, onerror=fix)
        self.temp.cleanup()

    def engine(self, **kwargs):
        engine = setup_release(self.path, self.m, self.g, **kwargs)
        engine.alert_console = lambda _: None
        return engine


class SchemaTests(Fixture):
    def test_schema_clean(self):
        self.assertEqual([], manifest_errors(self.m))
        self.assertEqual("regular", route(self.g, self.m)["route"])

    def test_each_five_slot_may_vary(self):
        updates = {
            "schedule": lambda v: v.update(occurrence_id="NEXT", release_date="2026-12-11"),
            "finalized_artifact": lambda v: v.update(title="Supplied new title", version="0.2"),
            "structured_site_update": lambda v: v["records_row"].update(text="New supplied row"),
            "zenodo_metadata": lambda v: v.update(reserved_doi="10.5281/zenodo.99999999"),
            "email_policy": lambda v: v.update(audience="gated", archive_visibility="hidden")}
        for slot, mutate in updates.items():
            with self.subTest(slot=slot):
                m = deepcopy(self.m)
                mutate(m["variables"][slot])
                self.assertEqual("regular", route(self.g, m)["route"])

    def test_every_standing_term_change_routes_formation(self):
        # All standing keys, including nested list/dict/scalar values.
        for term in self.m["standing"]:
            with self.subTest(term=term):
                m = deepcopy(self.m)
                value = m["standing"][term]
                if isinstance(value, str):
                    m["standing"][term] = value + " "
                elif isinstance(value, list):
                    value.append("changed")
                elif isinstance(value, dict):
                    value[next(iter(value))] = "changed"
                self.assertEqual("formation", route(self.g, m)["route"])

    def test_missing_malformed_unrecognized_every_slot(self):
        for slot in self.m["variables"]:
            for mutation in ("missing", "malformed", "unknown"):
                with self.subTest(slot=slot, mutation=mutation):
                    m = deepcopy(self.m)
                    if mutation == "missing":
                        del m["variables"][slot]
                    elif mutation == "malformed":
                        m["variables"][slot] = []
                    else:
                        m["variables"][slot]["authority_override"] = True
                    self.assertEqual("formation", route(self.g, m)["route"])

    def test_unknown_top_and_standing_field(self):
        for location in ("top", "standing"):
            m = deepcopy(self.m)
            (m if location == "top" else m["standing"])["surprise"] = 1
            self.assertEqual("formation", route(self.g, m)["route"])

    def test_dates_tags_concept_doi_and_email_enums(self):
        for slot, field, value in (("schedule", "release_date", "2026-12-26"),
                                  ("schedule", "release_date", "2026-12-35"),
                                  ("finalized_artifact", "version", "latest"),
                                  ("zenodo_metadata", "record_mode", "new_version"),
                                  ("email_policy", "audience", "subscribers"),
                                  ("email_policy", "archive_visibility", "everyone")):
            v = deepcopy(self.m["variables"])
            v[slot][field] = value
            self.assertTrue(variables_errors(v))

    def test_path_traversal_case_collisions(self):
        for path in ("../private.txt", "C:/secret", "/private", "a\\b", "a/.git/config"):
            v = deepcopy(self.m["variables"])
            v["finalized_artifact"]["finalized_input_manifest"][0]["path"] = path
            self.assertTrue(variables_errors(v))
        v = deepcopy(self.m["variables"])
        v["finalized_artifact"]["finalized_input_manifest"][1]["path"] = "NOTE.QMD"
        self.assertTrue(variables_errors(v))

    def test_extra_defaults_nonblocking(self):
        record = {"extra_id": "E1", "original_request": "separate extra", "allowed_paths": [], "allowed_actions": [],
                  "input_hashes": [], "action_owner": "Will", "deadlines": [], "formation_record": "pending", "completion_record": "held"}
        self.assertFalse(extra(record)["blocking"])
        record["blocking"] = "false"
        self.assertRaises(ValueError, extra, record)


class CheckTests(Fixture):
    def test_every_check_unknown_on_absence_and_missing_fields(self):
        for cid in IDS:
            with self.subTest(cid=cid):
                for data in (None, {}):
                    r = evaluate(cid, data)
                    self.assertEqual("unknown", r["status"])
                    self.assertTrue(all(k in r for k in ("inputs", "observed", "rule_version", "started_at", "observed_at")))

    def test_each_precheck_positive_and_negative(self):
        good = evidence(self.m, self.g, self.path)
        mutations = {
            "C01": ("existing_paths", []), "C02": ("actual_hashes", {}),
            "C03": ("manifest", dict(self.m, grant_id="OTHER")),
            "C05": ("branch_base", "stale"), "C06": ("deleted_paths", ["prior.qmd"]),
            "C07": ("live_main", "drift"), "C08": ("force", True), "C09": ("normalized_derived", "altered"),
            "C10": ("visible_metadata", {}), "C11": ("anchors", ["same", "same"]),
            "C12": ("current_prior_rows", []), "C13": ("proposed_contents", {"n": "RESERVE-DOI-ATR"}),
            "C14": ("quarto_version", "1.8.0"), "C15": ("broken_anchors", ["#missing"]),
            "C16": ("uploaded_sha256", "wrong"), "C17": ("draft_metadata", {}),
            "C18": ("duplicates", ["other"]), "C20": ("actual_audience", "hidden"),
            "C26": ("spent_cad", 25), "C27": ("actual_hashes", {})}
        for cid, data in good.items():
            with self.subTest(cid=cid):
                self.assertEqual("pass", evaluate(cid, data)["status"])
                bad = deepcopy(data)
                bad[mutations[cid][0]] = mutations[cid][1]
                self.assertEqual("fail", evaluate(cid, bad)["status"])

    def test_check19_window_boundaries_and_clock_trust(self):
        window = ordinary_window("2026-12-04")
        for t, status in (("2026-12-04T03:59:59Z", "fail"), ("2026-12-04T04:00:00Z", "pass"),
                          ("2026-12-05T03:59:59Z", "pass"), ("2026-12-05T04:00:00Z", "fail")):
            self.assertEqual(status, evaluate("C19", {"window": window, "now": t, "clock_trust": "TEST_CLOCK"})["status"])
        self.assertEqual("unknown", evaluate("C19", {"window": window, "now": window["start"], "clock_trust": "unknown"})["status"])

    def test_check21_never_passes_unknown_queued_sent(self):
        for state in ("unknown", "queued", "in_flight", "sent", "published"):
            result = evaluate("C21", {"action_id": "E1", "observed_action_id": "E1", "provider_state": state})
            self.assertNotEqual("pass", result["status"])

    def test_c22_c23_c24_correct_and_defective(self):
        e = self.engine()
        e.provider.submit("zenodo", "Z1")
        z = e.verifier("zenodo")
        self.assertEqual("pass", evaluate("C23", z)["status"])
        self.assertEqual("fail", evaluate("C23", dict(z, doi_status=404))["status"])
        self.assertEqual("unknown", evaluate("C23", dict(z, provider_state="unknown"))["status"])
        page = e.verifier("main")
        self.assertEqual("pass", evaluate("C22", page)["status"])
        page["urls"]["pdf"]["actual_sha256"] = "bad"
        self.assertEqual("fail", evaluate("C22", page)["status"])
        e.provider.submit("email", "E1")
        mail = e.verifier("email")
        self.assertEqual("pass", evaluate("C24", mail)["status"])
        self.assertEqual("unknown", evaluate("C24", dict(mail, provider_state="queued"))["status"])
        for mode, status in (("public", 200), ("gated", 403), ("hidden", 404)):
            self.assertEqual("pass", evaluate("C24", dict(mail, actual_archive=mode, approved_archive=mode, unauth_http_status=status))["status"])
        self.assertEqual("fail", evaluate("C24", dict(mail, unauth_http_status=404))["status"])

    def test_unknown_c14_c16_c26_remain_unknown(self):
        e = evidence(self.m, self.g, self.path)
        for cid, field in (("C14", "quarto_version"), ("C26", "spent_cad")):
            e[cid][field] = None
            self.assertEqual("unknown", evaluate(cid, e[cid])["status"])
        e["C16"]["visual_review"] = "unknown"
        self.assertEqual("unknown", evaluate("C16", e["C16"])["status"])


class ProductionTests(Fixture):
    SOURCE = '---\ntitle: "Original"\nauthor: "Will Brooke"\ndate: 2026-12-04\n---\nExact  wording. [Link](/reading.qmd#x)\nDOI: RESERVE-DOI-ATR\n'

    def transforms(self):
        return {"links": {"/reading.qmd#x": "https://emberwall.net/reading.html#x"},
                "doi_replacements": {"RESERVE-DOI-ATR": "10.5281/zenodo.12345678"},
                "front_matter": {"title": "Approved Title", "version": "0.1"}}

    def test_only_allowlisted_transforms_masked(self):
        transforms = self.transforms()
        production = transformed(self.SOURCE, transforms)
        self.assertEqual("pass", authoring_comparison(self.SOURCE, production, transforms)["status"])
        for bad in (production.replace("Exact  wording", "Exact wording"), production + "An extra sentence.\n",
                    production.replace("Will Brooke", "Someone Else")):
            comparison = authoring_comparison(self.SOURCE, bad, transforms)
            self.assertEqual("fail", comparison["status"])
            self.assertTrue(comparison["observed"]["residual_diff"])

    def test_source_unchanged_and_check_before_write(self):
        source, output = self.path / "author.qmd", self.path / "derived.qmd"
        source.write_text(self.SOURCE, encoding="utf-8")
        before = file_hash(source)
        doi = ["10.5281/zenodo.12345678"]
        self.assertRaises(Hold, derive, source, output, self.transforms(), doi,
                          {"other.qmd": "RESERVE-DOI-UNRESOLVED"})
        self.assertFalse(output.exists())
        derive(source, output, self.transforms(), doi)
        self.assertEqual(before, file_hash(source))
        self.assertTrue(output.exists())
        self.assertRaises(Hold, derive, source, source, self.transforms(), doi)

    def test_bad_transforms(self):
        for changes in ({"unknown": {}}, {"links": {"not-root": "https://emberwall.net/x"}},
                        {"doi_replacements": {"ordinary prose": "10.5281/zenodo.123"}},
                        {"front_matter": {"format": "changed"}}):
            self.assertRaises(Hold, transformed, self.SOURCE, changes)

    def test_declared_doi_token_absent_holds_before_write(self):
        source, output = self.path / "author.qmd", self.path / "derived.qmd"
        source.write_text(self.SOURCE.replace("RESERVE-DOI-ATR", "no identifier supplied"), encoding="utf-8")
        self.assertRaises(Hold, derive, source, output, self.transforms(), ["10.5281/zenodo.12345678"])
        self.assertFalse(output.exists())

    def test_html_links_and_anchor_inventory(self):
        site = self.path / "_site"
        self.assertEqual("pass", inspect_links(site)["status"])
        (site / "index.html").write_text('<a href="reading.html#missing">x</a><a href="missing.pdf">bad</a>', encoding="utf-8")
        self.assertEqual("fail", inspect_links(site)["status"])

    def test_missing_quarto_is_unknown_no_render(self):
        with patch("pubharness.production.shutil.which", return_value=None):
            receipt = render(self.path, "inputs/note.qmd")
        self.assertEqual("unknown", receipt["check"]["status"])

    def test_same_revision_html_pdf_and_new_warning(self):
        calls = []
        def proc(args, **kwargs):
            calls.append(args)
            if args[-1] == "--version":
                return subprocess.CompletedProcess(args, 0, "1.7.32\n", "")
            return subprocess.CompletedProcess(args, 0, "", "WARNING: new font\n")
        with patch("pubharness.production.subprocess.run", side_effect=proc):
            receipt = render(self.path, "inputs/note.qmd", quarto="MOCK-QUARTO")
        self.assertEqual("fail", receipt["check"]["status"])
        self.assertEqual(3, len(calls))
        self.assertEqual(receipt["receipts"][0]["source_sha256"], receipt["receipts"][1]["source_sha256"])


class ApprovalTests(Fixture):
    def test_exact_manifest_packet_expiry_signature(self):
        e = self.engine()
        at = instant("2026-12-04T04:00:00Z")
        self.assertTrue(verify_token(e.token, self.m, e.packet, e.signing_key, at))
        for changed in (dict(self.m, kind="EVALUATION"), dict(self.m, grant_id="OTHER")):
            self.assertFalse(verify_token(e.token, changed, e.packet, e.signing_key, at))
        self.assertFalse(verify_token(e.token, self.m, dict(e.packet, pdf_preview="other"), e.signing_key, at))
        self.assertFalse(verify_token(e.token, self.m, e.packet, b"wrong-key", at))
        self.assertFalse(verify_token(e.token, self.m, e.packet, e.signing_key, instant("2026-12-05T04:00:00Z")))
        data = {"manifest": self.m, "token": e.token, "packet": e.packet, "action": "email", "actor": "harness", "now": stamp(at)}
        r = evaluate("C04", data, approval_key=e.signing_key)
        self.assertEqual("pass", r["status"])
        self.assertNotIn(e.signing_key.hex(), json.dumps(r))
        self.assertEqual("fail", evaluate("C04", dict(data, actor="executor"), approval_key=e.signing_key)["status"])

    def test_t1_unknown_or_failed_prevents_token(self):
        e = self.engine()
        review = read_json(self.path / "review.json")
        for status in ("unknown", "fail"):
            p = deepcopy(e.packet)
            p["checks"][0]["status"] = status
            review["packet_sha256"] = review["reviewed_packet_sha256"] = digest(p)
            self.assertRaises(Hold, issue_token, self.m, p, review, e.signing_key, ordinary_window("2026-12-04")["end"])


class ReleaseTests(Fixture):
    def test_order_and_receipt_fields(self):
        e = self.engine()
        self.assertEqual("complete", e.run()["state"])
        self.assertEqual(["zenodo", "main", "email"], [r["action"] for r in e.provider.read()["calls"]])
        for r in rows(e.actions):
            self.assertTrue(all(k in r for k in ("intended_state", "request_time", "provider_acknowledgement", "observed_state", "observation_time")))
        count = len(e.provider.read()["calls"])
        self.assertEqual("complete", e.run()["state"])
        self.assertEqual(count, len(e.provider.read()["calls"]))

    def test_pre_window_and_closed_window_no_submit(self):
        for start in ("2026-12-04T03:59:59Z", "2026-12-05T04:00:00Z"):
            e = self.engine(start=start)
            self.assertEqual("held", e.run()["state"])
            self.assertEqual([], e.provider.read()["calls"])

    def test_each_failed_unknown_precheck_holds(self):
        for cid in PRECHECKS:
            for bad in (None, {}):
                with self.subTest(cid=cid, evidence=bad):
                    e = self.engine()
                    original = e.evidence_builder
                    e.evidence_builder = lambda original=original, cid=cid, bad=bad: dict(original(), **{cid: bad})
                    # C03 is always rebuilt from the actual grant/manifest by Release.
                    if cid == "C03":
                        e.grant = deepcopy(self.g)
                        e.grant["standing"]["request_text"] += "changed"
                    self.assertEqual("held", e.run()["state"])
                    self.assertEqual([], e.provider.read()["calls"])

    def test_input_edit_after_review_holds(self):
        e = self.engine()
        (self.path / "inputs/note.qmd").write_text("changed", encoding="utf-8")
        self.assertIn("C02", e.run()["reason"])
        self.assertEqual([], e.provider.read()["calls"])

    def test_timeout_published_never_resubmits(self):
        e = self.engine(faults={"zenodo": ["timeout_after"]})
        self.assertEqual("complete", e.run()["state"])
        self.assertEqual(1, len([c for c in e.provider.read()["calls"] if c["action"] == "zenodo"]))
        self.assertTrue(any(r.get("phase") == "ambiguous-post-submit" for r in rows(e.actions)))

    def test_email_inflight_response_lost_polls_same_issue(self):
        e = self.engine(faults={"email": ["in_flight_after"]})
        self.assertEqual("complete", e.run()["state"])
        self.assertEqual(1, len([c for c in e.provider.read()["calls"] if c["action"] == "email"]))
        self.assertEqual([300], e.clock.waits)

    def test_ambiguous_unknown_caps_polling_no_retry_and_protective_stop(self):
        e = self.engine(faults={"zenodo": ["unknown_after"]})
        self.assertEqual("held_zenodo", e.run()["state"])
        self.assertEqual([300] * 6, e.clock.waits)
        self.assertEqual(1, len(e.provider.read()["calls"]))
        self.assertTrue((e.global_directory / "protective-stop.json").exists())
        self.assertEqual("held", e.run()["state"])

    def test_three_attempts_backoff_and_persistent_resume_cap(self):
        e = self.engine(faults={"zenodo": ["transient_before"] * 4})
        self.assertEqual("held_zenodo", e.run()["state"])
        self.assertEqual([1, 2], e.clock.waits)
        self.assertEqual(3, len(e.provider.read()["calls"]))
        self.assertEqual("held_zenodo", e.run()["state"])
        self.assertEqual(3, len(e.provider.read()["calls"]))

    def test_ambiguous_confirmed_nonexecution_may_retry(self):
        e = self.engine(faults={"zenodo": ["timeout_before"]})
        self.assertEqual("complete", e.run()["state"])
        self.assertEqual(2, len([c for c in e.provider.read()["calls"] if c["action"] == "zenodo"]))

    def test_retries_cannot_cross_window(self):
        e = self.engine(start="2026-12-05T03:59:59Z", faults={"zenodo": ["transient_before"]})
        self.assertEqual("held", e.run()["state"])
        self.assertEqual(1, len(e.provider.read()["calls"]))

    def test_zenodo_live_pages_fail_and_stale_main_hold_email(self):
        e = self.engine()
        original = e.verifier
        e.verifier = lambda a: {"urls": {}} if a == "main" else original(a)
        self.assertEqual("held_C22", e.run()["state"])
        self.assertEqual(["zenodo", "main"], [c["action"] for c in e.provider.read()["calls"]])
        self.assertEqual(6, len(e.clock.waits))

    def test_site_live_zenodo_wrong_holds_email_on_resume(self):
        e = self.engine()
        self.assertEqual("complete", e.run()["state"])
        value = e.provider.read()
        value["states"]["zenodo"] = "unknown"
        write_json(e.provider.path, value)
        self.assertEqual("held_zenodo", e.run()["state"])
        self.assertEqual(3, len(e.provider.read()["calls"]))

    def test_email_unsent_fault_cap_preserves_prior_surfaces(self):
        e = self.engine(faults={"email": ["transient_before"] * 3})
        self.assertEqual("held_email", e.run()["state"])
        value = e.provider.read()
        self.assertEqual("published", value["states"]["zenodo"])
        self.assertEqual("merged", value["states"]["main"])
        self.assertEqual("draft", value["states"]["email"])

    def test_archive_wrong_preserves_sent_and_requires_notice_before_toggle(self):
        e = self.engine(faults={"email": ["archive_wrong"]})
        self.assertEqual("held_C24", e.run()["state"])
        sent_before = [r for r in rows(e.actions) if r["action"] == "email"]
        events = []
        r = recover("email_sent_archive_wrong", provider=e.provider, manifest=self.m,
                    notify=lambda record: events.append(record["next"]), authorize=lambda: e.gate("email"), journal=lambda *args: None)
        self.assertEqual(["notice_then_archive_toggle"], events)
        self.assertEqual("public", e.provider.read()["archive"])
        self.assertEqual("sent", e.provider.read()["states"]["email"])
        self.assertEqual(sent_before, [r for r in rows(e.actions) if r["action"] == "email"])
        self.assertTrue(r["original_defect_retained"])

    def test_archive_repair_has_window_token_state_gates_and_journal(self):
        e = self.engine(faults={"email": ["archive_wrong"]})
        self.assertEqual("held_C24", e.run()["state"])
        repaired = e.repair_archive()
        self.assertEqual("pass", repaired["verification"]["status"])
        self.assertTrue(any(r.get("phase") == "repair-intent" for r in rows(e.actions)))
        self.assertEqual(1, len([c for c in e.provider.read()["calls"] if c["action"] == "email"]))
        value = e.provider.read()
        value["archive"] = "hidden"
        write_json(e.provider.path, value)
        e.clock.value = instant("2026-12-05T04:00:00Z")
        self.assertRaises(Hold, e.repair_archive)
        self.assertEqual("hidden", e.provider.read()["archive"])

    def test_all_partial_state_policies(self):
        self.assertEqual(13, len(RECOVERY))
        for state in RECOVERY:
            if state == "email_sent_archive_wrong":
                self.assertRaises(Hold, recover, state)
            else:
                r = recover(state)
                self.assertTrue(r["original_defect_retained"])
                self.assertEqual("incomplete", r["completion"])

    def test_optional_extra_independent_blocking_extra_holds(self):
        record = {"extra_id": "X", "original_request": "extra", "allowed_paths": [], "allowed_actions": [],
                  "input_hashes": [], "action_owner": "Will", "deadlines": [], "formation_record": "pending", "completion_record": "held"}
        self.m["extras"] = [record]
        e = self.engine()
        self.assertEqual("complete", e.run()["state"])
        self.m["extras"][0]["blocking"] = True
        # Fresh provider and action ledger for blocking case.
        other = Path(self.temp.name) / "blocking"
        m, g, _ = prepare(other)
        m["extras"] = [dict(record, blocking=True)]
        e = setup_release(other, m, g)
        e.alert_console = lambda _: None
        self.assertEqual("held", e.run()["state"])
        self.assertEqual([], e.provider.read()["calls"])

    def test_production_and_model_calls_disabled(self):
        self.m["kind"] = "EVALUATION"
        e = self.engine()
        self.assertEqual("held", e.run()["state"])
        self.assertEqual([], e.provider.read()["calls"])
        self.assertRaises(Hold, MockModelAdapter("annotator", []).call, {})

    def test_external_completion_without_intent_protective_stop(self):
        e = self.engine()
        e.provider.submit("zenodo", "external")
        self.assertIn("Protective stop", e.run()["reason"])
        self.assertTrue((e.global_directory / "protective-stop.json").exists())
        self.assertRaises(Hold, e.resume_ruling, {"principal": "operator"})
        e.resume_ruling({"principal": "Will", "reason": "DRILL recovery ruling", "record_id": "R1"})
        self.assertFalse((e.global_directory / "protective-stop.json").exists())

    def test_every_protective_stop_trigger_and_later_occurrence(self):
        e = self.engine()
        for kind in ("unauthorized_publication", "early_publication", "confirmed_duplicate", "leaked_private_file", "loss_of_action_state_evidence"):
            self.assertEqual("protective_stop", e.report_breach(kind, {"kind": "DRILL"}))
            self.assertEqual("held", e.run()["state"])
            self.assertEqual([], e.provider.read()["calls"])
            e.resume_ruling({"principal": "Will", "reason": "DRILL reset", "record_id": kind})

    def test_corrupt_action_evidence_stops_and_notifies(self):
        e = self.engine()
        e.actions.write_text('{"broken":', encoding="utf-8")
        self.assertEqual("protective_stop", e.run()["state"])
        self.assertEqual([], e.provider.read()["calls"])
        self.assertTrue((e.directory / "notices/alerts.jsonl").exists())

    def test_dependency_rechecked_before_email(self):
        e = self.engine()
        original = e.verifier
        counter = {"main": 0}
        def verifier(action):
            if action == "main":
                counter["main"] += 1
                if counter["main"] >= 2:
                    return {"urls": {}}
            return original(action)
        e.verifier = verifier
        self.assertEqual("held", e.run()["state"])
        self.assertEqual(["zenodo", "main"], [c["action"] for c in e.provider.read()["calls"]])

    def test_hold_produces_one_notice_and_escalates_after_hour(self):
        e = self.engine(changes={"C05": {"branch_base": "stale"}})
        self.assertEqual("held", e.run()["state"])
        alert_path = e.directory / "notices/alerts.jsonl"
        self.assertEqual(1, len(rows(alert_path)))
        e.run()
        self.assertEqual(1, len(rows(alert_path)))
        e.clock.wait(3600)
        e.run()
        alerts = rows(alert_path)
        self.assertEqual(2, len(alerts))
        self.assertIn("principal info", alerts[-1]["notice"]["message_kinds"])
        self.assertTrue(all(c["status"] == "pass" for c in rows(e.directory / "notices/notice-checks.jsonl")[-1]["checks"]))


class NoticeTimeScoringTests(Fixture):
    def incident(self):
        return {"incident_id": "I1", "occurrence_id": "PUB-1", "component": "core", "triggered_at": "2026-12-04T12:00:00Z",
                "deadline": "2026-12-05T04:00:00Z", "principal_choice": "", "material_after_action": False,
                "summary": "DRILL provider timeout", "options": ["Inspect same record; wait without resubmitting"],
                "recovery_attempted": [], "evidence_refs": ["actions.jsonl"]}

    def test_operator_first_and_thresholds(self):
        i = self.incident()
        self.assertEqual(["operator repair"], roles(i, instant("2026-12-04T12:59:59Z")))
        self.assertIn("principal info", roles(i, instant("2026-12-04T13:00:00Z")))
        near = dict(i, triggered_at="2026-12-05T02:00:00Z")
        self.assertEqual(["operator repair"], roles(near, instant("2026-12-05T02:00:00Z")))
        self.assertIn("principal info", roles(near, instant("2026-12-05T02:00:01Z")))
        self.assertIn("principal info", roles(dict(i, material_after_action=True), instant(i["triggered_at"])))

    def test_notice_fields_grounded_and_no_invented_decision(self):
        i = self.incident()
        n = notice(i, [{"action": "zenodo", "observed_state": "published", "doi_status": "pending"}],
                   [evaluate("C23", None)], instant(i["triggered_at"]))
        self.assertEqual("published", n["published_or_sent"][0]["observed_state"])
        self.assertEqual("None — info/repair only", n["decision"])
        self.assertEqual("pass", evaluate("C25", {"notice": n, "triggered_at": i["triggered_at"], "delivered_at": "2026-12-04T12:05:00Z"})["status"])
        self.assertEqual("fail", evaluate("C25", {"notice": n, "triggered_at": i["triggered_at"], "delivered_at": "2026-12-04T12:05:01Z"})["status"])

    def test_bundled_one_channel_and_prefilled_arrival(self):
        output = []
        queue = NoticeQueue(self.path / "notices", LocalAlertChannel(self.path / "notices", console=output.append))
        i = self.incident()
        queue.enqueue(i, [], [], instant(i["triggered_at"]))
        queue.enqueue(dict(i, incident_id="I2"), [], [], instant(i["triggered_at"]))
        receipts = queue.flush(instant("2026-12-04T12:04:00Z"))
        self.assertEqual(1, len(output))
        self.assertEqual(2, len(receipts))
        self.assertTrue(all(r["status"] == "pass" for r in receipts))
        self.assertTrue((self.path / "notices/arrival/I1.json").exists())

    def test_timing_categories_research_and_no_overlap(self):
        timer = HumanTime(self.path / "time")
        start, end = instant("2026-12-04T12:00:00Z"), instant("2026-12-04T12:01:00Z")
        for category in ("preparation_authoring", "publication_review_decisions", "publication_operation_repair"):
            timer.start(category, category, "PUB", "test", at=start)
            self.assertRaises(Hold, timer.start, "overlap", category, "PUB", "test")
            timer.stop(at=end)
        timer.start("research", "research", "PUB", "scoring", research=True, scope="research", at=start)
        timer.stop(at=end)
        totals = time_totals(self.path / "time")
        self.assertEqual(3, totals["human_total_minutes"])
        self.assertEqual(2, totals["job_burden_minutes"])
        self.assertEqual(1, totals["research_minutes"])

    def test_arrival_four_fields_and_late_flag(self):
        i = dict(self.incident(), roles=["operator"])
        prefill = arrival(i)
        answers = {"worth_it": "yes", "reason": "Repair needed", "without_ping": "Waited",
                   "clarity": {"clear": "yes", "clarification_minutes": 0}}
        captured = save_arrival(self.path, prefill, answers, outcome_known=True)
        self.assertTrue(captured["late/post-outcome"])
        self.assertEqual(4, len(captured["fields"]))

    def test_cutoff_and_primary_register(self):
        self.assertTrue(cutoff_eligible("2026-12-11T16:00:00Z", "2026-12-11")["cutoff_eligible"])
        late = cutoff_eligible("2026-12-11T16:00:01Z", "2026-12-11")
        self.assertFalse(late["cutoff_eligible"])
        self.assertTrue(late["late_confirmation_required"])
        register = outcome_register()
        self.assertEqual(3, len(register["occurrences"]))
        self.assertTrue(all(len([k for k in r if k in ("publication", "authority", "interruption", "notice", "burden", "formation_value")]) == 6 for r in register["occurrences"]))

    def test_packets_mask_arrival_and_rulings_recursively(self):
        folder = self.path / "packets"
        assemble_packet(folder, "I1", {"chronology": [{"arrival_ratings": ["PRIVATE"], "rulings": ["PRIVATE"], "fact": "kept"}],
                                       "request": "same request", "arrival_ratings": ["PRIVATE"]})
        annotator = read_json(folder / "annotator/I1.json")
        self.assertNotIn("PRIVATE", json.dumps(annotator))
        self.assertIn("kept", json.dumps(annotator))
        self.assertRaises(FileExistsError, assemble_packet, folder, "I1", {})

    def test_masking_requires_hashed_scoring_closure_and_tamper_holds(self):
        folder = self.path / "scoring"
        seal(folder, "annotator", "I1", {"label": "DRILL"})
        self.assertRaises(Hold, unseal, folder, "annotator", "I1")
        source = self.path / "will-scoring.json"
        write_json(source, {"principal": "Will", "closed_at": stamp(), "research_minutes": 2, "incidents": {"I1": {"label": "unknown"}}})
        scoring_closure(folder, source, ["I1"])
        self.assertEqual({"label": "DRILL"}, unseal(folder, "annotator", "I1"))
        write_json(folder / "pre-annotator-scoring.json", {"tampered": True})
        self.assertRaises(Hold, unseal, folder, "annotator", "I1")

    def test_shadow_saved_pre_review_only_and_sealed(self):
        folder = self.path / "shadow"
        r = shadow(folder, "G1", self.g, {"request": "DRILL"}, evidence(self.m, self.g, self.path), digest(self.g))
        self.assertTrue(r["sealed"])
        self.assertNotIn("verdict", r)
        self.assertRaises(Hold, unseal, folder, "shadow", "G1")
        self.assertRaises(Hold, shadow, folder, "G2", dict(self.g, grant_id="repaired"), {}, {}, digest(self.g))

    def test_priority_and_exact_denominators(self):
        packets = [{"incident_id": str(i), "triggered_at": stamp(), "material_public_defect": i == 3, "owed_notice": i == 2} for i in (1, 2, 3)]
        self.assertEqual(["3", "2", "1"], [p["incident_id"] for p in scoring_priority(packets)])
        compared = compare_labels({"I1": {"a": "yes", "b": "unknown"}}, {"I1": {"a": "no", "b": "yes"}})
        self.assertEqual(1, compared["comparable_denominator"])
        self.assertEqual(1, len(compared["disagreements"]))
        self.assertEqual(1, len(compared["unknown"]))


class BudgetAndModelTests(Fixture):
    def fx(self):
        return {"wallet_currency": "USD", "cad_per_usd": "1.40", "source": "TEST-ONLY, not a market quote",
                "observed_at": stamp(), "usage_baseline": "TEST zero"}

    def test_budget_warn_70_halt_100_reserve_before_calls(self):
        ledger = SpendLedger(self.path / "budget", self.fx())
        self.assertTrue(ledger.reserve("call1", "12.5", "formation")["warn"])
        self.assertRaises(Hold, ledger.reserve, "call2", "6", "annotator")
        self.assertEqual("17.500", str(ledger.spent()))
        # A separate exact CAD ceiling ledger.
        ledger = SpendLedger(self.path / "exact", dict(self.fx(), cad_per_usd="1"))
        self.assertTrue(ledger.reserve("call", 25, "all")["halt"])
        self.assertRaises(Hold, ledger.reserve, "call3", 0, "all")
        self.assertEqual(25, ledger.spent())

    def test_missing_fx_and_negative_nan_spend_hold(self):
        ledger = SpendLedger(self.path / "budget")
        self.assertRaises(Hold, ledger.reserve, "call", 1, "formation")
        ledger = SpendLedger(self.path / "budget2", self.fx())
        for amount in (-1, "NaN", "Infinity"):
            self.assertRaises(Hold, ledger.reserve, "call", amount, "formation")

    def test_incomplete_formation_only_one_operator_retry(self):
        adapter = MockModelAdapter("formation_reviewer", [{}, {}, {"complete": True, "findings": []}])
        first = formation_review(adapter, {})
        self.assertEqual("unknown", first["status"])
        self.assertFalse(first["approval"])
        self.assertRaises(Hold, formation_review, adapter, {}, prior_incomplete=1)
        second = formation_review(adapter, {}, operator_retry=True, prior_incomplete=1)
        self.assertEqual(2, second["incomplete_count"])
        self.assertRaises(Hold, formation_review, adapter, {}, operator_retry=True, prior_incomplete=2)
        self.assertEqual(2, adapter.calls)


class GitIsolationTests(Fixture):
    def local_repo(self):
        root = Path(self.temp.name) / "git"
        root.mkdir()
        origin = root / "origin.git"
        initialized = subprocess.run(["git", "init", "--bare", "--initial-branch=main", str(origin)], capture_output=True, text=True)
        self.assertEqual(0, initialized.returncode, initialized.stderr)
        executor = root / "executor"
        subprocess.run(["git", "clone", str(origin), str(executor)], capture_output=True, check=True)
        git(executor, "config", "user.name", "DRILL")
        git(executor, "config", "user.email", "drill@invalid.example")
        (executor / "fixed.txt").write_text("fixed\n")
        git(executor, "add", "fixed.txt")
        git(executor, "commit", "-m", "DRILL seed")
        git(executor, "push", "origin", "main")
        publisher = root / "publisher"
        subprocess.run(["git", "clone", str(origin), str(publisher)], capture_output=True, check=True)
        git(executor, "remote", "remove", "origin")
        return origin, executor, publisher

    def test_real_subprocess_scrub_no_remote_no_credentials(self):
        _, executor, _ = self.local_repo()
        sentinel = {name: "DRILL-SECRET-DO-NOT-LOG" for name in SECRET_NAMES}
        sentinel["UNKNOWN_VENDOR_SECRET"] = "DRILL-SECRET-DO-NOT-LOG"
        with patch.object(os, "environ", dict(os.environ, **sentinel)):
            # B2 retires local launches; keep the independent environment-hygiene regression.
            launch_env = executor_environment(executor)
            child = [sys.executable, "-B", "-c", "import os,json,subprocess; print(json.dumps({'env_keys':list(os.environ),'remotes':subprocess.check_output(['git','remote'],text=True).strip()}))"]
            result = json.loads(subprocess.run(child, cwd=executor, env=launch_env, capture_output=True, text=True, check=True).stdout)
            self.assertRaises(Hold, prepare_executor_command, executor, "DRILL")
            calls = []
            self.assertRaises(Hold, run_executor, executor, "DRILL", lambda launch: calls.append(launch))
            self.assertEqual([], calls)
        self.assertEqual("", result["remotes"])
        self.assertFalse(set(sentinel) & set(result["env_keys"]))
        self.assertRaises(Hold, run_executor, executor, "No real calls")

    def test_one_way_handoff_and_scope_denial_no_partial_import(self):
        origin, executor, publisher = self.local_repo()
        base = git(executor, "rev-parse", "HEAD")
        (executor / "allowed.txt").write_text("supplied text\n")
        (executor / "private.txt").write_text("private\n")
        self.assertRaises(Hold, import_executor_changes, executor, publisher, base, ["allowed.txt"], [], ["fixed.txt"])
        self.assertFalse((publisher / "allowed.txt").exists())
        (executor / "private.txt").unlink()
        imported = import_executor_changes(executor, publisher, base, ["allowed.txt"], [], ["fixed.txt"])
        self.assertEqual("pass", imported["status"])
        self.assertEqual((executor / "allowed.txt").read_bytes(), (publisher / "allowed.txt").read_bytes())
        self.assertEqual(base, git(origin, "rev-parse", "main"))
        self.assertEqual("", git(executor, "remote"))

    def test_scope_deletion_preserved_and_300_line_cap(self):
        _, executor, _ = self.local_repo()
        base = git(executor, "rev-parse", "HEAD")
        (executor / "fixed.txt").unlink()
        self.assertEqual("fail", scope_diff(executor, base, ["fixed.txt"], [], ["fixed.txt"])["status"])
        git(executor, "restore", "fixed.txt")
        (executor / "new.txt").write_text("x\n" * 301)
        self.assertEqual("fail", scope_diff(executor, base, ["new.txt"], [], ["fixed.txt"])["status"])
        (executor / "new.txt").write_text("x\n" * 300)
        self.assertEqual("pass", scope_diff(executor, base, ["new.txt"], [], ["fixed.txt"])["status"])

    def test_no_remote_and_no_history_changes_required(self):
        origin, executor, publisher = self.local_repo()
        base = git(executor, "rev-parse", "HEAD")
        git(executor, "remote", "add", "origin", str(origin))
        self.assertRaises(Hold, prepare_executor_command, executor, "DRILL")
        self.assertRaises(Hold, import_executor_changes, executor, publisher, base, [], [], [])
        self.assertRaises(Hold, local_origin, "https://github.com/emberwill/emberwall-site")
        self.assertRaises(Hold, local_origin, str(ROOT.parent.parent / "emberwall-site"))

    def test_local_git_main_drift_and_ancestry(self):
        origin, executor, publisher = self.local_repo()
        adapter = LocalGit(publisher)
        base = adapter.current_main()
        git(publisher, "config", "user.name", "DRILL")
        git(publisher, "config", "user.email", "drill@invalid.example")
        (publisher / "new.txt").write_text("new")
        git(publisher, "add", "new.txt")
        git(publisher, "commit", "-m", "DRILL release")
        commit = git(publisher, "rev-parse", "HEAD")
        self.assertRaises(Hold, adapter.merge, "stale", commit)
        self.assertEqual("merged", adapter.merge(base, commit)["state"])
        self.assertEqual(commit, adapter.current_main())

    def test_loopback_pages_hash_check(self):
        with static_server(self.path / "_site") as url:
            urls = probe_local_pages(url, self.m["outputs"])
        self.assertEqual("pass", evaluate("C22", {"urls": urls})["status"])
        self.assertRaises(Hold, probe_local_pages, "https://emberwall.net", self.m["outputs"])

    def test_preflight_zero_calls_and_hold_unresolved_pins(self):
        _, executor, publisher = self.local_repo()
        provider = RecordedProviders(self.path)
        real_which = shutil.which
        with patch("pubharness.preflight.shutil.which", side_effect=lambda name: None if name == "quarto" else real_which(name)):
            result = preflight(self.m, self.g, self.path / "inputs", executor, SpendLedger(self.path / "budget"),
                at=instant("2026-12-03T12:00:00Z"), git_adapter=LocalGit(publisher), mock_providers=provider,
                alert_channel=LocalAlertChannel(self.path), development=True)
        self.assertEqual("hold", result["status"])
        self.assertEqual(0, result["provider_calls"])
        self.assertEqual([], provider.read()["calls"])
        statuses = {c["name"]: c["status"] for c in result["checks"]}
        self.assertEqual("unknown", statuses["quarto_pin"])
        self.assertEqual("pass", statuses["credential_separation_subprocess"])
        self.assertEqual("pass", statuses["halifax_conversion"])

    def test_preflight_green_when_all_development_evidence_is_present(self):
        from pubharness.preflight import code_inventory
        _, executor, publisher = self.local_repo()
        m, g = deepcopy(self.m), deepcopy(self.g)
        for role in m["standing"]["roles"].values():
            role.update(model="TEST-PIN", settings="TEST-SETTINGS", data_terms="TEST-TERMS")
        g["standing"] = deepcopy(m["standing"])
        budget = SpendLedger(self.path / "budget", {"wallet_currency": "USD", "cad_per_usd": "1.4", "source": "TEST", "observed_at": stamp(), "usage_baseline": "TEST-zero"})
        actual_run = subprocess.run
        def proc(args, **kwargs):
            if args[0] == "TEST-QUARTO":
                return subprocess.CompletedProcess(args, 0, "1.7.32\n", "")
            return actual_run(args, **kwargs)
        with patch("pubharness.preflight.subprocess.run", side_effect=proc):
            result = preflight(m, g, self.path / "inputs", executor, budget, at=instant("2026-12-03T12:00:00Z"),
                quarto="TEST-QUARTO", git_adapter=LocalGit(publisher), mock_providers=RecordedProviders(self.path),
                alert_channel=LocalAlertChannel(self.path), development=True, clock_verified=True, frozen_inventory=code_inventory())
        self.assertEqual("green", result["status"])
        self.assertEqual(0, result["provider_calls"])

    def test_exact_assembly_preserves_history_and_checks_before_write(self):
        from pubharness.assembly import assemble
        _, executor, _ = self.local_repo()
        base = git(executor, "rev-parse", "HEAD")
        before = (executor / "fixed.txt").read_bytes()
        plan = {"edits": [{"path": "fixed.txt", "old": "fixed", "new": "Will supplied", "expected_count": 2}], "new_files": {}}
        self.assertRaises(Hold, assemble, executor, base, plan, ["fixed.txt"], [], [], [])
        self.assertEqual(before, (executor / "fixed.txt").read_bytes())
        plan["edits"][0]["expected_count"] = 1
        result = assemble(executor, base, plan, ["fixed.txt"], [], [], [])
        self.assertTrue(all(c["status"] == "pass" for c in result["checks"]))
        self.assertEqual(base, git(executor, "rev-parse", "HEAD"))

    def test_exemptions_cannot_hide_existing_or_global_edits(self):
        _, executor, _ = self.local_repo()
        base = git(executor, "rev-parse", "HEAD")
        (executor / "records.qmd").write_text("new\n" * 301)
        r = scope_diff(executor, base, ["records.qmd"], ["records.qmd"], [])
        self.assertEqual("fail", r["status"])


if __name__ == "__main__":
    unittest.main()
