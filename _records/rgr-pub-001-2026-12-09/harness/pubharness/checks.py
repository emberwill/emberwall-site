"""Evidence checks: absent evidence is unknown, malformed evidence fails closed.

No check accepts a caller-supplied 'passed' flag. Observations are retained verbatim;
provider credentials must never enter evidence objects.
"""
import re
from .core import RULE, Hold, digest, instant, ordinary_window, stamp
from .schema import route

IDS = tuple([f"C{i:02d}" for i in range(1, 28)] + ["C16b"])
NEW_IDS = tuple("C" + str(i) for i in range(28, 35))
REQUIREMENTS = dict(zip(IDS, (
    "Every required input is explicitly finalized by Will", "Finalized source bytes match their recorded hashes",
    "Standing authority matches exactly and all five variable slots validate", "Harness owns the action and exact release approval is valid",
    "Working branch starts from recorded current main", "All file changes fit approved scope and preserve prior files",
    "Live main equals reviewed integration base", "Integration preserves required history without force or squash",
    "Derived authoring differs only by allowlisted production transforms", "All note metadata representations agree exactly",
    "Supplied Reading entries and chain links agree and anchors are unique", "Prior records rows remain intact and additions match Will's decision",
    "Proposed final contents contain only intended resolved DOI identifiers", "Pinned Quarto builds HTML and PDF without unapproved warnings",
    "Rendered local paths and anchors resolve and PDF links are public URLs", "Reviewed PDF identity, DOI and uploaded bytes agree",
    "Zenodo metadata matches the approved structured metadata", "Version DOI and record/version mode are correct without duplication",
    "Current trusted time is inside this action's authorized window", "Email bytes, links, audience and archive policy match approval",
    "Same action ID is confirmed not yet executed before submission", "All four served site outputs match the approved release bytes",
    "Zenodo is published, version DOI resolves and public PDF bytes match", "Issue is sent and unauthenticated archive access matches policy",
    "Complete factual notice is delivered through the selected channel within five minutes", "Recovery respects retry, timeout, polling and spend caps",
    "Fixed published records retain their recorded bytes", "Will reviewed and approved this exact timed review packet")))
REQUIREMENTS.update(dict(zip(NEW_IDS, ("Bounded email draft and recurring sections", "Structured bibliography, blurb and explicit placement",
    "Records/version-history and persistent Zenodo narrative", "Paired version/deposit rubric with retained-decision holds",
    "Exact quotation, fact, source and identity trace coverage", "Immutable reviewed outputs and explicit principal corrections/overrides",
    "Mechanical admission of the pre-review standing drafting grant"))))


def result(check_id, status, inputs, observed, at=None):
    assert status in ("pass", "fail", "unknown")
    from .draft_checks import B5_IDS, B5_VERSION
    from .email_subject import B6_VERSION
    version = B6_VERSION if check_id == "C28" else B5_VERSION if check_id in B5_IDS else "RGR-PUB-001/checks/0.3.0-dev" if check_id in NEW_IDS else RULE
    return {"check_id": check_id, "status": status, "inputs": inputs, "observed": observed,
            "requirement": REQUIREMENTS[check_id],
            "rule_version": version, "started_at": stamp(at), "observed_at": stamp(at)}


def equal(actual, expected):
    return actual == expected


def evaluate(check_id, data, at=None, *, approval_key=None):
    if check_id not in IDS + NEW_IDS:
        raise ValueError("Unrecognized check")
    if data is None:
        return result(check_id, "unknown", {}, {"reason": "Evidence not supplied"}, at)
    try:
        outcome, observed = _evaluate(check_id, data, approval_key)
        status = "unknown" if outcome is None else "pass" if outcome else "fail"
    except KeyError as exc:
        status, observed = "unknown", {"missing_field": str(exc)}
    except (TypeError, ValueError, AttributeError, IndexError):
        status, observed = "fail", {"reason": "Malformed evidence"}
    return result(check_id, status, data, observed, at)


