"""B6 subject authority from explicit occurrence facts; no title inference."""
import json
from .core import Hold, canonical, contained, digest, file_hash
from .profiles import ADOPTED_PROFILE_SHA256

B6_VERSION = "RGR-PUB-001/checks/B6/1"
SUBJECT_SOURCE = "subject-manifest"
SUBJECT_RULE = ('With zero manifest-listed earlier-note updates, copy the approved new-note title exactly. '
    'With exactly one update, copy <new title>, and an update to <approved short title> exactly. '
    'Preserve case, punctuation and spacing. Use only an explicitly approved short title from the '
    'manifest or its approved record. Never abbreviate or infer. Missing/inferred/conflicting '
    'short-title authority, missing update inventory or more than one updated note is unknown: '
    'hold for Will, without another executor attempt or repair slot.')


def subject_sources(artifact, root):
    """Called only after the ordinary builder verifies the support manifest bytes."""
    projection = {"title": artifact["title"], "email_subject": artifact.get("email_subject"),
        "artifact_sha256": digest(artifact), "approved_records": [f for f in artifact["support_manifest"]
            if f["role"] == "prior_records" and f["model_context"]]}
    text = canonical(projection).decode("utf-8")
    sources = {SUBJECT_SOURCE: {"text": text, "role": "manifest", "sha256": digest(text.encode("utf-8"))}}
    inventory = artifact.get("email_subject") or {}
    for update in inventory.get("updates", []):
        ref = update.get("short_title_record")
        if not ref:
            continue
        approved = next((f for f in projection["approved_records"]
            if f["path"] == ref["path"] and f["sha256"] == ref["sha256"]), None)
        if approved:
            path = contained(root, ref["path"])
            if not path.is_file() or file_hash(path) != ref["sha256"]:
                raise Hold("Approved short-title record missing or changed")
            # Read exact UTF-8 bytes so both trace and manifest byte hashes agree.
            sources["subject-record:" + ref["path"]] = {"text": path.read_bytes().decode("utf-8"),
                "role": "prior_records", "sha256": ref["sha256"]}
    return sources


def _source(sources, sid, role):
    source = sources.get(sid)
    if source is None:
        return None
    if (set(source) != {"text", "role", "sha256"} or source["role"] != role or
            digest(source["text"].encode("utf-8")) != source["sha256"]):
        raise ValueError("Subject source integrity/role mismatch")
    return json.loads(source["text"])


def subject_check(context, kind, actual=None):
    observed = {"rule_version": B6_VERSION, "actual_subject": actual,
        "profile_sha256": context.get("profile_sha256"), "expected_subject": None,
        "update_count": None, "short_title_provenance": []}
    def result(ok, reason):
        return ok, {**observed, "reason": reason}
    profiles = context.get("profiles", {})
    profile = profiles.get("email:subject", {})
    status = profile.get("status")
    if status == "TEST_ONLY" and kind != "DRILL":
        return result(False, "DRILL subject profile cannot qualify field use")
    if status not in ("adopted", "TEST_ONLY") or not context.get("profile_sha256"):
        return result(None, "Adopted subject profile/pin missing; hold for Will")
    if digest(profiles) != context["profile_sha256"]:
        return result(False, "Subject profile differs from exact standing pin")
    if status == "adopted" and context["profile_sha256"] != ADOPTED_PROFILE_SHA256:
        return result(False, "Subject profile is not the complete adopted r2 dictionary")
    sources = context.get("sources", {})
    manifest = _source(sources, SUBJECT_SOURCE, "manifest")
    if manifest is None:
        return result(None, "Explicit occurrence update inventory missing; hold for Will")
    observed["manifest_projection_sha256"] = sources[SUBJECT_SOURCE]["sha256"]
    observed["artifact_sha256"] = manifest["artifact_sha256"]
    title = manifest["title"]
    if title != context["title"]:
        return result(False, "Subject new-note title differs from approved manifest")
    inventory = manifest["email_subject"]
    if inventory is None:
        return result(None, "Explicit occurrence update inventory missing; hold for Will")
    if set(inventory) != {"updates"} or not isinstance(inventory["updates"], list):
        return result(False, "Malformed occurrence update inventory")
    updates = inventory["updates"]
    observed["update_count"] = len(updates)
    observed["updates"] = updates
    if len(updates) > 1:
        return result(None, "More than one earlier-note update; hold for Will")
    expected = title
    if updates:
        update = updates[0]
        if not update.get("work_id"):
            return result(None, "Updated-note identity unresolved; hold for Will")
        candidates = []
        inline = update.get("short_title")
        if inline and inline.get("value") and inline.get("approval_reference"):
            candidates.append(inline["value"])
            observed["short_title_provenance"].append({"work_id": update["work_id"],
                "value": inline["value"], "source_id": SUBJECT_SOURCE,
                "snapshot_sha256": sources[SUBJECT_SOURCE]["sha256"],
                "field": "email_subject.updates[0].short_title.value",
                "approval_reference": inline["approval_reference"]})
        ref = update.get("short_title_record")
        if ref:
            approved = any(f["path"] == ref["path"] and f["sha256"] == ref["sha256"]
                for f in manifest["approved_records"])
            sid = "subject-record:" + ref["path"]
            record = _source(sources, sid, "prior_records") if approved else None
            if record is None:
                return result(None, "Approved short-title record binding missing; hold for Will")
            if sources[sid]["sha256"] != ref["sha256"]:
                return result(False, "Short-title record hash differs from manifest")
            if (set(record) != {"work_id", "short_title", "approval_reference"} or
                    record["work_id"] != update["work_id"] or not record["short_title"] or
                    not record["approval_reference"]):
                return result(None, "Short-title approval/identity unresolved; hold for Will")
            candidates.append(record["short_title"])
            observed["short_title_provenance"].append({"work_id": record["work_id"],
                "value": record["short_title"], "source_id": sid, "snapshot_sha256": ref["sha256"],
                "field": "short_title", "approval_reference": record["approval_reference"]})
        if not candidates or len(set(candidates)) != 1:
            return result(None, "Approved short title missing, inferred or conflicting; hold for Will")
        expected += ", and an update to " + candidates[0]
    observed["expected_subject"] = expected
    return result(True if actual is None else actual == expected,
        "Approved exact subject" if actual is None or actual == expected else "Subject differs from approved B6 pattern")


def subject_instruction(context, kind):
    ok, observed = subject_check(context, kind)
    if ok is not True:
        raise Hold("B6 subject authority: " + observed["reason"])
    return {"rule": SUBJECT_RULE, **observed}
