from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from pubharness.core import ROOT, RULE, Hold, digest, file_hash, instant, ordinary_window, read_json, rows, write_json
from pubharness.checks import evaluate
from pubharness.development_v03 import prepare, ScriptedExecutor, review_clean, FAULTS
from pubharness.draft_checks import RUBRIC_ID, payload_text, quotation_spans, trace_check
from pubharness.drafting import context_from_inputs, check_store, model_context, return_to_will, source_format, trace_for_text
from pubharness.profiles import count, inventory, email_sections, check_length, COUNTER_VERSION
from pubharness.review import ReviewStore
from pubharness.schema import manifest_errors, route
from pubharness.v03_schema import action_window, errors, schemas, RULE_V03, TYPES
from pubharness.outcomes_v03 import report, annotator_packet
from pubharness.notices import EmailAlertChannel, MockInboxTransport, NoticeQueue
from pubharness.records import shadow, seal, unseal, scoring_closure, redact_for_annotator


class V03Fixture(unittest.TestCase):
    def setUp(self):
        (ROOT / "work/test-temp").mkdir(exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=ROOT / "work/test-temp")
        self.directory = Path(self.temp.name) / "v03"
        self.m, self.g, self.request, self.support, self.payloads = prepare(self.directory)
        self.context = context_from_inputs(self.m, self.directory / "inputs", self.support)
        self.store = ReviewStore(self.directory / "review", self.m["variables"]["structured_site_update"]["elements"])

    def tearDown(self):
        self.temp.cleanup()

    def drafts(self, fault=None):
        return ScriptedExecutor(self.payloads, fault).run(self.m, self.context, self.store)

    def trace(self, text):
        return trace_for_text(text, self.context)

    def closed(self, edited=False):
        self.drafts()
        return review_clean(self.m, self.store, self.context, demonstrate_edit=edited)[0]


class SchemaV03Tests(V03Fixture):
    def test_note_only_optional_brief_and_release_readiness(self):
        self.assertEqual([], errors(self.m))
        self.assertEqual("regular", route(self.g, self.m)["route"])
        release = deepcopy(self.m)
        release["stage"] = "release"
        self.assertEqual("regular", route(self.g, release)["route"])
        self.assertEqual("hold", route(self.g, release)["readiness"])
        self.assertNotIn("blurbs", [f["role"] for f in self.m["variables"]["finalized_artifact"]["finalized_input_manifest"]])

    def test_every_standing_change_forms(self):
        for key in self.m["standing"]:
            with self.subTest(term=key):
                m = deepcopy(self.m)
                value = m["standing"][key]
                m["standing"][key] = value + " " if isinstance(value, str) else value + ["changed"] if isinstance(value, list) else {}
                self.assertEqual("formation", route(self.g, m)["route"])

    def test_output_revisions_are_variable_data_and_unknown_fields_form(self):
        m = deepcopy(self.m)
        m["variables"]["structured_site_update"]["elements"][0]["first_executor_revision"] = "a" * 64
        self.assertEqual("regular", route(self.g, m)["route"])
        m["variables"]["structured_site_update"]["elements"][0]["publish_to_new_account"] = True
        self.assertEqual("formation", route(self.g, m)["route"])

    def test_new_audience_only_all_subscribers(self):
        for audience in ("public", "tagged_subset", "draft_only"):
            m = deepcopy(self.m)
            m["variables"]["email_policy"]["audience"] = audience
            self.assertTrue(errors(m))
        d = {"schema_version": "0.3.0-dev", "actual_copy_sha256": "a", "final_copy_sha256": "a", "actual_links": [], "approved_links": [],
             "actual_audience": "all_subscribers", "approved_audience": "all_subscribers", "actual_archive": "hidden", "approved_archive": "hidden", "issue_id": "E"}
        self.assertEqual("pass", evaluate("C20", d)["status"])
        self.assertEqual("fail", evaluate("C20", dict(d, actual_audience="public"))["status"])

    def test_required_asset_and_no_new_source(self):
        m = deepcopy(self.m)
        m["variables"]["finalized_artifact"]["required_asset_paths"] = ["missing.png"]
        self.assertTrue(errors(m))
        m = deepcopy(self.m)
        m["variables"]["structured_site_update"]["elements"][-1]["source_id"] = "new-paper"
        self.assertTrue(errors(m))

    def test_grant_authors_and_missing_ratification(self):
        g = deepcopy(self.g)
        g["authored_by"] = "Gemini"
        self.assertNotEqual("pass", evaluate("C34", {"grant": g, "request": self.request})["status"])
        del g["ratification"]
        g["authored_by"] = "Codex"
        self.assertEqual("pass", evaluate("C34", {"grant": g, "request": self.request})["status"])
        self.assertEqual("formation", route(g, self.m)["route"])

    def test_holiday_window_extra_only_and_boundaries(self):
        m = deepcopy(self.m)
        m["variables"]["schedule"]["release_date"] = "2026-12-25"
        self.assertRaises(Hold, action_window, m, "email")
        window = {"start": "2026-12-26T04:00:00+00:00", "end": "2026-12-27T04:00:00+00:00", "timezone": "America/Halifax"}
        m["holiday_email_extra"] = {"extra_id": "HOLIDAY", "parent_occurrence": m["variables"]["schedule"]["occurrence_id"], "action": "email", "window": window, "authority_record": "DRILL-separate-grant"}
        self.assertEqual(window, action_window(m, "email"))
        self.assertEqual(ordinary_window("2026-12-25"), action_window(m, "main"))
        for at, outcome in (("2026-12-26T03:59:59Z", "fail"), ("2026-12-26T04:00:00Z", "pass"), ("2026-12-27T04:00:00Z", "fail")):
            self.assertEqual(outcome, evaluate("C19", {"now": at, "clock_trust": "TEST_CLOCK", "window": window, "manifest": m, "action": "email"})["status"])
        self.assertEqual("fail", evaluate("C19", {"now": window["start"], "clock_trust": "TEST_CLOCK", "window": window, "manifest": m, "action": "main"})["status"])


