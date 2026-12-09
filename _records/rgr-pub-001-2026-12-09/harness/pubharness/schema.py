"""Strict, dependency-free validator for the JSON Schema subset used here."""
import re
from datetime import date
from .core import ROOT, ordinary_window, read_json, relative_path


def validate(value, schema, location="$"):
    errors = []
    kind = schema.get("type")
    types = {"object": dict, "array": list, "string": str, "boolean": bool, "integer": int,
             "number": (int, float), "null": type(None)}
    if kind and (not isinstance(value, types[kind]) or kind in ("integer", "number") and isinstance(value, bool)):
        return [location + ": expected " + kind]
    if "enum" in schema and value not in schema["enum"]:
        errors.append(location + ": invalid enum")
    if "const" in schema and value != schema["const"]:
        errors.append(location + ": invalid constant")
    if isinstance(value, dict):
        props = schema.get("properties", {})
        for key in schema.get("required", []):
            if key not in value:
                errors.append(location + "." + key + ": missing")
        for key, item in value.items():
            if key in props:
                errors.extend(validate(item, props[key], location + "." + key))
            elif schema.get("additionalProperties") is False:
                errors.append(location + "." + key + ": unrecognized")
            elif isinstance(schema.get("additionalProperties"), dict):
                errors.extend(validate(item, schema["additionalProperties"], location + "." + key))
    if isinstance(value, list):
        if len(value) < schema.get("minItems", 0):
            errors.append(location + ": too few items")
        if schema.get("uniqueItems") and len({str(v) for v in value}) != len(value):
            errors.append(location + ": duplicate items")
        for i, item in enumerate(value):
            errors.extend(validate(item, schema.get("items", {}), f"{location}[{i}]"))
    if isinstance(value, str):
        if len(value) < schema.get("minLength", 0) or len(value) > schema.get("maxLength", 1000000):
            errors.append(location + ": invalid length")
        if "pattern" in schema and not re.fullmatch(schema["pattern"], value):
            errors.append(location + ": invalid pattern")
        if schema.get("format") == "relative-path":
            try:
                relative_path(value)
            except ValueError:
                errors.append(location + ": unsafe relative path")
        if schema.get("format") == "date":
            try:
                date.fromisoformat(value)
            except ValueError:
                errors.append(location + ": invalid date")
    if isinstance(value, (int, float)) and not isinstance(value, bool) and value < schema.get("minimum", -float("inf")):
        errors.append(location + ": below minimum")
    return errors


def load(name):
    return read_json(ROOT / "schemas" / (name + ".json"))


def variables_errors(value):
    errors = validate(value, load("variables"))
    if errors:
        return errors
    try:
        ordinary_window(value["schedule"]["release_date"])
    except ValueError as exc:
        errors.append(str(exc))
    artifact = value["finalized_artifact"]
    if artifact["updated_date"] < artifact["original_date"]:
        errors.append("Updated date precedes original date")
    files = artifact["finalized_input_manifest"]
    if len({f["path"].casefold() for f in files}) != len(files):
        errors.append("Duplicate/case-colliding source path")
    required = {"note", "blurbs", "chain", "email", "version_decision", "quote_decision"}
    if not required.issubset({f["role"] for f in files}):
        errors.append("Required finalized source roles missing")
    z = value["zenodo_metadata"]
    if (z["record_mode"] == "new_version") != bool(z["concept_doi"]):
        errors.append("Concept DOI required only for new_version")
    if z["concept_doi"] == z["reserved_doi"]:
        errors.append("Concept DOI cannot substitute for version DOI")
    return errors


def manifest_errors(value):
    if isinstance(value, dict) and value.get("schema_version") == "0.3.0-dev":
        from .v03_schema import errors
        return errors(value)
    errors = validate(value, load("bundle"))
    if not errors:
        errors.extend(variables_errors(value["variables"]))
    return errors


def route(grant, manifest):
    if isinstance(manifest, dict) and manifest.get("schema_version") == "0.3.0-dev":
        from .v03_schema import route_v03
        return route_v03(grant, manifest)
    errors = validate(grant, load("standing-grant")) + manifest_errors(manifest)
    if errors:
        return {"route": "formation", "reasons": errors}
    if not grant["ratification"] or grant["ratification"]["principal"] != "Will":
        errors.append("No principal ratification")
    if grant["standing"] != manifest["standing"]:
        errors.append("Standing terms differ (literal comparison, no normalization)")
    if grant["grant_id"] != manifest["grant_id"]:
        errors.append("Grant identity differs")
    return {"route": "formation" if errors else "regular", "reasons": errors}


def extra(record):
    result = dict(record)
    result.setdefault("blocking", False)
    errors = validate(result, load("extra"))
    if errors:
        raise ValueError("; ".join(errors))
    return result
