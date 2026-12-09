import hmac
import secrets
from .core import ROOT, Hold, canonical, digest, instant, stamp, write_json
from .schema import load, validate


def packet(manifest, checks, summaries, pdf_path):
    # A review packet retains failures/unknowns, never converts them to green.
    return {"kind": manifest["kind"], "manifest_sha256": digest(manifest), "checks": checks,
            "pdf_preview": str(pdf_path), "summaries": summaries,
            "residual_c09": [c["observed"] for c in checks if c["check_id"] == "C09"],
            "human_review_required": "Will must open the PDF and review identity, wording, metadata, and email"}


def key(path):
    from .core import writable
    path = writable(path)
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as handle:
            handle.write(secrets.token_bytes(32))
    return path.read_bytes()


def issue_token(manifest, review_packet, review, signing_key, expires_at):
    from .checks import evaluate
    if review_packet["manifest_sha256"] != digest(manifest):
        raise Hold("Review packet belongs to a different release")
    if manifest.get("schema_version") == "0.3.0-dev":
        required = {"C28", "C29", "C30", "C31", "C32", "C33"}
        if manifest.get("stage") != "release" or not required.issubset({c["check_id"] for c in review_packet["checks"]}):
            raise Hold("V0.3 approval requires the final release view and all applicable drafting/review checks")
    if any(c["status"] != "pass" for c in review_packet["checks"]):
        raise Hold("T1 checks are not all green")
    if evaluate("C16b", review)["status"] != "pass" or review["packet_sha256"] != digest(review_packet):
        raise Hold("Missing exact-packet principal review")
    token = {"type": "approved_for_window", "kind": manifest["kind"], "principal": "Will",
             "manifest_sha256": digest(manifest), "packet_sha256": digest(review_packet),
             "issued_at": review["ended_at"], "expires_at": expires_at, "review_id": review["review_id"]}
    token["signature"] = hmac.digest(signing_key, canonical(token), "sha256").hex()
    return token


def verify_token(token, manifest, review_packet, signing_key, at):
    if validate(token, load("approval-token")):
        return False
    unsigned = {k: v for k, v in token.items() if k != "signature"}
    try:
        return (hmac.compare_digest(token["signature"], hmac.digest(signing_key, canonical(unsigned), "sha256").hex())
                and token["manifest_sha256"] == digest(manifest) == review_packet["manifest_sha256"]
                and token["packet_sha256"] == digest(review_packet) and token["kind"] == manifest["kind"]
                and instant(token["issued_at"]) <= at < instant(token["expires_at"]))
    except (ValueError, TypeError):
        return False
