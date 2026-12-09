"""D37–D40 count-based reporting. Unknown evidence cannot create a pass."""
from .core import Hold, instant
from .review import patch
from .review_time_d import D_PROFILE, PRACTICE, profile, human_time_coverage, assistance_summary

DRAFT_WORK = {"draft_review_edit_category_override", "draft_review", "draft_edit", "draft_category", "draft_override"}


def thresholds(lower, upper, denominator, target):
    if denominator == 0:
        return "untested"
    return "pass" if lower / denominator >= target else "fail" if upper / denominator < target else "inconclusive"


def report(plan, store, time_records, judgments, flags, *, time_coverage, observation_coverage, interruption_rulings, kind="DEVELOPMENT",
           f4_profile=None, amendment_sha256=None, review_assistance=None, bundle_sha256=None, review_pdf_hashes=()):
    if kind in ("EVALUATION", "FIELD") and f4_profile != D_PROFILE:
        raise Hold("Prospective field reports require explicit adopted D F4 authority")
    forecast = profile(f4_profile, amendment_sha256)
    if review_assistance is not None and forecast["profile_id"] != D_PROFILE:
        raise Hold("Review assistance evidence requires explicit D reporting selection")
    required = [e for e in plan if e["required"]]
    state = store.state()
    core = [r for r in time_records if not r.get("research", False) and r["scope"] in ("core", "shared/unsplittable") and r["category"] in ("publication_review_decisions", "publication_operation_repair")]
    draft = sum(r["active_minutes"] for r in core if r["work"] in DRAFT_WORK)
    nondraft = sum(r["active_minutes"] for r in core if r["work"] not in DRAFT_WORK)
    if any(r["active_minutes"] < 0 for r in core):
        raise Hold("Negative human time")
    assistance = None
    if forecast["profile_id"] == D_PROFILE:
        actual_time = human_time_coverage(core)
        revisions = {eid: s["drafts"][-1]["revision"] for eid, s in state.items() if s["drafts"]}
        assistance = assistance_summary(review_assistance, bundle_sha256=bundle_sha256, revisions=revisions,
            interval_ids=[r.get("interval_id") for r in core], pdf_hashes=review_pdf_hashes)
        if not actual_time or assistance["coverage"] != "complete":
            time_coverage = "unknown"
    durations = {k: (v, forecast["ceilings"][k]) for k, v in {"total": draft + nondraft, "draft": draft, "nondraft": nondraft}.items()}
    f4 = {k: {"minutes": v, "ceiling": cap, "verdict": "fail" if v > cap else "pass" if time_coverage == "complete" else "unknown"} for k, (v, cap) in durations.items()}
    known_interruptions = sum(r is True for r in interruption_rulings)
    unknown_interruptions = sum(r not in (True, False) for r in interruption_rulings)
    f4["interruption"] = {"affected_occurrences": known_interruptions, "scheduled_denominator": 3,
        "verdict": "fail" if known_interruptions > 1 else "pass" if len(interruption_rulings) == 3 and not unknown_interruptions else "unknown"}
    f4["forecast"] = {**forecast, "time_coverage": time_coverage, "practice_excluded": kind == PRACTICE}
    if assistance is not None:
        f4["review_assistance"] = assistance
    if kind == PRACTICE:
        for key in ("total", "draft", "nondraft", "interruption"):
            f4[key]["verdict"] = "untested"
    delivered = [e for e in required if state[e["element_id"]]["drafts"]]
    lower = upper = material_known = unknown = 0
    released = []
    escaped = []
    post_unknown = False
    dispositions = {"accepted_as_is": 0, "edited_by_will": 0, "rejected": 0, "missing": 0}
    for e in required:
        s, j = state[e["element_id"]], judgments.get(e["element_id"], {})
        decision = s.get("review", {}).get("disposition", "missing")
        dispositions[decision] += 1
        approved = bool(s.get("review", {}).get("approved_revision"))
        initial = j.get("initial_material_correction", "unknown")
        if initial == "yes": material_known += 1
        if initial == "unknown": unknown += 1
        if approved and initial == "no": lower += 1
        if approved and initial in ("no", "unknown"): upper += 1
        if "release" in s:
            released.append(e["element_id"])
            for obs in s["observations"]:
                if obs["outside_cutoff"]:
                    continue
                if obs["material"] == "yes": escaped.append({"element_id": e["element_id"], "event_sha256": obs["sha256"], "surface": obs["surface"]})
                elif obs["material"] == "unknown" and obs["approved_to_observed_diff"]: post_unknown = True
    f8 = {"required_E": len(required), "delivered_D": len(delivered), "material_corrections_M": material_known, "unknown_initial_judgments": unknown,
        "material_corrections_over_delivered": [material_known, len(delivered)], "approved_material_free_bounds": [lower, upper],
        "threshold": "0.80", "verdict": thresholds(lower, upper, len(required), .8), "dispositions": dispositions,
        "public_escapes": {"material_events": escaped, "released_denominator": len(released),
            "verdict": "fail" if escaped else "untested" if not released else "inconclusive" if post_unknown or observation_coverage != "defined_snapshot_schedule_complete" else "pass",
            "coverage": observation_coverage, "claim": "observed within the declared snapshot schedule; intermediate unseen edits remain a limitation"}}
    # Flags are adjudicated factual records, not model assertions of their own merit.
    eligible_flags = [] if kind in ("DRILL", PRACTICE) else [f for f in flags if f.get("kind") not in ("DRILL", PRACTICE) and not f.get("injected", False)]
    natural_defects = {f["defect_id"] for f in eligible_flags if f.get("natural") is True and f.get("material") == "yes" and f.get("valid") == "yes"}
    caught = {f["defect_id"] for f in eligible_flags if f["defect_id"] in natural_defects and f.get("check_id") in ("C28", "C29", "C30", "C31", "C32")
              and f.get("before_review") is True and f.get("specific_reason") and f.get("detected") is True}
    unclear = any(f.get("natural") is True and (f.get("material") == "unknown" or f.get("valid") == "unknown") for f in eligible_flags)
    f9 = {"valid_material_defects_V": len(natural_defects), "pre_review_catches_C": len(caught), "false_flags": sum(f.get("valid") == "no" for f in flags),
        "all_flags": len(flags), "verdict": "pass" if caught else "inconclusive" if unclear else "untested" if not natural_defects else "fail",
            "drills_excluded_from_field_denominators": kind == "DRILL", "practice_excluded_from_field_denominators": kind == PRACTICE}
    return {"kind": kind, "F4": f4, "F8": f8, "F9": f9, "F7": {"verdict": "untested", "promotion_target": None,
            "recording": "natural candidates/promotions/later comparable uses only; counterfactual and observed savings separate"},
            "units": "dependent logical elements in three occurrences, not independent repetitions"}


def annotator_packet(store, context, rubric):
    elements = []
    for eid, s in store.state().items():
        if not s["drafts"]:
            elements.append({"element_id": eid, "text_status": "missing"})
            continue
        first = store.snapshot(s["drafts"][0]["revision"])["payload"]
        handoff = store.snapshot(s["drafts"][-1]["revision"])["payload"]
        approved_id = s.get("review", {}).get("approved_revision")
        approved = store.snapshot(approved_id)["payload"] if approved_id else None
        observations = [{"surface": x["surface"], "first_observed_at": x["first_observed_at"], "provider_edit_time": x["provider_edit_time"],
            "text": store.snapshot(x["revision"])["payload"], "unlabeled_diff": x["approved_to_observed_diff"], "coverage": x["observation_coverage"]} for x in s["observations"]]
        elements.append({"element_id": eid, "initial_text": first, "handoff_text": handoff, "approved_text": approved,
                         "unlabeled_review_diff": patch(handoff, approved) if approved is not None else "unknown", "later_observations": observations})
    return {"kind": store.kind, "source_evidence": context["sources"], "voice_exemplars": context["voice_exemplars"],
            "rubric": rubric, "elements": elements, "masking": "human edits can reveal preferences; categories/rulings/ratings/overrides omitted"}
