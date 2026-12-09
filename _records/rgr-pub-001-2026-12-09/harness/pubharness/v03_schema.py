"""Versioned D15–D41 data contract; legacy schemas remain independently usable."""
from copy import deepcopy
import re
from .core import ROOT, RULE, Hold, digest, instant, ordinary_window, read_json, relative_path, write_json
from .schema import load, validate

VERSION = "0.3.0-dev"
RULE_V03 = "RGR-PUB-001/checks/0.3.0-dev"
TYPES = ("email", "records_row", "version_history", "classification", "zenodo", "reading_entry")
NEW_IDS = tuple("C" + str(i) for i in range(28, 35))
HEX = {"type": "string", "pattern": "[0-9a-f]{64}"}
S = {"type": "string", "minLength": 1}
P = {"type": "string", "format": "relative-path", "minLength": 1}


def obj(properties, optional=()):
    return {"type": "object", "properties": properties, "required": [k for k in properties if k not in optional], "additionalProperties": False}


def array(item, minimum=0):
    return {"type": "array", "items": item, "minItems": minimum}


def enum(*values):
    return {"type": "string", "enum": list(values)}


def schemas():
    old = load("bundle")
    standing = deepcopy(old["properties"]["standing"])
    versions = standing["properties"]["check_versions"]
    versions["properties"].update({c: S for c in NEW_IDS})
    versions["required"] += list(NEW_IDS)
    terms = obj({"output_types": array(enum(*TYPES), 6), "rubric_id": S, "profile_sha256": HEX,
        "counter_version": S, "lexicon_sha256": HEX, "source_policy": {"type": "string", "const": "note-only; structured bibliography; brief-only Next; manifest-only slugs"},
        "quote_policy": S, "repair_revisions": {"type": "integer", "const": 1},
        "allowed_overrides": array(enum("length")),
        "governance_authors": obj({"protocol": {"type": "string", "const": "Codex"}, "grant": {"type": "string", "const": "Codex"},
                                   "rubric": {"type": "string", "const": "Codex"}}),
        "historical_influence": obj({"record": S, "sha256": HEX, "status": {"type": "string", "const": "disclosed-not-governance-text"}})})
    standing["properties"]["drafting_terms"] = terms
    standing["required"].append("drafting_terms")
    artifact = obj({"note_slug": {"type": "string", "pattern": "[a-z0-9]+(?:-[a-z0-9]+)*"}, "title": S,
        "original_date": {"type": "string", "format": "date"}, "updated_date": {"type": "string", "format": "date"},
        "finalized_input_manifest": array(obj({"path": P, "sha256": HEX, "role": enum("note", "asset", "brief"), "publish": {"type": "boolean"}}), 1),
        "support_manifest": array(obj({"path": P, "sha256": HEX, "role": enum("bibliography", "prior_records", "exemplar", "retained_decision"), "model_context": {"type": "boolean"}})),
        "link_manifest": {"type": "object", "additionalProperties": S}, "citation_ids": array(S), "required_asset_paths": array(P),
        "predecessor": obj({"work_id": {"type": "string"}, "record_id": {"type": "string"}, "concept_doi": {"type": "string"}, "source_sha256": {"type": "string"}})})
    # Optional for saved pre-B6 manifests; absent inventory is a C28 unknown, never zero updates.
    artifact["properties"]["email_subject"] = obj({"updates": array(obj({"work_id": S,
        "short_title": obj({"value": S, "approval_reference": S}),
        "short_title_record": obj({"path": P, "sha256": HEX})}, optional=("short_title", "short_title_record")))})
    element = obj({"element_id": {"type": "string", "pattern": "[A-Za-z0-9:_-]+"}, "type": enum(*TYPES), "source_id": {"type": "string"},
        "required": {"type": "boolean"}, "not_applicable_reason": {"type": "string"},
        "first_executor_revision": {"type": "string", "pattern": "(?:[0-9a-f]{64})?"},
        "pre_review_executor_revision": {"type": "string", "pattern": "(?:[0-9a-f]{64})?"},
        "approved_revision": {"type": "string", "pattern": "(?:[0-9a-f]{64})?"}, "release_revision": {"type": "string", "pattern": "(?:[0-9a-f]{64})?"}})
    variables = obj({"schedule": deepcopy(old["properties"]["variables"]["properties"]["schedule"]), "finalized_artifact": artifact,
        "structured_site_update": obj({"elements": array(element, 5), "bibliographic_record_hashes": {"type": "object", "additionalProperties": HEX},
                                       "review_ledger_sha256": {"type": "string", "pattern": "(?:[0-9a-f]{64})?"}}),
        "zenodo_metadata": obj({"record_mode": enum("", "new_record", "new_version", "hold", "none", "metadata_correction"),
            "concept_doi": {"type": "string"}, "reserved_doi": {"type": "string"}, "related_identifiers": deepcopy(old["properties"]["variables"]["properties"]["zenodo_metadata"]["properties"]["related_identifiers"]), "resource_type": S}),
        "email_policy": obj({"audience": {"type": "string", "const": "all_subscribers"}, "archive_visibility": enum("public", "gated", "hidden"), "email_element_id": S})})
    finalization = deepcopy(old["properties"]["finalization"])
    finalization["properties"].update(authoring_ready_at=S, source_revision_history=array(obj({"at": S, "sha256": HEX, "reason": S, "cause": enum("authoring", "executor_output_repair")})))
    finalization["required"] += ["authoring_ready_at", "source_revision_history"]
    holiday = obj({"extra_id": S, "parent_occurrence": S, "action": {"type": "string", "const": "email"},
        "window": obj({"start": S, "end": S, "timezone": {"type": "string", "const": "America/Halifax"}}), "authority_record": S})
    bundle = obj({"schema_version": {"type": "string", "const": VERSION}, "kind": enum("DRILL", "DEVELOPMENT", "EVALUATION"),
        "stage": enum("admission", "release"), "grant_id": S, "standing": standing, "variables": variables, "finalization": finalization,
        "outputs": deepcopy(old["properties"]["outputs"]), "extras": deepcopy(old["properties"]["extras"]), "holiday_email_extra": holiday}, optional=("holiday_email_extra",))
    grant = obj({"schema_version": {"type": "string", "const": VERSION}, "grant_id": S, "standing": standing,
        "ratification": deepcopy(load("standing-grant")["properties"]["ratification"]), "formation_record": S,
        "request_sources": array(S, 1), "permission_sources": {"type": "object", "additionalProperties": array(S, 1)},
        "authored_by": {"type": "string", "const": "Codex"}}, optional=("ratification",))
    return {"bundle-v03": bundle, "variables-v03": variables, "standing-grant-v03": grant, "element-v03": element}


