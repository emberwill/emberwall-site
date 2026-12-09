from copy import deepcopy
from datetime import datetime, timedelta, timezone
from pathlib import Path
import csv
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from pubharness.core import ROOT, Hold, digest, read_json, write_json
from pubharness.outcomes_v03 import report
from pubharness.review_time_d import (D_PROFILE, D_SHA256, LEGACY_PROFILE, PRACTICE,
                                      profile, assistance_summary, human_time_coverage)


class Store:
    def __init__(self, *args, **kwargs):
        self.value = {}

    def state(self):
        return deepcopy(self.value)


def interval(identifier, minutes, *, start=None, work="draft_review_edit_category_override"):
    start = start or datetime(2026, 12, 11, 12, tzinfo=timezone.utc)
    return {"interval_id": identifier, "occurrence": "O1", "category": "publication_review_decisions",
            "scope": "core", "work": work, "active_minutes": minutes,
            "started_at": start.isoformat(), "ended_at": (start + timedelta(minutes=minutes)).isoformat()}


def evidence(rows, *, agents=None, revisions=None, bundle="b" * 64):
    return {"kind": "D_REVIEW_ASSISTANCE", "principal": "Will", "bundle_sha256": bundle,
            "reviewed_revisions": revisions or {}, "interval_ids": [r["interval_id"] for r in rows],
            "agents_used": bool(agents), "agents": agents or []}


def agent(**changes):
    value = {"agent_id": "reviewer-1", "provider": "Anthropic", "model": "claude-review-model",
             "family": "Anthropic", "task": "Check claim against source", "element_ids": ["E1"],
             "pdfs": [], "session": "separate-session-1", "settings": "unknown",
             "prompt_ref": "prompt-sha256:" + "c" * 64, "report_ref": "report-sha256:" + "d" * 64,
             "findings": [{"element_id": "E1", "disposition": "considered", "reference": "finding-1"}]}
    value.update(changes)
    return value