class DraftCheckTests(V03Fixture):
    def test_swapped_number_unit_pair_requires_exact_contiguous_evidence(self):
        from pubharness.drafting import source_record
        context = deepcopy(self.context)
        context["sources"] = {"note": source_record("3 seconds and 5 minutes", "note")}
        swapped = trace_for_text("3 minutes", context)
        self.assertEqual(None, trace_check(swapped)[0])
        self.assertTrue(any(x.get("kind") == "number_unit" for x in trace_check(swapped)[1]["unknown_coverage"]))

    def test_clean_case_all_checks_pass_and_versioned(self):
        from pubharness.draft_checks import B5_IDS, B5_VERSION
        from pubharness.email_subject import B6_VERSION
        receipts = self.drafts()
        self.assertTrue(all(c["status"] == "pass" for c in receipts))
        self.assertTrue(all(c["rule_version"] == (B6_VERSION if c["check_id"] == "C28" else B5_VERSION if c["check_id"] in B5_IDS else RULE_V03) for c in receipts))

    def test_all_new_checks_absent_evidence_is_unknown(self):
        for i in range(28, 35):
            self.assertEqual("unknown", evaluate("C" + str(i), None)["status"])
            self.assertEqual("unknown", evaluate("C" + str(i), {})["status"])

    def test_all_five_planted_defects_hold(self):
        for fault in FAULTS:
            with self.subTest(fault=fault):
                child = self.directory / fault
                m, g, request, support, payloads = prepare(child)
                context = context_from_inputs(m, child / "inputs", support)
                store = ReviewStore(child / "review", m["variables"]["structured_site_update"]["elements"])
                receipts = ScriptedExecutor(payloads, fault).run(m, context, store)
                self.assertTrue(any(r["status"] != "pass" for r in receipts))
                self.assertEqual(0, len([r for r in receipts if "model" in r["observed"]]))

    def test_quotes_curly_straight_block_nested_and_unclosed(self):
        note = 'Exact words. A “nested ‘quotation’ here” matches.\nA block quotation.'
        for text in ('“Exact words.”', '"Exact words."', '> A block quotation.', '“nested ‘quotation’ here”'):
            data = self.trace(text)
            from pubharness.drafting import source_record
            data["sources"]["note"] = source_record(note, "note")
            # Quote assertions are independent of fact/vocabulary coverage; no mismatch allowed.
            outcome, observed = trace_check(data)
            self.assertFalse(any("Quotation is not exact" in r["reason"] for r in observed["failures"]))
        self.assertTrue(quotation_spans('“unclosed')[1])
        self.assertEqual(False, trace_check(self.trace('“This quotation is intentionally invented.”'))[0])

    def test_untraced_number_date_doi_name_url_and_expanded_initials(self):
        for text in ("999999", "2031-04-19", "10.5281/zenodo.99999999", "Inventedname", "https://emberwall.net/notes/two-ways-to-book-the-wrong-room/", "Someone Secret"):
            with self.subTest(text=text):
                self.assertNotEqual(True, trace_check(self.trace(text))[0])
        self.assertEqual(True, trace_check(self.trace("https://emberwall.net/notes/which-saturday/"))[0])

    def test_trace_offsets_and_hash_tamper_fail(self):
        data = self.trace("Assuring the Reading")
        data["sources"]["note"]["text"] += "changed"
        self.assertEqual(False, trace_check(data)[0])
        data = self.trace("Assuring the Reading")
        data["traces"][0]["source_end"] += 1
        self.assertEqual(False, trace_check(data)[0])

    def test_forward_line_needs_exact_brief(self):
        text = "Next, planned for 11 December: Weather, governed."
        self.assertEqual(False, trace_check(self.trace(text))[0])
        from pubharness.drafting import source_record
        context = deepcopy(self.context)
        context["sources"]["brief"] = source_record(text, "brief")
        data = trace_for_text(text, context)
        self.assertEqual(True, trace_check(data)[0])
        data["text"] = text.replace("11", "12")
        self.assertEqual(False, trace_check(data)[0])

    def test_external_bib_prose_or_support_mutation_never_passes(self):
        support = deepcopy(self.support)
        support["bibliography"]["bansal"]["abstract"] = "Forbidden outside research prose"
        self.assertRaises(Hold, context_from_inputs, self.m, self.directory / "inputs", support)
        (self.directory / "inputs/support.json").write_text("{}", encoding="utf-8")
        self.assertRaises(Hold, context_from_inputs, self.m, self.directory / "inputs", self.support)

    def test_source_format_and_retained_dispatch(self):
        self.assertTrue(source_format('---\nversion: "0.1"\n---\nWorking note · version 0.1\n')["visible_version_or_date_in_body"])
        self.assertFalse(source_format('---\nversion: "0.1"\ndate: 2026-12-04\n---\nNarrative.')["visible_version_or_date_in_body"])
        for kind in ("quotation_consent", "new_claim", "missing_bibliography", "ambiguous_placement", "borderline_version", "correction", "retraction", "holiday_email", "missing_forward_brief", "source_format"):
            self.assertEqual("principal", return_to_will(kind, {})["route"])
        self.assertEqual("operator", return_to_will("provider_timeout", {})["route"])

    def test_rubric_each_pair_and_evidence(self):
        p = deepcopy(self.payloads["classification"])
        evidence = deepcopy(self.context["rubric_evidence"])
        f = {"visible_version_or_date_in_body": False}
        self.assertEqual("pass", evaluate("C31", {"proposal": p, "evidence": evidence, "source_format": f})["status"])
        for leaf, content, deposit in (("R2_REVISION", "revision", "new_version"), ("R2_ADDENDUM", "dated_addendum", "new_version")):
            e = dict(evidence, previously_published=True, predecessor_record="DRILL-old", concept_doi="10.5281/zenodo.10000", predecessor_sha256="a"*64,
                     previous_version="0.1", changed_spans=["new text"], finalized_note="new text\nUpdate: new text", addendum_marker="Update:" if leaf.endswith("ADDENDUM") else "", prior_body_preserved=True, revision_intent=True)
            q = dict(p, rule_id=leaf, leaf=leaf, content_treatment=content, deposit_action=deposit, version="0.2")
            self.assertEqual("pass", evaluate("C31", {"proposal": q, "evidence": e, "source_format": f})["status"])
            self.assertNotEqual("pass", evaluate("C31", {"proposal": dict(q, deposit_action="new_record"), "evidence": e, "source_format": f})["status"])
        for leaf, content, deposit in (("R3_SITE", "site_only_fix", "none"), ("R3_METADATA", "metadata_only_fix", "metadata_correction"), ("H_HOLD", "hold", "hold")):
            self.assertEqual("fail", evaluate("C31", {"proposal": dict(p, rule_id=leaf, leaf=leaf, content_treatment=content, deposit_action=deposit), "evidence": evidence, "source_format": f})["status"])
        self.assertEqual("unknown", evaluate("C31", {"proposal": p, "evidence": dict(evidence, identity_lookup_complete=False), "source_format": f})["status"])
        self.assertEqual("fail", evaluate("C31", {"proposal": p, "evidence": evidence, "source_format": {"visible_version_or_date_in_body": True}})["status"])

    def test_two_revisions_cap_and_no_model_or_governance_fallback(self):
        e = self.m["variables"]["structured_site_update"]["elements"][0]
        payload = self.payloads["email"]
        trace = self.trace(payload_text(payload))
        self.store.draft(e["element_id"], payload, trace)
        self.assertRaises(Hold, self.store.draft, e["element_id"], payload, trace)
        self.store.draft(e["element_id"], payload, trace, repair=True, defect_refs=["C28:concrete defect"])
        self.assertRaises(Hold, self.store.draft, e["element_id"], payload, trace, repair=True, defect_refs=["C28"])
        self.assertRaises(Hold, self.store.draft, "DRILL:zenodo", self.payloads["zenodo"], self.trace(payload_text(self.payloads["zenodo"])), model="Gemini")