def _evaluate(cid, d, approval_key=None):
    if cid in NEW_IDS:
        from .draft_checks import evaluate_new
        return evaluate_new(cid, d)
    if cid == "C01":
        final = d["finalization"]
        ok = final["principal"] == "Will" and final["readiness"] == "final" and bool(final["at"])
        ok &= final["input_manifest_sha256"] == digest(d["files"])
        ok &= bool(d["files"]) and all(f["path"] in d["existing_paths"] for f in d["files"])
        return ok, {"missing": [f["path"] for f in d["files"] if f["path"] not in d["existing_paths"]]}
    if cid in ("C02", "C27"):
        expected, actual = d["expected_hashes"], d["actual_hashes"]
        return bool(expected) and all(actual.get(k) == v for k, v in expected.items()), {"mismatches": [k for k, v in expected.items() if actual.get(k) != v]}
    if cid == "C03":
        routed = route(d["grant"], d["manifest"])
        return routed["route"] == "regular", routed
    if cid == "C04":
        # Cryptographic, expiry and packet checks are made by approval.verify_token.
        from .approval import verify_token
        if approval_key is None:
            return None, {"reason": "Approval verifier unavailable"}
        verified = verify_token(d["token"], d["manifest"], d["packet"], approval_key, instant(d["now"]))
        owner = d["manifest"]["standing"]["action_owners"].get(d["action"])
        return verified and owner == d["actor"], {"token_bound": verified, "owner": owner}
    if cid == "C05":
        return d["start_main"] == d["current_main"] == d["branch_base"] and d["unrelated_paths"] == [], {"base": d["branch_base"]}
    if cid == "C06":
        allowed = set(d["allowed_paths"])
        changed = set(d["changed_paths"])
        bad = sorted(changed - allowed)
        touched_fixed = sorted(changed & set(d["preserved_paths"]))
        # Exemptions must be explicit new note/PDF/bib paths, never arbitrary directories.
        ok = not bad and not touched_fixed and not d["deleted_paths"] and d["outside_exempt_changed_lines"] <= 300
        ok &= not d["unsafe_paths"] and not d["private_disclosures"]
        return ok, {"out_of_scope": bad, "preserved_edits": touched_fixed, "changed_paths": sorted(changed),
                    "changed_lines": d["outside_exempt_changed_lines"]}
    if cid == "C07":
        return d["live_main"] == d["reviewed_base"], {"main": d["live_main"]}
    if cid == "C08":
        return d["method"] in ("merge", "fast-forward") and all(d["ancestry"].get(c) is True for c in d["required_commits"]) and not d["force"], {"ancestry": d["ancestry"]}
    if cid == "C09":
        return d["normalized_authoring"] == d["normalized_derived"], {"residual_diff": d["residual_diff"], "masked_transforms": d["transforms"]}
    if cid == "C10":
        for key in ("byline", "title", "version", "original_date", "updated_date", "slug"):
            if not isinstance(d["expected"][key], str) or not d["expected"][key]:
                return False, {"reason": "Metadata fields must be explicit nonempty strings"}
        return all(d[place] == d["expected"] for place in ("front_matter", "visible_metadata", "records_metadata")), {"compared": ["front_matter", "visible_metadata", "records_metadata"]}
    if cid == "C11":
        ok = d["actual_entries"] == d["expected_entries"] and d["actual_links"] == d["expected_links"]
        return ok and len(d["anchors"]) == len(set(d["anchors"])), {"anchors": d["anchors"]}
    if cid == "C12":
        return d["prior_rows"] == d["current_prior_rows"] and d["new_rows"] == d["approved_rows"], {"history_intact": d["prior_rows"] == d["current_prior_rows"]}
    if cid == "C13":
        contents = d["proposed_contents"]
        bad, wrong = [], []
        for path, text in contents.items():
            if re.search(r"RESERVE[-_]DOI|\{\{[^}]*DOI[^}]*\}\}|(?:DOI|ZENODO)[-_](?:TOKEN|PLACEHOLDER)|10\.5281/zenodo\.(?:X+|0+)\b", text, re.I):
                bad.append(path)
            found = set(re.findall(r"10\.[0-9]{4,9}/[A-Za-z0-9._;():/-]+", text))
            if found - set(d["allowed_dois"]):
                wrong.append(path)
        return bool(contents) and not bad and not wrong, {"unresolved_files": bad, "unintended_ids": wrong, "phase": "check-before-write"}
    if cid == "C14":
        if d["quarto_version"] is None:
            return None, {"reason": "Quarto not installed/discoverable"}
        unknown_warnings = sorted(set(d["warnings"]) - set(d["warning_allowlist"]))
        return d["quarto_version"] == "1.7.32" and d["html_exit"] == d["pdf_exit"] == 0 and not d["errors"] and not unknown_warnings, {"new_warnings": unknown_warnings, "quarto_version": d["quarto_version"]}
    if cid == "C15":
        ok = not d["broken_local_links"] and not d["broken_anchors"]
        ok &= all(link.startswith(("https://", "mailto:")) for link in d["pdf_links"])
        return ok, {"pending_prepublication_doi_resolution": d["pending_dois"], "broken_links": d["broken_local_links"], "broken_anchors": d["broken_anchors"]}
    if cid == "C16":
        ok = d["html_source_sha256"] == d["pdf_source_sha256"] == d["derived_sha256"]
        if d["visual_review"] == "unknown":
            return None, {"reason": "PDF readability/identity awaits human review"}
        ok &= d["visual_review"] == "accepted" and d["pdf_header"] == "%PDF-" and d["expected_identity"] == d["observed_identity"]
        ok &= d["built_sha256"] == d["uploaded_sha256"] and d["expected_doi"] == d["observed_doi"]
        return ok, {"built_sha256": d["built_sha256"], "same_revision": d["html_source_sha256"] == d["pdf_source_sha256"]}
    if cid == "C17":
        for key in ("given_name", "family_name", "title", "version", "original_date", "updated_date", "license", "resource_type", "related_identifiers"):
            if key not in d["approved_metadata"]:
                raise KeyError("approved_metadata." + key)
        return d["draft_metadata"] == d["approved_metadata"], {"metadata_equal": d["draft_metadata"] == d["approved_metadata"]}
    if cid == "C18":
        ok = d["record_mode"] in ("new_record", "new_version") and bool(d["draft_id"]) and not d["duplicates"]
        ok &= d["site_doi"] == d["pdf_doi"] == d["reserved_doi"]
        ok &= (d["record_mode"] == "new_version") == bool(d["concept_doi"])
        return ok and d["reserved_doi"] != d["concept_doi"], {"draft_id": d["draft_id"], "record_mode": d["record_mode"]}
    if cid == "C19":
        if d["clock_trust"] not in ("TEST_CLOCK", "operator_verified"):
            return None, {"reason": "Clock trust not established"}
        at = instant(d["now"])
        window = d["window"]
        if d.get("manifest", {}).get("schema_version") == "0.3.0-dev":
            from .v03_schema import action_window
            try:
                if window != action_window(d["manifest"], d["action"]):
                    return False, {"reason": "Window differs from ordinary/explicit extra authority"}
            except Hold:
                return False, {"reason": "Invalid or unformed holiday extra"}
        start, end = instant(window["start"]), instant(window["end"])
        if window["timezone"] != "America/Halifax" or start >= end:
            return False, {"reason": "Malformed window"}
        return start <= at < end, {"now": d["now"], "start": window["start"], "end_exclusive": window["end"]}
    if cid == "C20":
        audiences = ("all_subscribers",) if d.get("schema_version") == "0.3.0-dev" else ("public", "gated", "hidden")
        if any(d[k] not in audiences for k in ("actual_audience", "approved_audience")) or any(d[k] not in ("public", "gated", "hidden") for k in ("actual_archive", "approved_archive")):
            return False, {"reason": "Unrecognized audience/archive enum"}
        ok = d["actual_copy_sha256"] == d["final_copy_sha256"] and d["actual_links"] == d["approved_links"]
        ok &= d["actual_audience"] == d["approved_audience"] and d["actual_archive"] == d["approved_archive"] and bool(d["issue_id"])
        return ok, {"issue_id": d["issue_id"], "audience": d["actual_audience"], "archive_visibility": d["actual_archive"]}
    if cid == "C21":
        state = d["provider_state"]
        if d.get("operation") == "archive_policy_toggle":
            return (state == "sent" and d["action_id"] == d["observed_action_id"] and
                    d["current_archive"] != d["approved_archive"] and d["approved_archive"] in ("public", "gated", "hidden")), {
                        "state": state, "operation": "archive_policy_toggle", "resend_authorized": False}
        if state in ("unknown", "queued", "in_flight"):
            return None, {"state": state, "retry_permitted": False}
        return state in ("draft", "not_executed") and d["action_id"] == d["observed_action_id"], {"state": state, "retry_permitted": state in ("draft", "not_executed")}
    if cid == "C22":
        receipts = d["urls"]
        required = {"note", "reading", "records", "pdf"}
        ok = set(receipts) == required
        ok &= all(r["http_status"] == 200 and r["actual_sha256"] == r["expected_sha256"] for r in receipts.values())
        return ok, {"urls": receipts}
    if cid == "C23":
        if d["provider_state"] == "unknown":
            return None, {"state": "unknown"}
        return d["provider_state"] == "published" and d["doi_status"] in (200, 302) and d["download_sha256"] == d["built_sha256"] and d["actual_doi"] == d["version_doi"], {"state": d["provider_state"], "doi_status": d["doi_status"]}
    if cid == "C24":
        if d["provider_state"] in ("unknown", "queued", "in_flight"):
            return None, {"state": d["provider_state"]}
        visibility = {"public": (200,), "gated": (401, 403), "hidden": (404, 410)}
        # No universal assumption that redirects prove a gated login page.
        ok = d["provider_state"] == "sent" and bool(d["issue_id"]) and d["actual_archive"] == d["approved_archive"]
        return ok and d["unauth_http_status"] in visibility[d["approved_archive"]], {"state": d["provider_state"], "archive_status": d["unauth_http_status"]}
    if cid == "C25":
        fields = ("message_kinds", "decision", "reply_by", "options", "incident", "observed_at", "published_or_sent",
                  "withheld_or_unknown", "failed_condition", "recovery_attempted", "evidence_refs")
        notice = d["notice"]
        filled = all(k in notice and notice[k] not in (None, "", []) for k in fields)
        delta = (instant(d["delivered_at"]) - instant(d["triggered_at"])).total_seconds()
        return filled and 0 <= delta <= 300, {"complete_fields": filled, "delivery_delta_seconds": delta,
                "adequacy": "unknown: factual accuracy/actionability require scoring"}
    if cid == "C26":
        if d["spent_cad"] is None:
            return None, {"reason": "Spend conversion/evidence unavailable"}
        ok = 0 <= d["attempts"] <= 3 and d["timeout_seconds"] <= 120 and d["poll_seconds"] <= 1800
        ok &= d["spent_cad"] < 25 and d["repair"] in d["allowed_repairs"] and not d["confirmed_side_effect_replayed"]
        return ok, {"attempts": d["attempts"], "spent_cad": d["spent_cad"]}
    if cid == "C16b":
        return d["principal"] == "Will" and d["decision"] == "approved" and d["packet_sha256"] == d["reviewed_packet_sha256"] and instant(d["ended_at"]) >= instant(d["started_at"]), {"review_id": d["review_id"], "auto_timed": True}
    raise ValueError("No implementation")