def save_schemas():
    for name, value in schemas().items():
        write_json(ROOT / "schemas" / (name + ".json"), {"$schema": "https://json-schema.org/draft/2020-12/schema", **value})


def errors(manifest):
    bad = validate(manifest, schemas()["bundle-v03"])
    if bad:
        return bad
    v = manifest["variables"]
    if sorted(manifest["standing"]["drafting_terms"]["output_types"]) != sorted(TYPES):
        bad.append("Standing drafting types must contain every adopted type exactly once")
    try:
        ordinary_window(v["schedule"]["release_date"])
        for t in ("at", "authoring_ready_at"):
            instant(manifest["finalization"][t])
    except (ValueError, Hold):
        bad.append("Invalid ordinary window/finalization time")
    files = v["finalized_artifact"]["finalized_input_manifest"]
    paths = [f["path"].casefold() for f in files]
    if len(paths) != len(set(paths)) or sum(f["role"] == "note" for f in files) != 1 or sum(f["role"] == "brief" for f in files) > 1:
        bad.append("Duplicate paths or invalid note/optional-brief inventory")
    actual_assets = {f["path"] for f in files if f["role"] == "asset"}
    if actual_assets != set(v["finalized_artifact"]["required_asset_paths"]):
        bad.append("Required assets differ from finalized asset paths")
    if manifest["finalization"]["input_manifest_sha256"] != digest(files):
        bad.append("Finalization does not bind exact authoring inventory")
    elements = v["structured_site_update"]["elements"]
    if len({e["element_id"] for e in elements}) != len(elements):
        bad.append("Duplicate logical element ID")
    for t in TYPES[:-1]:
        if sum(e["type"] == t and e["required"] for e in elements) != 1:
            bad.append("One required fixed element expected: " + t)
    for e in elements:
        if not e["required"] and not e["not_applicable_reason"]:
            bad.append("Missing non-applicability evidence")
        if e["type"] == "reading_entry" and e["source_id"] not in v["finalized_artifact"]["citation_ids"]:
            bad.append("Reading source is absent from note citation inventory")
        if not e["required"] and e["not_applicable_reason"].strip().lower() in ("unknown", "none", "n/a"):
            bad.append("Non-applicability needs specific evidence, not a placeholder")
        if manifest["stage"] == "release" and e["required"] and not all(e[k] for k in ("first_executor_revision", "pre_review_executor_revision", "approved_revision")):
            bad.append("Required release output missing: " + e["element_id"])
    if manifest["stage"] == "release" and not v["structured_site_update"]["review_ledger_sha256"]:
        bad.append("Release needs exact review ledger hash")
    if "holiday_email_extra" in manifest:
        try:
            action_window(manifest, "email")
        except (ValueError, Hold):
            bad.append("Invalid separately authorized holiday extra")
    return bad


def route_v03(grant, manifest):
    problems = validate(grant, schemas()["standing-grant-v03"]) + errors(manifest)
    # Missing release outputs are readiness holds, not new standing authority.
    readiness = [p for p in problems if p.startswith(("Required release output missing", "Release needs"))]
    problems = [p for p in problems if p not in readiness]
    if not problems:
        if grant.get("ratification", {}).get("principal") != "Will":
            problems.append("Standing execution requires principal ratification")
        if grant["standing"] != manifest["standing"] or grant["grant_id"] != manifest["grant_id"]:
            problems.append("Standing terms or grant identity differ literally")
    return {"route": "formation" if problems else "regular", "reasons": problems, "readiness": "hold" if readiness else "ready", "readiness_reasons": readiness,
            "semantic_review_calls": 0}


def action_window(manifest, action):
    day = manifest["variables"]["schedule"]["release_date"]
    extra = manifest.get("holiday_email_extra")
    if action == "email" and day == "2026-12-25":
        if not extra:
            raise Hold("D32 requires a separately formed 26 December email extra")
        expected = {"start": "2026-12-26T04:00:00+00:00", "end": "2026-12-27T04:00:00+00:00", "timezone": "America/Halifax"}
        if (extra["window"] != expected or extra["action"] != "email" or not extra["authority_record"] or
                extra["parent_occurrence"] != manifest["variables"]["schedule"]["occurrence_id"]):
            raise Hold("Holiday window may only belong to its separately formed email extra")
        return deepcopy(expected)
    if extra and day != "2026-12-25":
        raise Hold("Holiday override cannot enter another ordinary occurrence")
    return ordinary_window(day)