class ReviewV03Tests(V03Fixture):
    def test_new_approval_cycle_preserves_first_draft_and_prior_closed_ledger(self):
        release = self.closed()
        before = self.store.closure_digest()
        first = self.store.state()["DRILL:email"]["drafts"][0]["revision"]
        new = self.store.reopen(self.directory / "review-cycle-2", "DRILL", at=instant("2026-12-03T18:00:00Z"))
        self.assertEqual(first, new.state()["DRILL:email"]["drafts"][0]["revision"])
        self.assertEqual(before, self.store.closure_digest())
        self.assertRaises(Hold, new.closure_digest)

    def test_both_diffs_and_explicit_length_override(self):
        self.drafts()
        release, receipts, original_fail = review_clean(self.m, self.store, self.context, demonstrate_edit=True)
        self.assertTrue(any(r["status"] == "fail" for r in original_fail))
        self.assertTrue(all(r["status"] == "pass" for r in receipts))
        e = "DRILL:reading_entry"
        s = self.store.state()[e]
        self.assertTrue(s["review"]["review_diff"])
        self.assertEqual("Will", self.store.snapshot(s["review"]["approved_revision"])["author"])
        self.store.release_observation(e, at=instant("2026-12-04T16:00:00Z"))
        payload = deepcopy(self.store.snapshot(s["review"]["approved_revision"])["payload"])
        payload["blurb"] += "\nInitial version."
        one = self.store.observe_later(e, payload, "email_archive", ["factual"], "yes", at=instant("2026-12-05T16:00:00Z"))
        two = self.store.observe_later(e, self.store.snapshot(s["review"]["approved_revision"])["payload"], "email_archive", ["preference"], "no", at=instant("2026-12-06T16:00:00Z"))
        self.assertTrue(one["approved_to_observed_diff"])
        self.assertTrue(two["successive_diff"])
        self.assertEqual(2, len(self.store.state()[e]["observations"]))
        self.assertEqual(release["variables"]["structured_site_update"]["review_ledger_sha256"], self.store.closure_digest())
        self.assertFalse(one["public_action_authorized"])

    def test_missing_category_safety_override_and_after_review_generation_refused(self):
        self.drafts()
        self.store.begin("O")
        payload = deepcopy(self.payloads["email"])
        payload["text"] += "\nInitial version."
        self.assertRaises(Hold, self.store.edit, "DRILL:email", payload, [], "no")
        self.assertRaises(Hold, self.store.override, "DRILL:email", "window", "a", "b", "waive")
        self.assertRaises(Hold, self.store.draft, "DRILL:email", payload, self.trace(payload_text(payload)), repair=True, defect_refs=["C28"])

    def test_immutable_snapshot_chain_plan_and_final_hash_tamper(self):
        release = self.closed()
        self.assertEqual("pass", evaluate("C33", {"directory": str(self.store.directory), "manifest": release})["status"])
        bad = deepcopy(release)
        bad["variables"]["structured_site_update"]["elements"][0]["approved_revision"] = "a"*64
        self.assertEqual("fail", evaluate("C33", {"directory": str(self.store.directory), "manifest": bad})["status"])
        rev = self.store.state()["DRILL:email"]["drafts"][0]["revision"]
        write_json(self.store.directory / "revisions" / (rev + ".json"), {"changed": True})
        self.assertEqual("fail", evaluate("C33", {"directory": str(self.store.directory), "manifest": release})["status"])

    def test_unknown_materiality_never_becomes_harmless_preference(self):
        self.drafts()
        self.store.begin("O")
        payload = deepcopy(self.payloads["email"])
        payload["text"] += "\nInitial version."
        self.store.edit("DRILL:email", payload, ["preference"], "unknown", trace_data=self.trace(payload_text(payload)))
        for e in self.m["variables"]["structured_site_update"]["elements"]:
            self.store.decide(e["element_id"], "edited_by_will" if e["type"] == "email" else "accepted_as_is")
        self.store.close()
        release = self.store.apply_to_manifest(self.m)
        self.assertEqual("unknown", evaluate("C33", {"directory": str(self.store.directory), "manifest": release})["status"])

    def test_source_and_profile_mutation_are_holds(self):
        self.closed()
        (self.directory / "inputs/note.qmd").write_text("changed")
        self.assertRaises(Hold, context_from_inputs, self.m, self.directory / "inputs", self.support)

    def test_annotator_positive_projection_and_recursive_masking(self):
        self.closed(edited=True)
        packet = annotator_packet(self.store, self.context, RUBRIC_ID)
        content = json.dumps(packet)
        self.assertNotIn('"categories"', content)
        self.assertNotIn('"material"', content)
        self.assertNotIn("SIMULATED author prefers", content)
        self.assertIn("source_evidence", packet)
        self.assertEqual({}, redact_for_annotator({"categories": ["factual"], "material": "yes", "overrides": ["hidden"], "rulings": []}))
        self.assertRaises(Hold, model_context, self.m, self.context, [{"secret": "not approved"}])
        self.assertNotIn("local-config", json.dumps(model_context(self.m, self.context, self.context["voice_exemplars"])))

    def test_shadow_exact_saved_pre_review_admission_and_runtime_na(self):
        from pubharness.adapters import MockModelAdapter, formation_review_v03
        c34 = evaluate("C34", {"grant": self.g, "request": self.request})
        self.assertEqual("pass", c34["status"])
        formed = formation_review_v03(MockModelAdapter("formation_reviewer", [{"complete": True, "findings": []}]), self.request, self.g, digest(self.g))
        self.assertEqual(c34["status"], formed["admission"]["status"])
        self.assertFalse(formed["approval"])
        result = shadow(self.directory / "shadow", "G", self.g, self.request, {}, digest(self.g))
        self.assertTrue(result["sealed"])
        self.assertNotIn("verdict", result)
        self.assertRaises(Hold, unseal, self.directory / "shadow", "shadow", "G")
        # Read schema/receipt applicability only in a private test after simulated scoring closure.
        scoring = self.directory / "test-scoring.json"
        write_json(scoring, {"principal": "Will", "closed_at": "2026-12-27T12:00:00Z", "research_minutes": 1, "incidents": {"I": {"label": "unknown"}}})
        scoring_closure(self.directory / "shadow", scoring, ["I"])
        payload = unseal(self.directory / "shadow", "shadow", "G")
        self.assertEqual("not_applicable", payload["applicability"]["C23"])
        self.assertEqual(c34["status"], payload["checks"][0]["status"])
        self.assertRaises(Hold, shadow, self.directory / "shadow", "G2", dict(self.g, grant_id="repaired"), self.request, {}, digest(self.g))


