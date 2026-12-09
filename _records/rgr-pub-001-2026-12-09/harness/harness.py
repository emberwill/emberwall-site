"""Plain standard-library CLI. No live provider/model transport is available."""
import argparse
import json
import subprocess
import sys
from pathlib import Path
from pubharness.core import ROOT, Hold, digest, instant, now, read_json, stamp, writable, write_json


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    s = sub.add_parser("init", help="create a private Run 0 development fixture and local bare origin")
    s.add_argument("--directory", required=True)
    s = sub.add_parser("preflight")
    s.add_argument("--directory", required=True)
    s.add_argument("--quarto")
    s.add_argument("--clock-verified", action="store_true")
    s.add_argument("--frozen-inventory", help="Will's later frozen executable inventory; absent remains unknown")
    s = sub.add_parser("drills")
    s.add_argument("--directory", default=str(ROOT / "work/drills-build"))
    s = sub.add_parser("release-standins")
    s.add_argument("--directory", required=True)
    s.add_argument("--test-clock", required=True, help="Explicit simulated instant; never evaluation")
    s = sub.add_parser("repair-archive-standin")
    s.add_argument("--directory", required=True)
    s.add_argument("--test-clock", required=True)
    s = sub.add_parser("derive")
    s.add_argument("--source", required=True)
    s.add_argument("--output", required=True)
    s.add_argument("--transforms", required=True)
    s.add_argument("--doi-inventory", required=True, help="JSON array of all allowed DOI strings")
    s.add_argument("--publishable-inventory", required=True, help="JSON map of publishable paths to proposed text")
    s = sub.add_parser("assemble", help="apply an exact supplied-text placement plan to a private clone")
    s.add_argument("--project", required=True)
    s.add_argument("--base", required=True)
    s.add_argument("--plan", required=True)
    s.add_argument("--scope", required=True, help="JSON allowed_paths/exempt_paths/preserved_paths/allowed_dois")
    s = sub.add_parser("render")
    s.add_argument("--project", required=True)
    s.add_argument("--derived", required=True)
    s.add_argument("--quarto")
    s.add_argument("--warning-allowlist", required=True)
    s = sub.add_parser("prepare-review", help="assemble the exact packet from observed T1 evidence; never approve")
    s.add_argument("--directory", required=True)
    s.add_argument("--evidence", required=True)
    s.add_argument("--summaries", required=True)
    s.add_argument("--pdf", required=True)
    s = sub.add_parser("time-start")
    s.add_argument("--directory", required=True)
    s.add_argument("--id", required=True)
    s.add_argument("--category", required=True)
    s.add_argument("--occurrence", required=True)
    s.add_argument("--work", required=True)
    s.add_argument("--scope", default="core")
    s.add_argument("--research", action="store_true")
    s.add_argument("--research-profile", choices=["RGR-PUB-001/research/G/1"])
    s.add_argument("--estimated", action="store_true")
    for command in ("time-stop", "time-totals", "review-start", "review-approve", "ratification-start", "ratify", "incident-start", "incident-stop"):
        s = sub.add_parser(command)
        s.add_argument("--directory", required=True)
        if command in ('time-stop', 'time-totals'):
            s.add_argument("--research-profile", choices=["RGR-PUB-001/research/G/1"])
        if command in ("review-approve", "ratify"):
            s.add_argument("--principal", required=True, choices=["Will"])
        if command == "review-approve":
            s.add_argument("--expires-at", required=True)
        if command == "ratify":
            s.add_argument("--record", required=True, help="JSON read-back, formation and per-discrepancy rulings")
    s = sub.add_parser("arrival")
    s.add_argument("--directory", required=True)
    s.add_argument("--prefill", required=True)
    s.add_argument("--answers", required=True)
    s.add_argument("--outcome-known", action="store_true")
    s = sub.add_parser("packet")
    s.add_argument("--directory", required=True)
    s.add_argument("--incident-id", required=True)
    s.add_argument("--evidence", required=True)
    s = sub.add_parser("shadow")
    s.add_argument("--directory", required=True)
    s.add_argument("--id", required=True)
    s.add_argument("--snapshot", required=True)
    s.add_argument("--request", required=True)
    s.add_argument("--evidence", required=True)
    s.add_argument("--snapshot-hash", required=True)
    s = sub.add_parser("seal-annotation")
    s.add_argument("--directory", required=True)
    s.add_argument("--id", required=True)
    s.add_argument("--labels", required=True)
    s = sub.add_parser("scoring-close")
    s.add_argument("--directory", required=True)
    s.add_argument("--scoring", required=True)
    s.add_argument("--incident-ids", required=True, help="JSON array")
    s.add_argument("--research-profile", choices=["RGR-PUB-001/research/G/1"])
    s = sub.add_parser("research-status", help="shared G research roll-up; no per-occurrence reset")
    s.add_argument("--directory", default=str(ROOT / 'records/research/G'))
    s.add_argument("--remaining", help="JSON remaining element inventory for cap-stop ordering")
    s = sub.add_parser("unseal")
    s.add_argument("--directory", required=True)
    s.add_argument("--category", choices=["annotator", "shadow"], required=True)
    s.add_argument("--id", required=True)
    s = sub.add_parser("test")
    for command in ("v03-fixture", "v03-mock-draft", "v03-check", "v03-drills", "v03-review-start", "v03-review-close", "v03-annotation-packet"):
        s = sub.add_parser(command)
        s.add_argument("--directory", required=True)
    s = sub.add_parser("v03-profiles")
    s.add_argument("--output", required=True)
    s = sub.add_parser("v03-review-packet")
    for field in ("directory", "pdf", "evidence", "summaries", "output"):
        s.add_argument("--" + field, required=True)
    s = sub.add_parser("v03-review-edit")
    s.add_argument("--directory", required=True)
    s.add_argument("--element", required=True)
    s.add_argument("--payload", required=True)
    s.add_argument("--trace", required=True)
    s.add_argument("--categories", required=True, help="JSON array file")
    s.add_argument("--material", choices=["yes", "no", "unknown"], required=True)
    s.add_argument("--reason", required=True)
    s = sub.add_parser("v03-review-decide")
    s.add_argument("--directory", required=True)
    s.add_argument("--element", required=True)
    s.add_argument("--disposition", choices=["accepted_as_is", "edited_by_will", "rejected"], required=True)
    s = sub.add_parser("v03-review-reopen")
    s.add_argument("--directory", required=True)
    s.add_argument("--new-store", required=True)
    s = sub.add_parser("v03-review-override")
    s.add_argument("--directory", required=True)
    s.add_argument("--element", required=True)
    s.add_argument("--before", required=True)
    s.add_argument("--after", required=True)
    s.add_argument("--reason", required=True)
    s = sub.add_parser("v03-release-observation")
    s.add_argument("--directory", required=True)
    s.add_argument("--element", required=True)
    s = sub.add_parser("v03-observe-later")
    s.add_argument("--directory", required=True)
    s.add_argument("--element", required=True)
    s.add_argument("--payload", required=True)
    s.add_argument("--surface", choices=["site", "zenodo", "email_archive"], required=True)
    s.add_argument("--categories", required=True)
    s.add_argument("--material", choices=["yes", "no", "unknown"], default="unknown")
    s = sub.add_parser("v03-report")
    for field in ("directory", "time-records", "judgments", "flags", "interruptions"):
        s.add_argument("--" + field, required=True)
    s.add_argument("--time-coverage", choices=["complete", "unknown"], default="unknown")
    s.add_argument("--observation-coverage", choices=["defined_snapshot_schedule_complete", "unknown"], default="unknown")
    s.add_argument("--f4-profile", choices=["RGR-PUB-001/F4/D37/1", "RGR-PUB-001/F4/D/1"])
    s.add_argument("--amendment-sha256", help="Exact adopted D hash; required with D profile")
    s.add_argument("--review-assistance", help="Hash-bound D review-assistance JSON; explicit no-agents record is allowed")
    s.add_argument("--review-pdf", action="append", default=[], help="Actual reviewed PDF path; repeat for multiple PDFs")
    return p