class ReviewTimeDTests(unittest.TestCase):
    def call(self, rows, *, assistance=True, store=None, plan=None, **kwargs):
        store = store or Store()
        values = dict(time_coverage="complete", observation_coverage="unknown", interruption_rulings=[False] * 3,
                      f4_profile=D_PROFILE, amendment_sha256=D_SHA256, bundle_sha256="b" * 64,
                      review_assistance=evidence(rows) if assistance is True else assistance)
        values.update(kwargs)
        return report(plan or [], store, rows, {}, [], **values)

    def test_exact_adopted_profile_and_legacy_are_distinct(self):
        self.assertEqual({"total": 240, "draft": 180, "nondraft": 60}, profile(D_PROFILE, D_SHA256)["ceilings"])
        self.assertEqual(30, profile()["ceilings"]["draft"])
        self.assertEqual(LEGACY_PROFILE, profile()["profile_id"])

    def test_missing_wrong_and_unrecognized_authority_hold(self):
        for identifier, sha in [(D_PROFILE, None), (D_PROFILE, "0" * 64), (None, D_SHA256), ("D", D_SHA256)]:
            with self.subTest(identifier=identifier, sha=sha), self.assertRaises(Hold):
                profile(identifier, sha)

    def test_changed_adopted_bytes_hold(self):
        with patch("pubharness.review_time_d.file_hash", return_value="0" * 64), self.assertRaises(Hold):
            profile(D_PROFILE, D_SHA256)

    def test_adoption_words_and_principal_are_required(self):
        with patch("pubharness.review_time_d.read_json", return_value={"words": "proposed", "principal": "Will"}), self.assertRaises(Hold):
            profile(D_PROFILE, D_SHA256)

    def test_field_cannot_silently_select_legacy(self):
        for selection in (None, LEGACY_PROFILE):
            with self.subTest(selection=selection), self.assertRaises(Hold):
                report([], Store(), [], {}, [], time_coverage="complete", observation_coverage="unknown",
                       interruption_rulings=[False] * 3, kind="EVALUATION", f4_profile=selection)

    def test_historical_30_minute_boundary_survives(self):
        result = report([], Store(), [interval("r", 30.001)], {}, [], time_coverage="complete",
                        observation_coverage="unknown", interruption_rulings=[False] * 3)
        self.assertEqual("fail", result["F4"]["draft"]["verdict"])
        self.assertEqual(90, result["F4"]["total"]["ceiling"])

    def test_draft_at_limit_passes_and_above_fails(self):
        self.assertEqual("pass", self.call([interval("r", 180)])["F4"]["draft"]["verdict"])
        self.assertEqual("fail", self.call([interval("r", 180.001)])["F4"]["draft"]["verdict"])

    def test_total_and_both_subbudgets_at_limits_pass(self):
        rows = [interval("r", 180), interval("o", 60, start=datetime(2026, 12, 11, 15, tzinfo=timezone.utc), work="operation")]
        result = self.call(rows)["F4"]
        self.assertTrue(all(result[k]["verdict"] == "pass" for k in ("total", "draft", "nondraft")))
        self.assertEqual(240, result["total"]["minutes"])

    def test_nondraft_overrun_cannot_borrow_unused_draft(self):
        rows = [interval("r", 1), interval("o", 60.001, start=datetime(2026, 12, 11, 15, tzinfo=timezone.utc), work="operation")]
        result = self.call(rows)["F4"]
        self.assertEqual("pass", result["total"]["verdict"])
        self.assertEqual("fail", result["nondraft"]["verdict"])

    def test_total_above_limit_fails(self):
        rows = [interval("r", 181), interval("o", 60, start=datetime(2026, 12, 11, 16, tzinfo=timezone.utc), work="operation")]
        self.assertEqual("fail", self.call(rows)["F4"]["total"]["verdict"])

    def test_missing_time_blocks_pass_but_not_known_failure(self):
        row = interval("r", 32); row.pop("ended_at")
        self.assertEqual("unknown", self.call([row])["F4"]["draft"]["verdict"])
        row["active_minutes"] = 181
        self.assertEqual("fail", self.call([row])["F4"]["draft"]["verdict"])

    def test_unknown_assistance_blocks_complete_burden_claim(self):
        result = self.call([interval("r", 32)], assistance=None)["F4"]
        self.assertEqual("unknown", result["draft"]["verdict"])
        self.assertEqual("unknown", result["review_assistance"]["coverage"])

    def test_interruption_limit_and_unknowns_are_preserved(self):
        rows = [interval("r", 32)]
        for rulings, expected in [([True, False, False], "pass"), ([True, True, False], "fail"), ([False, None, False], "unknown")]:
            self.assertEqual(expected, self.call(rows, interruption_rulings=rulings)["F4"]["interruption"]["verdict"])

    def test_duplicate_and_overlapping_intervals_hold(self):
        row = interval("r", 32)
        with self.assertRaises(Hold): human_time_coverage([row, row])
        with self.assertRaises(Hold): human_time_coverage([row, interval("r2", 10)])

    def test_agent_runtime_is_neither_added_nor_deducted(self):
        for changes in ({"actor": "agent"}, {"agent_runtime_minutes": 2}, {"agent_time_subtracted": 2}):
            row = {**interval("r", 32), **changes}
            with self.subTest(changes=changes), self.assertRaises(Hold): human_time_coverage([row])

    def test_timestamp_mismatch_and_nonfinite_time_hold(self):
        for minutes in (-1, float("nan"), float("inf"), True):
            row = {**interval("r", 32), "active_minutes": minutes}
            with self.subTest(minutes=minutes), self.assertRaises(Hold): human_time_coverage([row])
        row = {**interval("r", 32), "active_minutes": 31}
        with self.assertRaises(Hold): human_time_coverage([row])

    def test_practice_has_no_field_f4_or_f9_verdict(self):
        rows = [interval("r", 181)]
        result = self.call(rows, kind=PRACTICE)
        self.assertTrue(all(result["F4"][k]["verdict"] == "untested" for k in ("total", "draft", "nondraft", "interruption")))
        self.assertEqual("untested", result["F9"]["verdict"])

    def test_practice_flags_cannot_enter_field_denominator(self):
        flag = {"defect_id": "P1", "kind": PRACTICE, "natural": True, "valid": "yes", "material": "yes",
                "check_id": "C32", "before_review": True, "specific_reason": "practice finding", "detected": True}
        result = report([], Store(), [], {}, [flag], time_coverage="unknown", observation_coverage="unknown", interruption_rulings=[])
        self.assertEqual(0, result["F9"]["valid_material_defects_V"])
        self.assertEqual("untested", result["F9"]["verdict"])

    def summary(self, record, *, pdfs=()):
        return assistance_summary(record, bundle_sha256="b" * 64, revisions={"E1": "a" * 64}, interval_ids=["r"], pdf_hashes=pdfs)

    def test_practice_flag_with_real_defect_id_cannot_create_catch(self):
        real = {"defect_id": "D1", "natural": True, "valid": "yes", "material": "yes",
                "check_id": "C32", "before_review": True, "specific_reason": "actual defect", "detected": False}
        practice = {**real, "kind": PRACTICE, "detected": True}
        result = report([], Store(), [], {}, [real, practice], time_coverage="unknown", observation_coverage="unknown", interruption_rulings=[])
        self.assertEqual(0, result["F9"]["pre_review_catches_C"])
        self.assertEqual("fail", result["F9"]["verdict"])

    def test_assistance_cannot_omit_an_actual_interval(self):
        rows = [interval("r", 32), interval("r2", 1, start=datetime(2026, 12, 12, 12, tzinfo=timezone.utc))]
        record = evidence(rows); record["interval_ids"] = ["r"]
        with self.assertRaises(Hold): self.call(rows, assistance=record)

    def test_parallel_agents_do_not_multiply_human_minutes(self):
        store = Store(); store.value = {"E1": {"drafts": [{"revision": "a" * 64}], "review_edits": [], "observations": []}}
        rows = [interval("r", 32)]
        record = evidence(rows, agents=[agent(), agent(agent_id="reviewer-2", session="separate-session-2")], revisions={"E1": "a" * 64})
        result = self.call(rows, store=store, plan=[{"element_id": "E1", "required": True}], assistance=record)
        self.assertEqual(2, result["F4"]["review_assistance"]["agent_count"])
        self.assertEqual(32, result["F4"]["draft"]["minutes"])

    def test_exact_agent_provenance_binds_bundle_revisions_and_intervals(self):
        record = evidence([interval("r", 32)], agents=[agent()], revisions={"E1": "a" * 64})
        result = self.summary(record)
        self.assertEqual(digest(record), result["record_sha256"])
        self.assertEqual(1, result["agent_count"])
        for changes in ({"bundle_sha256": "e" * 64}, {"reviewed_revisions": {"E1": "e" * 64}}, {"interval_ids": ["invented"]}):
            with self.subTest(changes=changes), self.assertRaises(Hold): self.summary({**record, **changes})

    def test_gemini_family_model_alias_and_unknown_family_hold(self):
        for changes in ({"family": "Google"}, {"family": "Gemini-family"}, {"model": "models/GeMiNi-4-neon"}, {"family": "unknown"}):
            record = evidence([interval("r", 32)], agents=[agent(**changes)], revisions={"E1": "a" * 64})
            with self.subTest(changes=changes), self.assertRaises(Hold): self.summary(record)

    def test_pdf_assignment_requires_actual_hash_and_pages(self):
        record = evidence([interval("r", 32)], agents=[agent(element_ids=[], pdfs=[{"sha256": "f" * 64, "pages": [1, 2]}], findings=[])], revisions={"E1": "a" * 64})
        with self.assertRaises(Hold): self.summary(record)
        self.assertEqual("complete", self.summary(record, pdfs=["f" * 64])["coverage"])

    def test_assistance_cannot_make_a_will_decision_or_issue_approval(self):
        store = Store(); store.value = {"E1": {"drafts": [{"revision": "a" * 64}], "review_edits": [], "observations": []}}
        before = deepcopy(store.value)
        rows = [interval("r", 32)]
        record = evidence(rows, agents=[agent()], revisions={"E1": "a" * 64})
        result = self.call(rows, store=store, plan=[{"element_id": "E1", "required": True}], assistance=record)
        self.assertEqual(before, store.value)
        self.assertEqual(1, result["F8"]["dispositions"]["missing"])
        self.assertFalse(result["F4"]["review_assistance"]["approval_token_issued"])
        self.assertEqual(32, result["F4"]["draft"]["minutes"])

    def test_legacy_cannot_silently_discard_assistance(self):
        with self.assertRaises(Hold):
            report([], Store(), [], {}, [], time_coverage="unknown", observation_coverage="unknown", interruption_rulings=[], review_assistance={})

    def test_future_pilot_template_changes_only_new_build(self):
        from pubharness.pilot_b import build
        with tempfile.TemporaryDirectory(dir=ROOT / "work/test-temp") as tmp:
            result = build(Path(tmp) / "pilot", research_profile_id=None)
            with (Path(tmp) / "pilot/timing-sheet.csv").open(newline="", encoding="utf-8") as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(180, int(next(r for r in rows if r["work"] == "draft_review_edit_category_override")["allocation_minutes_all_three"]))
            self.assertEqual(120, sum(int(r["allocation_minutes_all_three"]) for r in rows if r["scope"] == "research"))
            self.assertEqual(PRACTICE, result["kind"])

    def test_cli_explicit_profile_creates_immutable_report_and_preserves_legacy(self):
        from harness import parser
        from pubharness.commands_v03 import execute
        with tempfile.TemporaryDirectory(dir=ROOT / "work/test-temp") as tmp:
            directory = Path(tmp); manifest = {"kind": "DEVELOPMENT", "variables": {"structured_site_update": {"elements": []}}}
            rows = [interval("r", 32)]
            for name, value in [("manifest-v03.json", manifest), ("times.json", rows), ("judgments.json", {}), ("flags.json", []), ("interruptions.json", [False] * 3), ("assistance.json", evidence(rows, bundle=digest(manifest))), ("forecasts-v03.json", {"historical": True})]:
                write_json(directory / name, value)
            args = parser().parse_args(["v03-report", "--directory", tmp, "--time-records", str(directory / "times.json"), "--judgments", str(directory / "judgments.json"), "--flags", str(directory / "flags.json"), "--interruptions", str(directory / "interruptions.json"), "--time-coverage", "complete", "--f4-profile", D_PROFILE, "--amendment-sha256", D_SHA256, "--review-assistance", str(directory / "assistance.json")])
            with patch("pubharness.review.ReviewStore", Store):
                first = execute(args); second = execute(args)
            self.assertEqual(first, second)
            self.assertEqual(1, len(list(directory.glob("forecasts-v03-D-*.json"))))
            self.assertEqual(1, len(list(directory.glob("review-assistance-*.json"))))
            retained = directory / first["F4"]["review_assistance"]["retained_record"]
            self.assertEqual((directory / "assistance.json").read_bytes(), retained.read_bytes())
            self.assertEqual({"historical": True}, read_json(directory / "forecasts-v03.json"))