class ProfilesReportingAlertTests(V03Fixture):
    def test_pinned_counts_and_single_exemplar_bounds_not_adopted(self):
        p = inventory()
        email = next(x for x in p["observations"] if "recurring_words" in x)
        self.assertEqual(189, email["body_words"])
        self.assertEqual(140, email["recurring_words"])
        self.assertEqual([66, 56, 42, 109], p["profiles"]["zenodo"]["observed"])
        self.assertEqual([58, 52], p["profiles"]["reading_entry"]["observed"])
        self.assertEqual([2, 10], p["profiles"]["version_history"]["observed"])
        self.assertEqual(None, check_length("short", p["profiles"]["email:Next"], "DEVELOPMENT")[0])
        self.assertEqual(False, check_length("short", {"status": "TEST_ONLY", "min": 1, "max": 10}, "EVALUATION")[0])

    def test_forecasts_boundaries_missing_units_and_no_natural_incidents(self):
        self.closed()
        plan = self.m["variables"]["structured_site_update"]["elements"]
        judgments = {e["element_id"]: {"initial_material_correction": "no"} for e in plan}
        times = [{"category": "publication_review_decisions", "scope": "core", "work": "draft_review", "active_minutes": 30},
                 {"category": "publication_operation_repair", "scope": "core", "work": "release", "active_minutes": 60}]
        r = report(plan, self.store, times, judgments, [], time_coverage="complete", observation_coverage="unknown", interruption_rulings=[False]*3)
        self.assertTrue(all(r["F4"][k]["verdict"] == "pass" for k in ("total", "draft", "nondraft", "interruption")))
        self.assertEqual("pass", r["F8"]["verdict"])
        self.assertEqual("untested", r["F8"]["public_escapes"]["verdict"])
        self.assertEqual("untested", r["F9"]["verdict"])
        times[0]["active_minutes"] = 30.001
        r = report(plan, self.store, times, {}, [], time_coverage="unknown", observation_coverage="unknown", interruption_rulings=[False, None, False])
        self.assertEqual("fail", r["F4"]["draft"]["verdict"])
        self.assertEqual("inconclusive", r["F8"]["verdict"])

    def test_check_bite_requires_specific_adjudicated_natural_defect(self):
        self.closed()
        plan = self.m["variables"]["structured_site_update"]["elements"]
        flags = [{"defect_id": "D1", "natural": True, "material": "yes", "valid": "yes", "check_id": "C32", "before_review": True, "specific_reason": "untraced number", "detected": True}]
        r = report(plan, self.store, [], {}, flags, time_coverage="unknown", observation_coverage="unknown", interruption_rulings=[])
        self.assertEqual("pass", r["F9"]["verdict"])
        drill = report(plan, self.store, [], {}, flags, time_coverage="unknown", observation_coverage="unknown", interruption_rulings=[], kind="DRILL")
        self.assertEqual("untested", drill["F9"]["verdict"])
        flags[0]["detected"] = False
        r = report(plan, self.store, [], {}, flags, time_coverage="unknown", observation_coverage="unknown", interruption_rulings=[])
        self.assertEqual("fail", r["F9"]["verdict"])

    def test_email_mock_adapter_address_excluded_and_unknown_ack_holds(self):
        config = Path(self.temp.name) / "email-config.json"
        write_json(config, {"adapter": "email", "recipient": "operator@example.invalid"})
        transport = MockInboxTransport()
        channel = EmailAlertChannel(self.directory / "alerts", config, transport)
        alert = {"message_kinds": ["operator repair"], "decision": "None", "reply_by": "later", "options": ["inspect"], "incident": "I", "observed_at": "now",
                 "published_or_sent": "unknown", "withheld_or_unknown": "unknown", "failed_condition": "unknown", "recovery_attempted": "none", "evidence_refs": ["E"]}
        receipt = channel.deliver(alert, instant("2026-12-04T16:00:00Z"))
        self.assertFalse(receipt["real_email_sent"])
        self.assertNotIn("operator@example.invalid", (self.directory / "alerts/email-alerts.jsonl").read_text())
        uncertain = EmailAlertChannel(self.directory / "alerts2", config, MockInboxTransport(["unknown"]))
        self.assertRaises(Hold, uncertain.deliver, alert, instant("2026-12-04T16:00:00Z"))
        self.assertRaises(Hold, EmailAlertChannel, self.directory, config, object())