def main(args):
    if args.command == 'research-status':
        from pubharness.research_time_g import initialize, report
        initialize()
        return report(read_json(args.remaining) if args.remaining else ())
    if args.command.startswith("v03-"):
        from pubharness.commands_v03 import execute
        return execute(args)
    from pubharness.adaptation import human_command
    from pubharness.adapters import LocalGit, RecordedProviders, static_server
    from pubharness.development import prepare, run_drills
    from pubharness.ledger import HumanTime, SpendLedger, save_arrival, time_totals
    from pubharness.notices import LocalAlertChannel
    from pubharness.preflight import preflight
    from pubharness.records import assemble_packet, scoring_closure, seal, shadow, unseal
    if args.command == "init":
        manifest, _, topology = prepare(Path(args.directory), seed_git=True)
        return {"kind": "DEVELOPMENT", "directory": args.directory, "topology": topology, "manifest_sha256": digest(manifest)}
    if args.command == "test":
        return subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests", "-v"], cwd=ROOT).returncode
    if args.command == "drills":
        results = run_drills(args.directory)
        return {"kind": "DRILL", "count": len(results), "all_passed": all(r["assertions_passed"] for r in results)}
    if args.command == "derive":
        from pubharness.production import derive
        return derive(Path(args.source), Path(args.output), read_json(args.transforms), read_json(args.doi_inventory), read_json(args.publishable_inventory))
    if args.command == "assemble":
        from pubharness.assembly import assemble
        from pubharness.core import lock
        scope = read_json(args.scope)
        with lock(Path(args.project).parent / "assembly-lock"):
            return assemble(args.project, args.base, read_json(args.plan), **scope)
    if args.command == "render":
        from pubharness.production import render
        result = render(args.project, args.derived, args.quarto, read_json(args.warning_allowlist))
        write_json(Path(args.project) / "render-receipt.json", result)
        return result
    directory = writable(args.directory)
    if getattr(args, 'research_profile', None) and args.command in ('time-start', 'time-stop', 'time-totals'):
        from pubharness.research_time_g import SHARED, initialize, report, ALLOCATIONS
        initialize()
        directory = SHARED
        if args.command == 'time-start':
            if not args.research or args.scope != 'research' or args.category not in ALLOCATIONS:
                raise Hold('G timer requires research scope and an adopted category')
            if report()['stop']:
                raise Hold('Shared research cap reached; record remaining IDs and stop')
        elif args.command == 'time-totals':
            return report()
    if args.command == "prepare-review":
        from pubharness.approval import packet
        from pubharness.checks import evaluate
        from pubharness.release import PRECHECKS
        manifest = read_json(directory / "manifest.json")
        evidence = read_json(args.evidence)
        checks = [evaluate(cid, evidence.get(cid)) for cid in PRECHECKS]
        review_packet = packet(manifest, checks, read_json(args.summaries), Path(args.pdf))
        write_json(directory / "review-packet.json", review_packet, exclusive=True)
        return {"packet_sha256": digest(review_packet), "status": "green" if all(c["status"] == "pass" for c in checks) else "hold",
                "requires": "Will opens PDF, reviews packet, then review-start/review-approve"}
    if args.command == "preflight":
        topology = read_json(directory / "git-topology.json")
        result = preflight(read_json(directory / "manifest.json"), read_json(directory / "grant.json"), directory / "inputs",
            topology["executor"], SpendLedger(ROOT / "records/study-budget"), at=now(), quarto=args.quarto,
            git_adapter=LocalGit(topology["publisher"]), mock_providers=RecordedProviders(directory),
            alert_channel=LocalAlertChannel(directory), clock_verified=args.clock_verified, development=True,
            frozen_inventory=read_json(args.frozen_inventory) if args.frozen_inventory else None)
        write_json(directory / "preflight.json", result)
        return result
    if args.command in ("release-standins", "repair-archive-standin"):
        # Requires an existing packet/token. It NEVER creates a review or token.
        from pubharness.adaptation import load_release
        engine = load_release(directory, args.test_clock)
        with static_server(directory / "_site") as url:
            original = engine.verifier
            from pubharness.adapters import probe_local_pages
            engine.verifier = lambda action: {"urls": probe_local_pages(url, engine.manifest["outputs"])} if action == "main" else original(action)
            result = engine.run() if args.command == "release-standins" else engine.repair_archive()
        write_json(directory / "release-result.json", result)
        return result
    if args.command == "time-start":
        return HumanTime(directory).start(args.id, args.category, args.occurrence, args.work,
            research=args.research, scope=args.scope, estimated=args.estimated)
    if args.command == "time-stop":
        return HumanTime(directory).stop()
    if args.command == "time-totals":
        return time_totals(directory)
    if args.command in ("review-start", "review-approve", "ratification-start", "ratify", "incident-start", "incident-stop"):
        return human_command(args)
    if args.command == "arrival":
        return save_arrival(directory, read_json(args.prefill), read_json(args.answers), args.outcome_known)
    if args.command == "packet":
        return assemble_packet(directory, args.incident_id, read_json(args.evidence))
    if args.command == "shadow":
        return shadow(directory, args.id, read_json(args.snapshot), read_json(args.request), read_json(args.evidence), args.snapshot_hash)
    if args.command == "seal-annotation":
        return seal(directory, "annotator", args.id, read_json(args.labels))
    if args.command == "scoring-close":
        return scoring_closure(directory, args.scoring, read_json(args.incident_ids),
                               research_profile=args.research_profile)
    if args.command == "unseal":
        return unseal(directory, args.category, args.id)
    raise ValueError("Unknown command")


if __name__ == "__main__":
    try:
        result = main(parser().parse_args())
        if isinstance(result, int):
            raise SystemExit(result)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        if result.get("status") == "hold" or result.get("state", "").startswith("held"):
            raise SystemExit(2)
    except (Hold, ValueError, FileNotFoundError) as exc:
        # No raw transport envelopes/environment or credentials printed.
        print(json.dumps({"state": "hold", "reason": str(exc)}, ensure_ascii=False))
        raise SystemExit(2)
