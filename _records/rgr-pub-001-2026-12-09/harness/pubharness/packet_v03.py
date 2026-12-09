"""One local review view with exact PDF, drafts, evidence and all machine flags."""
from .core import Hold, digest, file_hash, read_json, write_json
from .checks import evaluate
from .drafting import check_store
from .release import PRECHECKS


def review_packet(manifest, store, context, pdf, evidence, summaries):
    from pathlib import Path
    pdf = Path(pdf)
    if not pdf.is_file():
        raise Hold("Openable exact PDF is required for the review packet")
    approved = manifest["stage"] == "release"
    checks = [evaluate(cid, evidence.get(cid)) for cid in PRECHECKS]
    checks += check_store(manifest, store, context, approved=approved)
    elements = []
    for eid, state in store.state().items():
        elements.append({"element_id": eid, "plan": state["plan"],
            "executor_revisions": [{"revision": d["revision"], "snapshot": store.snapshot(d["revision"])} for d in state["drafts"]],
            "review_edits": [{"event": e, "snapshot": store.snapshot(e["revision"])} for e in state["review_edits"]],
            "review": state.get("review"), "overrides": state["overrides"], "observations": state["observations"]})
    return {"kind": manifest["kind"], "manifest_sha256": digest(manifest), "stage": manifest["stage"], "checks": checks,
        "pdf_preview": str(pdf.resolve()), "pdf_sha256": file_hash(pdf), "summaries": summaries,
        "source_evidence": context["sources"], "rubric_evidence": context["rubric_evidence"],
        "placements": context["placements"], "elements": elements,
        "residual_c09": [c["observed"] for c in checks if c["check_id"] == "C09"],
        "human_review_required": "Will opens PDF and reviews every first/handoff/edited output, trace, placement, rubric, policy and flag; local records are not ratification"}
