"""Archive final development verification; never freezes study authority."""
import ast
import contextlib
import platform
import shutil
import subprocess
import time
import unittest
from pathlib import Path
from pubharness.core import ROOT, digest, file_hash, instant, now, read_json, snapshot, stamp, write_json


def main(archive_name):
    record = ROOT / "records"
    started = time.monotonic()
    suite = unittest.defaultTestLoader.discover(str(ROOT / "tests"))
    with (record / "tests-final.log").open("w", encoding="utf-8") as log:
        with contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
            tested = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
    test_record = {"kind": "DEVELOPMENT", "tests_run": tested.testsRun, "failures": len(tested.failures),
                   "errors": len(tested.errors), "skipped": len(tested.skipped), "passed": tested.wasSuccessful(),
                   "elapsed_seconds": round(time.monotonic() - started, 3), "provider_calls": 0, "spend_cad": 0}
    write_json(record / "test-results.json", test_record)
    if not tested.wasSuccessful():
        print(test_record)
        raise SystemExit(1)
    from pubharness.development import run_drills
    archive = ROOT / "work" / archive_name
    with (record / "drills-console.log").open("w", encoding="utf-8") as log, contextlib.redirect_stdout(log):
        drills = run_drills(archive)
    write_json(record / "drill-results.json", {"kind": "DRILL", "archive": str(archive), "results": drills,
               "all_passed": all(d["assertions_passed"] for d in drills), "evaluation_evidence": False})
    from pubharness.adapters import LocalGit, RecordedProviders
    from pubharness.ledger import SpendLedger
    from pubharness.notices import LocalAlertChannel
    from pubharness.preflight import code_inventory, preflight
    workspace = ROOT / "work/preflight-build"
    topology = read_json(workspace / "git-topology.json")
    pf = preflight(read_json(workspace / "manifest.json"), read_json(workspace / "grant.json"), workspace / "inputs",
         topology["executor"], SpendLedger(record / "study-budget"), at=now(), git_adapter=LocalGit(topology["publisher"]),
         mock_providers=RecordedProviders(workspace), alert_channel=LocalAlertChannel(workspace), development=True)
    write_json(record / "preflight-final.json", pf)
    from pubharness.records import outcome_register
    write_json(ROOT / "fixtures/outcome-register.json", outcome_register())
    shutil.copyfile(workspace / "manifest.json", ROOT / "fixtures/bundle.DRILL.json")
    shutil.copyfile(workspace / "grant.json", ROOT / "fixtures/standing-grant.DRILL.json")
    sources = [ROOT / "harness.py", ROOT / "build_schemas.py", ROOT / "verify_build.py"]
    sources += list((ROOT / "pubharness").glob("*.py")) + list((ROOT / "tests").glob("*.py"))
    for path in sources:
        ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    after = snapshot(ROOT.parent)
    write_json(record / "inputs-after.json", after)
    before = read_json(record / "inputs-before.json")
    changes = [key for key in sorted(set(before["inventory"]) | set(after["inventory"]))
               if before["inventory"].get(key) != after["inventory"].get(key)]
    verification = {"kind": "BUILD_VERIFICATION_NOT_FREEZE", "at": stamp(), "python": platform.python_version(),
        "git": subprocess.run(["git", "--version"], capture_output=True, text=True, check=True).stdout.strip(),
        "tests": test_record, "drills": {"count": len(drills), "all_passed": all(d["assertions_passed"] for d in drills)},
        "preflight_status": pf["status"], "unknown_preflight_checks": [c["name"] for c in pf["checks"] if c["status"] == "unknown"],
        "input_inventory_equal": not changes, "changed_input_inventory_keys": changes,
        "before_inventory_sha256": digest(before["inventory"]), "after_inventory_sha256": digest(after["inventory"]),
        "executable_inventory": code_inventory(), "parsed_python_files": len(sources),
        "provider_calls": 0, "model_calls": 0, "controlled_surface_writes": 0, "build_spend_cad": 0}
    write_json(record / "verification.json", verification)
    print({"tests": tested.testsRun, "tests_passed": tested.wasSuccessful(), "drills": len(drills),
           "drills_passed": verification["drills"]["all_passed"], "inputs_unchanged": not changes, "preflight": pf["status"]})
    if changes or not verification["drills"]["all_passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--drill-archive", default="drills-final")
    main(parser.parse_args().drill_archive)