class ReleaseIntegrationV03Tests(V03Fixture):
    def test_single_packet_preserves_first_draft_flags_and_exact_pdf(self):
        from pubharness.packet_v03 import review_packet
        self.drafts("wrong-doi")
        pdf = self.directory / "_site/note.pdf"
        p = review_packet(self.m, self.store, self.context, pdf, {}, {"provider_policy": "DRILL only"})
        self.assertEqual(file_hash(pdf), p["pdf_sha256"])
        self.assertEqual(6, len(p["elements"]))
        self.assertTrue(any(c["status"] != "pass" for c in p["checks"]))
        self.assertTrue(p["source_evidence"])
        self.assertTrue(p["elements"][0]["executor_revisions"][0]["snapshot"]["at_halifax"])

    def test_missing_draft_checks_cannot_issue_v03_token(self):
        from pubharness.approval import packet, issue_token
        m = self.closed()
        p = packet(m, [], {}, self.directory / "_site/note.pdf")
        self.assertRaises(Hold, issue_token, m, p, {}, b"DRILL", ordinary_window("2026-12-04")["end"])

    def engine(self):
        from pubharness.approval import packet, issue_token
        from pubharness.development import evidence
        from pubharness.adapters import RecordedProviders
        from pubharness.release import PRECHECKS, TestClock
        from pubharness.release_v03 import ReleaseV03
        m = self.closed()
        def builder():
            values = evidence(m, self.g, self.directory)
            email = self.store.snapshot(next(e["approved_revision"] for e in m["variables"]["structured_site_update"]["elements"] if e["type"] == "email"))["payload"]
            values["C20"].update(schema_version="0.3.0-dev", actual_audience="all_subscribers", approved_audience="all_subscribers",
                                  actual_copy_sha256=digest(email), final_copy_sha256=digest(email))
            return values
        checks = [evaluate(cid, builder().get(cid)) for cid in PRECHECKS] + check_store(m, self.store, self.context, approved=True)
        p = packet(m, checks, {"reviewed_base": "DRILL-MAIN", "observations": "explicitly mocked render/providers; not field qualification"}, self.directory / "_site/note.pdf")
        review = {"principal": "Will", "decision": "approved", "packet_sha256": digest(p), "reviewed_packet_sha256": digest(p), "review_id": "SIMULATED-DRILL-ONLY",
                  "started_at": "2026-12-03T17:00:00Z", "ended_at": "2026-12-03T17:04:00Z"}
        key = b"DRILL-local-signing-material-only"
        token = issue_token(m, p, review, key, ordinary_window("2026-12-04")["end"])
        provider = RecordedProviders(self.directory / "release-provider")
        from pubharness.core import file_hash
        pdf = file_hash(self.directory / "_site/note.pdf")
        doi = m["variables"]["zenodo_metadata"]["reserved_doi"]
        def verifier(action):
            if action == "zenodo":
                return {"provider_state": provider.read()["states"][action], "doi_status": 200, "download_sha256": pdf, "built_sha256": pdf, "actual_doi": doi, "version_doi": doi}
            if action == "main":
                return {"urls": {o["role"]: {"http_status": 200, "actual_sha256": o["sha256"], "expected_sha256": o["sha256"]} for o in m["outputs"]}}
            return {"provider_state": provider.read()["states"][action], "issue_id": "DRILL", "actual_archive": "public", "approved_archive": "public", "unauth_http_status": 200}
        engine = ReleaseV03(self.directory / "release", m, self.g, p, token, key, provider, TestClock("2026-12-04T04:00:00Z"), builder, verifier,
                            review_store=self.store, input_root=self.directory / "inputs", support_loader=lambda: read_json(self.directory / "inputs/support.json"), global_directory=self.directory / "service-state")
        engine.alert_console = lambda _: None
        return engine

    def test_existing_release_order_and_token_binding_with_new_checks(self):
        e = self.engine()
        self.assertEqual("complete", e.run()["state"])
        self.assertEqual(["zenodo", "main", "email"], [r["action"] for r in e.provider.read()["calls"]])
        self.assertEqual(0, e.manifest["variables"]["schedule"]["occurrence_id"].count("semantic"))

    def test_post_token_manifest_and_source_change_hold_before_side_effect(self):
        e = self.engine()
        e.manifest["variables"]["email_policy"]["archive_visibility"] = "hidden"
        self.assertEqual("held", e.run()["state"])
        self.assertEqual([], e.provider.read()["calls"])

    def test_new_check_failure_cannot_be_skipped_by_green_legacy_receipts(self):
        e = self.engine()
        revision = self.store.state()["DRILL:email"]["review"]["approved_revision"]
        write_json(self.store.directory / "revisions" / (revision + ".json"), {"tampered": True})
        result = e.run()
        self.assertEqual("held", result["state"])
        self.assertEqual([], e.provider.read()["calls"])

    def test_exact_materialization_uses_manifest_slugs(self):
        from pubharness.production_v03 import approved_pieces
        m = self.closed()
        paths = approved_pieces(m, self.store, self.directory / "approved-pieces")
        self.assertEqual(6, len(paths))
        row = (self.directory / "approved-pieces/DRILL_records_row.md").read_text()
        self.assertIn(self.m["variables"]["finalized_artifact"]["link_manifest"]["note"], row)


if __name__ == "__main__":
    unittest.main()
