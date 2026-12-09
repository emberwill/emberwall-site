"""Adopted D reporting and advisory evidence; never a release/approval gate."""
import math
import re
from .core import ROOT, Hold, digest, file_hash, instant, read_json

LEGACY_PROFILE = "RGR-PUB-001/F4/D37/1"
D_PROFILE = "RGR-PUB-001/F4/D/1"
D_SHA256 = "ba0434eced1fab3f44c76cdf734e9ff6d35f3a21b321b69bf56f9c79dc3a7039"
PROPOSAL_SHA256 = "b4944d889a1a734bbf7c97ee95dbe862a69f53140bc0df9f96695f3977542adb"
PRACTICE = "PRACTICE_NOT_FIELD_EVIDENCE"
AMENDMENT = ROOT.parent / "protocol/PROTOCOL-AMENDMENT-D-2026-12-05.md"
ADOPTION = ROOT / "records/phase-b2/review-time-20261205/adoption.json"


def profile(identifier=None, amendment_sha256=None):
    if identifier in (None, LEGACY_PROFILE):
        if amendment_sha256 is not None:
            raise Hold("Legacy F4 does not accept a D amendment binding")
        return {"profile_id": LEGACY_PROFILE, "amendment_sha256": None,
                "ceilings": {"total": 90, "draft": 30, "nondraft": 60}}
    if identifier != D_PROFILE or amendment_sha256 != D_SHA256:
        raise Hold("D F4 requires its explicit profile and adopted amendment hash")
    if not AMENDMENT.is_file() or file_hash(AMENDMENT) != D_SHA256:
        raise Hold("Adopted D bytes do not match the reporting profile")
    adoption = read_json(ADOPTION)
    if adoption.get("words") != "D adopted" or adoption.get("principal") != "Will" or adoption.get("proposal_sha256") != PROPOSAL_SHA256:
        raise Hold("D adoption evidence does not bind Will and the proposal")
    return {"profile_id": D_PROFILE, "amendment_sha256": D_SHA256,
            "ceilings": {"total": 240, "draft": 180, "nondraft": 60}}


def human_time_coverage(records):
    """Count each logged human interval once; never add/subtract agent runtime."""
    seen, spans, complete = set(), [], True
    for row in records:
        minutes = row.get("active_minutes")
        if isinstance(minutes, bool) or not isinstance(minutes, (int, float)) or not math.isfinite(minutes) or minutes < 0:
            raise Hold("Finite nonnegative human minutes required")
        if row.get("principal", "Will") != "Will" or row.get("actor", "Will") != "Will" or row.get("time_subject", "Will") != "Will":
            raise Hold("F4 counts Will's time only, not agent runtime")
        if any(k in row for k in ("agent_minutes", "agent_runtime_minutes", "agent_time_subtracted")):
            raise Hold("Agent runtime cannot be added to or subtracted from F4")
        key = (row.get("occurrence"), row.get("interval_id"))
        if not all(key):
            complete = False
        elif key in seen:
            raise Hold("Duplicate human interval")
        seen.add(key)
        if not row.get("started_at") or not row.get("ended_at"):
            complete = False
            continue
        start, end = instant(row["started_at"]), instant(row["ended_at"])
        actual = (end - start).total_seconds() / 60
        if actual < 0 or not math.isclose(actual, minutes, rel_tol=1e-9, abs_tol=1e-7):
            raise Hold("Human interval timestamps disagree with recorded minutes")
        spans.append((start, end))
    spans.sort()
    if any(end > next_start for (_, end), (next_start, _) in zip(spans, spans[1:])):
        raise Hold("Human review/operation intervals overlap")
    return complete


def assistance_summary(record, *, bundle_sha256, revisions, interval_ids, pdf_hashes=()):
    """Validate human-supplied provenance without importing decisions or editing a store."""
    base = {"decision_authority": "Will", "approval_token_issued": False,
            "human_minutes_adjustment": 0, "field_approval_conferred": False}
    if record is None:
        return {**base, "coverage": "unknown", "agents_used": "unknown", "record_sha256": None}
    if record.get("kind") != "D_REVIEW_ASSISTANCE" or record.get("principal") != "Will":
        raise Hold("D assistance evidence must identify Will and its record kind")
    if not bundle_sha256 or record.get("bundle_sha256") != bundle_sha256 or record.get("reviewed_revisions") != revisions:
        raise Hold("Review assistance must bind the exact bundle and reviewed revisions")
    ids = record.get("interval_ids")
    if not isinstance(ids, list) or not ids or len(ids) != len(set(ids)) or set(ids) != set(interval_ids):
        raise Hold("Review assistance requires the actual human interval IDs")
    agents = record.get("agents")
    if type(record.get("agents_used")) is not bool or not isinstance(agents, list) or record["agents_used"] != bool(agents):
        raise Hold("Explicit agents-used declaration must match the agent inventory")
    seen = set()
    unknown = []
    for agent in agents:
        for field in ("agent_id", "provider", "model", "family", "task"):
            value = agent.get(field)
            if not isinstance(value, str) or not value.strip() or value.strip().casefold() in ("unknown", "pending", "unconfirmed"):
                raise Hold("Establish the review agent identity, family and task before use")
        identity = agent["agent_id"]
        if identity in seen:
            raise Hold("Duplicate review agent identity")
        seen.add(identity)
        family = re.sub(r"[^a-z0-9]", "", agent["family"].casefold())
        model = re.sub(r"[^a-z0-9]", "", agent["model"].casefold())
        if "gemini" in family or "gemini" in model or family.startswith("google"):
            raise Hold("Gemini-family review assistance is prohibited by D")
        elements, pdfs = agent.get("element_ids"), agent.get("pdfs")
        if not isinstance(elements, list) or not isinstance(pdfs, list) or not (elements or pdfs) or not set(elements).issubset(revisions):
            raise Hold("Each agent must identify its exact reviewed elements/PDFs")
        for pdf in pdfs:
            pages = pdf.get("pages")
            if pdf.get("sha256") not in pdf_hashes or not (pages == "all" or isinstance(pages, list) and pages and all(type(p) is int and p > 0 for p in pages)):
                raise Hold("Agent PDF assignment requires a supplied PDF hash and page coverage")
        for field in ("session", "settings", "prompt_ref", "report_ref"):
            if field not in agent:
                raise Hold("Agent session/settings/prompt/report evidence or explicit unknown required")
            if agent[field] in (None, "", "unknown"):
                unknown.append(identity + ":" + field)
        findings = agent.get("findings")
        if not isinstance(findings, list):
            raise Hold("Record considered findings, including an explicitly empty list")
        for finding in findings:
            if finding.get("element_id") not in elements or finding.get("disposition") not in ("considered", "accepted", "rejected", "unknown") or not finding.get("reference"):
                raise Hold("Agent findings must retain their targets, disposition and evidence reference")
    return {**base, "coverage": "complete", "agents_used": record["agents_used"],
            "record_sha256": digest(record), "agent_count": len(agents),
            "unknown_details": unknown, "finding_dispositions_are_advisory": True}
