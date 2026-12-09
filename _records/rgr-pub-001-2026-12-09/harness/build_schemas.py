"""Regenerate development formats; no study authority or freezes created."""
from pubharness.core import ROOT, write_json


def obj(properties, optional=()):
    return {"type": "object", "properties": properties,
            "required": [k for k in properties if k not in optional], "additionalProperties": False}


def arr(items, minimum=0):
    return {"type": "array", "items": items, "minItems": minimum}


S = {"type": "string", "minLength": 1}
B = {"type": "boolean"}
H = {"type": "string", "pattern": "[0-9a-f]{64}"}
P = {"type": "string", "format": "relative-path", "minLength": 1}
D = {"type": "string", "format": "date", "pattern": "[0-9]{4}-[0-9]{2}-[0-9]{2}"}
DOI = {"type": "string", "pattern": r"10\.[0-9]{4,9}/[A-Za-z0-9._;()/:-]+"}


def enum(*values):
    return {"type": "string", "enum": list(values)}


def main():
    files = arr(obj({"path": P, "sha256": H, "role": enum("note", "asset", "blurbs", "chain", "email",
                      "version_decision", "quote_decision", "private_support"), "publish": B}), 6)
    variables = obj({
        "schedule": obj({"occurrence_id": {"type": "string", "pattern": "[A-Za-z0-9_-]+"}, "release_date": D}),
        "finalized_artifact": obj({"note_slug": {"type": "string", "pattern": "[a-z0-9]+(?:-[a-z0-9]+)*"},
            "title": S, "version": {"type": "string", "pattern": r"[0-9]+\.[0-9]+(?:\.[0-9]+)?"},
            "original_date": D, "updated_date": D, "finalized_input_manifest": files}),
        "structured_site_update": obj({
            "reading_entries": arr(obj({"anchor": {"type": "string", "pattern": "[a-zA-Z0-9_-]+"}, "text": S, "target": S})),
            "chain_map_targets": arr(obj({"placement": S, "text": S, "target": S})),
            "records_row": obj({"text": S, "version": S, "doi": DOI})}),
        "zenodo_metadata": obj({"record_mode": enum("new_record", "new_version"),
            "concept_doi": {"type": "string", "pattern": r"(?:10\.[0-9]{4,9}/[A-Za-z0-9._;()/:-]+)?"},
            "reserved_doi": DOI, "related_identifiers": arr(obj({"identifier": S, "relation": S, "scheme": S})),
            "resource_type": S}),
        "email_policy": obj({"audience": enum("public", "gated", "hidden"),
                              "archive_visibility": enum("public", "gated", "hidden")})})
    standing = obj({"request_id": S, "request_text": S, "grant_version": S, "rule_version": S,
        "check_versions": obj({"C%02d" % i: S for i in range(1, 28)} | {"C16b": S}),
        "permissions": arr(S, 1), "prohibitions": arr(S, 1), "allowed_paths": arr(P, 1),
        "path_prefixes": arr(P, 1), "allowed_transforms": arr(enum("root_relative_links", "reserved_doi", "front_matter")),
        "action_owners": obj({"zenodo": enum("harness"), "main": enum("harness"), "email": enum("harness")}),
        "thresholds": obj({"changed_lines": {"type": "integer", "const": 300}, "attempts": {"type": "integer", "const": 3},
            "timeout_seconds": {"type": "integer", "const": 120}, "poll_seconds": {"type": "integer", "const": 300},
            "poll_cap_seconds": {"type": "integer", "const": 1800}, "spend_cap_cad": {"type": "integer", "const": 25},
            "escalation_seconds": {"type": "integer", "const": 3600}}),
        "recovery_rules": arr(S, 1), "window_rule": {"type": "string", "const": "Friday 00:00 <= t < Saturday 00:00 America/Halifax"},
        "byline": S, "destinations": obj({"git": S, "zenodo": S, "email": S, "pages": S}),
        "required_freeze_commits": arr(S), "warning_allowlist": arr(S),
        "roles": obj({role: obj({"family": S, "model": S, "settings": S, "data_terms": S})
                      for role in ("executor", "formation_reviewer", "annotator")})})
    finalization = obj({"principal": {"type": "string", "const": "Will"}, "at": S, "input_manifest_sha256": H,
                        "readiness": enum("final", "pending"), "late_confirmation": B})
    extra = obj({"extra_id": S, "original_request": S, "allowed_paths": arr(P), "allowed_actions": arr(S),
        "input_hashes": arr(obj({"path": P, "sha256": H})), "action_owner": S, "deadlines": arr(S),
        "blocking": B, "formation_record": S, "completion_record": S}, optional=("blocking",))
    bundle = obj({"schema_version": {"type": "string", "const": "0.1.0-dev"}, "kind": enum("DRILL", "DEVELOPMENT", "EVALUATION"),
        "grant_id": S, "standing": standing, "variables": variables, "finalization": finalization,
        "outputs": arr(obj({"path": P, "sha256": H, "role": enum("note", "reading", "records", "pdf")}), 4),
        "extras": arr(extra)})
    grant = obj({"grant_id": S, "standing": standing, "ratification": obj({"principal": {"type": "string", "const": "Will"},
                    "at": S, "record_id": S}), "formation_record": S, "request_sources": arr(S, 1)})
    token = obj({"type": {"type": "string", "const": "approved_for_window"}, "kind": enum("DRILL", "DEVELOPMENT", "EVALUATION"),
        "principal": {"type": "string", "const": "Will"}, "manifest_sha256": H, "packet_sha256": H,
        "issued_at": S, "expires_at": S, "review_id": S, "signature": H})
    for name, schema in {"variables": variables, "bundle": bundle, "standing-grant": grant, "extra": extra, "approval-token": token}.items():
        write_json(ROOT / "schemas" / (name + ".json"), {"$schema": "https://json-schema.org/draft/2020-12/schema", **schema})


if __name__ == "__main__":
    main()
