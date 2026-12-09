from pathlib import Path
from .core import Hold, contained, read_json, write_json, digest, file_hash, writable


def execute(args):
    from .development_v03 import prepare, run_drills
    from .drafting import check_store, context_from_inputs
    from .profiles import inventory
    from .review import ReviewStore
    if args.command == "v03-profiles":
        value = inventory()
        write_json(args.output, value)
        return {"counter_version": value["counter_version"], "profile_sha256": value["profile_sha256"], "unconfirmed": value["unconfirmed"]}
    directory = Path(args.directory)
    if args.command == "v03-fixture":
        m, g, request, support, payloads = prepare(directory)
        return {"kind": "DRILL", "manifest": str(directory / "manifest-v03.json"), "production_enabled": False}
    if args.command == "v03-drills":
        result = run_drills(directory)
        return {"kind": "DRILL", "count": len(result), "all_passed": all(r["assertions_passed"] for r in result)}
    manifest = read_json(directory / "manifest-v03.json")
    active_path = directory / "active-review.json"
    store_path = contained(directory, read_json(active_path)["relative_store"]) if active_path.exists() else directory / "review"
    store = ReviewStore(store_path, manifest["variables"]["structured_site_update"]["elements"], kind=manifest["kind"])
    if args.command == "v03-review-start":
        return store.begin(manifest["variables"]["schedule"]["occurrence_id"])
    if args.command == "v03-review-edit":
        revision = store.edit(args.element, read_json(args.payload), read_json(args.categories), args.material, reason=args.reason, trace_data=read_json(args.trace))
        support = read_json(directory / "inputs/support.json")
        context = context_from_inputs(manifest, directory / "inputs", support)
        from .drafting import check_element
        element = next(e for e in manifest["variables"]["structured_site_update"]["elements"] if e["element_id"] == args.element)
        receipts = check_element(element, store.snapshot(revision), context, manifest["kind"])
        store.record_review_checks(args.element, revision, receipts)
        return {"element_id": args.element, "Will_authored_revision": revision, "checks": [{"id": c["check_id"], "status": c["status"]} for c in receipts]}
    if args.command == "v03-review-decide":
        return store.decide(args.element, args.disposition)
    if args.command == "v03-review-reopen":
        destination = contained(directory, args.new_store)
        other = store.reopen(destination, manifest["variables"]["schedule"]["occurrence_id"])
        write_json(active_path, {"relative_store": destination.relative_to(directory.resolve()).as_posix()})
        return {"new_review_store": str(other.directory), "token_issued": False, "prior_review_preserved": True}
    if args.command == "v03-review-override":
        return store.override(args.element, "length", args.before, args.after, args.reason)
    if args.command == "v03-review-close":
        store.close()
        release = store.apply_to_manifest(manifest)
        write_json(directory / "release-manifest-v03.json", release)
        return {"status": "review_recorded", "release_manifest": str(directory / "release-manifest-v03.json"), "approval_token_issued": False}
    if args.command == "v03-release-observation":
        return store.release_observation(args.element)
    if args.command == "v03-observe-later":
        return store.observe_later(args.element, read_json(args.payload), args.surface, read_json(args.categories), args.material)
    if args.command == "v03-report":
        from .outcomes_v03 import report
        value = report(manifest["variables"]["structured_site_update"]["elements"], store, read_json(args.time_records), read_json(args.judgments), read_json(args.flags),
                       time_coverage=args.time_coverage, observation_coverage=args.observation_coverage, interruption_rulings=read_json(args.interruptions), kind=manifest["kind"],
                       f4_profile=getattr(args, "f4_profile", None), amendment_sha256=getattr(args, "amendment_sha256", None),
                       review_assistance=read_json(args.review_assistance) if getattr(args, "review_assistance", None) else None,
                       bundle_sha256=digest(manifest), review_pdf_hashes=[file_hash(p) for p in getattr(args, "review_pdf", [])])
        if getattr(args, "review_assistance", None):
            assistance_hash = file_hash(args.review_assistance)
            retained = writable(directory / ("review-assistance-" + assistance_hash + ".json"))
            if retained.exists():
                if file_hash(retained) != assistance_hash:
                    raise Hold("Retained assistance evidence changed")
            else:
                data = Path(args.review_assistance).read_bytes()
                if digest(data) != assistance_hash:
                    raise Hold("Assistance evidence changed while being read")
                with retained.open("xb") as handle:
                    handle.write(data)
            value["F4"]["review_assistance"].update(record_file_sha256=assistance_hash, retained_record=retained.name)
        if getattr(args, "f4_profile", None) == "RGR-PUB-001/F4/D/1":
            destination = directory / ("forecasts-v03-D-" + digest(value) + ".json")
            if destination.exists():
                if read_json(destination) != value:
                    raise Hold("Existing D report differs; preserve prior reports")
            else:
                write_json(destination, value, exclusive=True)
        else:
            write_json(directory / "forecasts-v03.json", value)
        return value
    support = read_json(directory / "inputs/support.json")
    context = context_from_inputs(manifest, directory / "inputs", support)
    if args.command == "v03-review-packet":
        from .packet_v03 import review_packet
        release_path = directory / "release-manifest-v03.json"
        if release_path.exists():
            manifest = read_json(release_path)
        value = review_packet(manifest, store, context, args.pdf, read_json(args.evidence), read_json(args.summaries))
        write_json(args.output, value, exclusive=True)
        return {"packet": args.output, "stage": manifest["stage"], "all_checks_pass": all(c["status"] == "pass" for c in value["checks"]), "approval_token_issued": False}
    if args.command == "v03-mock-draft":
        from .development_v03 import ScriptedExecutor
        if manifest["kind"] != "DRILL":
            raise Hold("Scripted executor fixture is never used for a real occurrence")
        receipts = ScriptedExecutor(read_json(directory / "scripted-payloads.DRILL.json")).run(manifest, context, store)
        write_json(directory / "mock-draft-checks.json", receipts)
        return {"kind": "DRILL", "status": "green" if all(r["status"] == "pass" for r in receipts) else "hold", "real_model_calls": 0}
    if args.command == "v03-check":
        release_path = directory / "release-manifest-v03.json"
        if release_path.exists():
            manifest = read_json(release_path)
        receipts = check_store(manifest, store, context, approved=manifest["stage"] == "release")
        write_json(directory / "checks-v03.json", receipts)
        return {"status": "green" if all(r["status"] == "pass" for r in receipts) else "hold", "checks": [{"id": c["check_id"], "element_id": c.get("element_id"), "status": c["status"]} for c in receipts]}
    if args.command == "v03-annotation-packet":
        from .outcomes_v03 import annotator_packet
        from .draft_checks import RUBRIC_ID
        value = annotator_packet(store, context, RUBRIC_ID)
        write_json(directory / "annotator-packet-v03.json", value, exclusive=True)
        return {"packet": str(directory / "annotator-packet-v03.json"), "model_calls": 0}
    raise Hold("Unknown v0.3 command")
