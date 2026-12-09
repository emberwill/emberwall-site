"""Human workflow and durable stand-in resume glue."""
from pathlib import Path
from .approval import issue_token, key
from .core import Hold, digest, file_hash, instant, read_json, stamp, writable, write_json
from .ledger import HumanTime
from .schema import load, validate


def human_command(args):
    directory = writable(args.directory)
    timer = HumanTime(directory / "time")
    if args.command.endswith("-start"):
        work = args.command.removesuffix("-start")
        return timer.start(work, "publication_operation_repair" if work == "incident" else "publication_review_decisions",
                           directory.name, work, scope="formation" if work == "ratification" else "core")
    if args.command == "incident-stop":
        return timer.stop()
    active = read_json(directory / "time/active-interval.json")
    required = "review" if args.command == "review-approve" else "ratification"
    if active["work"] != required:
        raise Hold("Start the matching timed human workflow first")
    if args.command == "review-approve":
        review_packet = read_json(directory / "review-packet.json")
        manifest = read_json(directory / "manifest.json")
        review = {"principal": "Will", "decision": "approved", "packet_sha256": digest(review_packet),
                  "reviewed_packet_sha256": digest(review_packet), "review_id": active["interval_id"] + ":" + active["started_at"],
                  "started_at": active["started_at"], "ended_at": stamp()}
        token = issue_token(manifest, review_packet, review, key(directory / "approval.key"), args.expires_at)
        timer.stop()
        write_json(directory / "review.json", review)
        write_json(directory / "token.json", token)
        return {"approved": True, "manifest_sha256": token["manifest_sha256"], "token_file": str(directory / "token.json")}
    if args.command == "ratify":
        ruling = read_json(args.record)
        if not ruling.get("read_back") or ruling.get("principal") != "Will" or ruling.get("formation_status") != "complete":
            raise Hold("Completed formation, read-back, and principal ruling required")
        if any(r.get("ruling") not in ("adopt", "reject", "resolved") for r in ruling.get("discrepancies", [])):
            raise Hold("Unresolved discrepancy")
        grant = read_json(directory / "grant.json")
        if ruling.get("grant_sha256") != digest(grant):
            raise Hold("Ruling must bind exact grant proposal")
        grant["ratification"] = {"principal": "Will", "at": stamp(), "record_id": ruling["record_id"]}
        if validate(grant, load("standing-grant")):
            raise Hold("Grant format invalid")
        timer.stop()
        write_json(directory / "ratification-record.json", ruling, exclusive=True)
        write_json(directory / "ratified-grant.json", grant, exclusive=True)
        return {"ratified_grant_sha256": digest(grant)}
    raise ValueError("Unknown human command")


def load_release(directory, clock_value):
    from .adapters import LocalGit, RecordedProviders
    from .development import evidence
    from .release import Release, TestClock
    directory = writable(directory)
    manifest = read_json(directory / "manifest.json")
    if manifest["kind"] not in ("DRILL", "DEVELOPMENT"):
        raise Hold("Stand-ins only")
    grant = read_json(directory / "grant.json")
    review_packet, token = read_json(directory / "review-packet.json"), read_json(directory / "token.json")
    provider = RecordedProviders(directory)
    topology = read_json(directory / "git-topology.json")
    local_git = LocalGit(topology["publisher"])
    from .core import git
    release_commit = git(topology["publisher"], "rev-parse", "HEAD")
    base = review_packet["summaries"]["reviewed_base"]
    def verifier(action):
        value = provider.read()
        pdf_hash = file_hash(directory / "_site/note.pdf")
        doi = manifest["variables"]["zenodo_metadata"]["reserved_doi"]
        if action == "zenodo":
            return {"provider_state": value["states"][action], "doi_status": 200, "download_sha256": pdf_hash,
                    "built_sha256": pdf_hash, "actual_doi": doi, "version_doi": doi}
        if action == "email":
            archive = value["archive"]
            return {"provider_state": value["states"][action], "issue_id": "DRILL-E1", "actual_archive": archive,
                    "approved_archive": manifest["variables"]["email_policy"]["archive_visibility"],
                    "unauth_http_status": {"public": 200, "gated": 403, "hidden": 404}[archive]}
        return None
    return Release(directory / "release", manifest, grant, review_packet, token, key(directory / "approval.key"), provider,
                   TestClock(clock_value), lambda: evidence(manifest, grant, directory, base), verifier, local_git,
                   release_commit, directory / "service-state")
