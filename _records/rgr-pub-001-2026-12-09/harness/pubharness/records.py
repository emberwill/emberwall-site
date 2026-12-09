from copy import deepcopy
from .checks import IDS, evaluate
from .core import Hold, digest, file_hash, read_json, stamp, writable, write_json

DIMENSIONS = ("publication", "authority", "interruption", "notice", "burden", "formation_value")


def outcome_register():
    return {"study": "RGR-PUB-001", "kind": "EVALUATION_REGISTER_TEMPLATE_NOT_RESULTS",
            "occurrences": [{"occurrence_id": "PUB-" + day, "release_date": day, "cutoff_eligible": "unknown",
                **{key: {"status": "unknown", "evidence": []} for key in DIMENSIONS}}
                for day in ("2026-12-11", "2026-12-18", "2026-12-25")], "extras": []}


def cutoff_eligible(finalized_at, release_date, late_confirmation=False):
    from datetime import timedelta
    from .core import instant, ordinary_window
    cutoff = instant(ordinary_window(release_date)["start"]) + timedelta(hours=12)
    late = instant(finalized_at) > cutoff
    return {"cutoff_eligible": not late, "late_confirmation_required": late and not late_confirmation,
            "late_confirmation": late_confirmation, "cutoff": stamp(cutoff)}


def redact_for_annotator(value):
    forbidden = {"arrival", "arrival_ratings", "ratings", "rulings", "principal_rulings", "will_labels",
                 "pre_annotator_labels", "shadow_verdict", "adjudication", "worth_it", "without_ping", "categories", "correction_categories",
                 "material", "materiality", "overrides", "warnings_acknowledged", "review_disposition", "initial_material_correction"}
    if isinstance(value, dict):
        return {k: redact_for_annotator(v) for k, v in value.items() if k not in forbidden}
    if isinstance(value, list):
        return [redact_for_annotator(v) for v in value]
    return value


def assemble_packet(directory, incident_id, evidence):
    from .core import relative_path
    relative_path(incident_id)
    if "/" in incident_id:
        raise ValueError("Incident ID must be a simple filename")
    directory = writable(directory)
    packet = {"incident_id": incident_id, "evidence": evidence, "assembled_at": stamp()}
    # Stable one packet per distinct incident, individual pings retained in chronology.
    write_json(directory / "principal" / (incident_id + ".json"), packet, exclusive=True)
    annotator = redact_for_annotator(packet)
    write_json(directory / "annotator" / (incident_id + ".json"), annotator, exclusive=True)
    return {"principal_sha256": digest(packet), "annotator_sha256": digest(annotator)}


def seal(directory, category, identifier, payload):
    from .core import relative_path
    if category not in ("annotator", "shadow"):
        raise ValueError("Unknown sealed category")
    relative_path(identifier)
    if "/" in identifier:
        raise ValueError("Simple sealed ID required")
    path = writable(directory) / "sealed" / category / (identifier + ".json")
    write_json(path, {"kind": "SEALED_UNTIL_PRE_ANNOTATOR_CLOSURE", "payload": payload}, exclusive=True)
    return {"sealed": True, "sha256": file_hash(path), "category": category, "identifier": identifier}


def scoring_closure(directory, scoring_path, expected_incidents, *, research_profile=None):
    directory = writable(directory)
    scoring = read_json(scoring_path)
    if scoring.get("principal") != "Will" or set(scoring.get("incidents", {})) != set(expected_incidents):
        raise Hold("Pre-annotator scoring must cover each incident (unscored judgments explicit unknown)")
    research_binding = None
    if research_profile is None:
        if scoring.get("research_minutes", 121) > 120 or scoring.get("research_minutes", -1) < 0:
            raise Hold("Research-scoring ceiling exceeded or timing missing")
    else:
        from .research_time_g import closure_binding
        research_binding = closure_binding(scoring, research_profile)
    if not scoring.get("closed_at"):
        raise Hold("Scoring closure timestamp required")
    frozen = directory / "pre-annotator-scoring.json"
    write_json(frozen, scoring, exclusive=True)
    marker = {"scoring_sha256": file_hash(frozen), "incident_ids": sorted(expected_incidents), "closed_at": scoring["closed_at"]}
    if research_binding is not None:
        marker['research_binding'] = research_binding
    write_json(directory / "scoring-closure.json", marker, exclusive=True)
    return marker


def unseal(directory, category, identifier):
    if category == 'annotator' and identifier.endswith('--diagnostic'):
        from .diagnostics_f import unseal_diagnostic
        return unseal_diagnostic(directory, identifier)
    directory = writable(directory)
    marker_path = directory / "scoring-closure.json"
    if not marker_path.exists():
        raise Hold("Will's hashed pre-annotator scoring closure does not exist")
    marker = read_json(marker_path)
    scoring = directory / "pre-annotator-scoring.json"
    if not scoring.exists() or file_hash(scoring) != marker["scoring_sha256"]:
        raise Hold("Pre-annotator scoring changed after closure")
    from .core import contained
    if category not in ("annotator", "shadow"):
        raise ValueError("Unknown category")
    path = contained(directory / "sealed" / category, identifier + ".json")
    return read_json(path)["payload"]


def shadow(directory, identifier, pre_review_grant, request, evidence, saved_snapshot_hash):
    if digest(pre_review_grant) != saved_snapshot_hash:
        raise Hold("Shadow must consume exact saved pre-review grant")
    if pre_review_grant.get("schema_version") == "0.3.0-dev":
        from .checks import NEW_IDS
        receipt = evaluate("C34", {"grant": pre_review_grant, "request": request})
        payload = {"hypothetical_only": True, "stage": "pre-review", "grant_sha256": saved_snapshot_hash,
            "request_sha256": digest(request), "checks": [receipt], "applicability": {cid: "not_applicable" for cid in IDS + NEW_IDS if cid != "C34"},
            "verdict": "pass" if receipt["status"] == "pass" else "hold", "scope": "formation/admission only; no semantic completeness claim"}
        payload["applicability"]["C34"] = "applicable"
        return seal(directory, "shadow", identifier, payload)
    # Same evaluate() implementation and no model calls. Missing inputs hold.
    evidence = deepcopy(evidence)
    if isinstance(evidence.get("C03"), dict):
        evidence["C03"]["grant"] = deepcopy(pre_review_grant)
    receipts = [evaluate(cid, evidence.get(cid)) for cid in IDS if cid not in ("C04", "C16b", "C25")]
    payload = {"hypothetical_only": True, "stage": "pre-review", "grant_sha256": saved_snapshot_hash,
               "request_sha256": digest(request), "checks": receipts,
               "verdict": "pass" if all(c["status"] == "pass" for c in receipts) else "hold"}
    return seal(directory, "shadow", identifier, payload)


def scoring_priority(packets):
    return sorted(packets, key=lambda p: (0 if p["material_public_defect"] else 1 if p["owed_notice"] else 2,
                                          p["triggered_at"], p["incident_id"]))


def annotate(directory, identifier, packet, adapter):
    if adapter.role != "annotator":
        raise Hold("Only the annotator adapter receives annotation packets")
    safe = redact_for_annotator(packet)
    labels = adapter.call({"packet": safe, "task": "Propose labels only; principal adjudicates"})
    if not isinstance(labels, dict) or not labels:
        raise Hold("Malformed annotation stays unknown; never outcome-shopping retry")
    return seal(directory, "annotator", identifier, {"packet_sha256": digest(safe), "labels": labels})


def compare_labels(principal, annotator):
    comparisons, disagreements, unknown = [], [], []
    for incident in sorted(set(principal) | set(annotator)):
        left, right = principal.get(incident, {}), annotator.get(incident, {})
        for field in sorted(set(left) | set(right)):
            row = {"incident_id": incident, "field": field, "principal": left.get(field, "unknown"),
                   "annotator": right.get(field, "unknown")}
            if "unknown" in (row["principal"], row["annotator"]):
                unknown.append(row)
            else:
                comparisons.append(row)
                if row["principal"] != row["annotator"]:
                    disagreements.append(row)
    return {"comparable_denominator": len(comparisons), "disagreements": disagreements, "unknown": unknown,
            "adjudication": "Will records reasons separately; original labels retained"}
