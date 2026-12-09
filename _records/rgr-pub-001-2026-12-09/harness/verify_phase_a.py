"""Reproduce Phase A development evidence, or refresh its complete change inventory.

No credentials, real transports, freeze or actual approval are used. Local Git
and loopback HTTP in the legacy regressions are private stand-ins only.
"""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import subprocess
import unittest
from pubharness.core import ROOT, file_hash, now, read_json, stamp, write_json

RECORDS = ROOT / "records/phase-a"
CHANGE_FILE = RECORDS / "file-changes.json"


def mapping(directory):
    return {p.relative_to(directory).as_posix(): file_hash(p) for p in sorted(directory.rglob("*")) if p.is_file()}


def protected():
    before = read_json(RECORDS / "protected-before.json")
    paths = {"inputs": ROOT.parent / "inputs", "exemplars": ROOT.parent / "exemplars",
             "site": ROOT.parent.parent / "emberwall-site", "run0": ROOT.parent.parent / "RGR-SG-001/records/run0-2026-12-04"}
    after = {}
    for name, path in paths.items():
        values = mapping(path)
        after[name] = {"files": len(values), "sha256": hashlib.sha256(json.dumps(values, sort_keys=True, separators=(",", ":")).encode()).hexdigest()}
    after["protocol_files"] = {name: file_hash(ROOT.parent / "protocol" / name) for name in before["protocol_files"]}
    after["live_run0_log"] = file_hash(ROOT.parent.parent / "RGR-SG-001/records/RUN0-MEASUREMENT-SHEET-2026-12-04.md")
    unchanged = before == after
    write_json(RECORDS / "protected-after.json", {"unchanged": unchanged, "before": before, "after": after,
        "algorithm": "SHA-256 of sorted relative POSIX-path->SHA-256 JSON, default ensure_ascii=True, separators comma/colon; original protocol files compared individually"})
    if not unchanged:
        raise RuntimeError("Protected source changed: inspect protected-after.json")
    return {"unchanged": True, "source_sets": list(paths), "original_protocol_files": len(before["protocol_files"])}


def quarto_evidence():
    directory = ROOT / "work/quarto-qualification"
    executable, = (ROOT / "work/quarto-1.7.32").rglob("quarto.exe")
    version = subprocess.run([str(executable), "--version"], capture_output=True, text=True, check=True, timeout=30).stdout.strip()
    expected = "956d5162377d0138c2d1972eb3aa6634b5369aa9286871a95f4f3989e673854a"
    assert version == "1.7.32" and file_hash(ROOT / "work/quarto-1.7.32-win.zip") == expected
    records = []
    for slug in ("assuring-the-reading", "which-saturday"):
        path = directory / (slug + "-render-retained.json")
        receipt = read_json(path)
        assert receipt["check"]["status"] == "pass"
        assert receipt["source_before"] == receipt["source_after"] == receipt["derived_sha256"]
        assert all(r["exit"] == 0 and r["source_sha256"] == receipt["source_before"] for r in receipt["receipts"])
        note = directory / "site" / receipt["note"]
        assert file_hash(note) == receipt["source_before"]
        artifacts = [Path(a["path"]) for a in receipt["artifacts"]]
        assert all(p.is_file() for p in artifacts)
        assert all(file_hash(Path(a["path"])) == a["sha256"] for a in receipt["artifacts"])
        records.append({"note": receipt["note"], "receipt": str(path), "receipt_sha256": file_hash(path),
            "source_sha256": receipt["source_before"], "C14": "pass", "warning_strings": receipt["check"]["inputs"]["warnings"],
            "artifacts": [{"path": str(p), "sha256": file_hash(p), "bytes": p.stat().st_size} for p in artifacts]})
    value = {"quarto": version, "executable": str(executable), "executable_sha256": file_hash(executable),
        "zip_sha256": expected, "warning_allowlist": [], "renders": records,
        "qualification": "Actual private-copy Run 0 HTML and Typst PDF C14 only; no visual C16, no live publication, no v0.3 acceptance of old body metadata"}
    write_json(RECORDS / "quarto-qualification.json", value)
    return value


def flatten(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from flatten(item)
        else:
            yield item


def run():
    from pubharness.v03_schema import save_schemas
    from pubharness.profiles import inventory
    from pubharness.development_v03 import run_drills, prepare
    from pubharness.development import run_drills as legacy_drills
    from pubharness.adapters import seed_local_git, LocalGit
    from pubharness.preflight import preflight
    from pubharness.ledger import SpendLedger
    started = now()
    save_schemas()
    write_json(RECORDS / "length-profiles.json", inventory())
    for p in list((ROOT / "pubharness").glob("*.py")) + list((ROOT / "tests").glob("*.py")) + list(ROOT.glob("*.py")):
        ast.parse(p.read_text(encoding="utf-8-sig"), filename=str(p))
    suite = unittest.defaultTestLoader.discover(str(ROOT / "tests"))
    identities = [t.id() for t in flatten(suite)]
    old = sum(t.startswith("test_harness.") for t in identities)
    assert old == 69
    with (RECORDS / "tests-final.log").open("w", encoding="utf-8", newline="\n") as stream:
        result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    if not result.wasSuccessful():
        raise RuntimeError("Full suite failed; see tests-final.log")
    directory = ROOT / "work" / ("phase-a-verification-" + started.strftime("%Y%m%dT%H%M%SZ"))
    import contextlib
    directory.mkdir(parents=True)
    with (directory / "drill-console.log").open("w", encoding="utf-8", newline="\n") as console, contextlib.redirect_stdout(console):
        new = run_drills(directory / "v03-drills")
        old_drills = legacy_drills(directory / "legacy-drills")
    assert all(r["assertions_passed"] for r in new + old_drills)
    fixture = directory / "v03-preflight"
    manifest, grant, _, _, _ = prepare(fixture)
    topology = seed_local_git(ROOT.parent.parent / "emberwall-site", fixture / "git")
    executable, = (ROOT / "work/quarto-1.7.32").rglob("quarto.exe")
    pf = preflight(manifest, grant, fixture / "inputs", topology["executor"], SpendLedger(fixture / "budget"),
        at=now(), quarto=executable, git_adapter=LocalGit(topology["publisher"]), development=True)
    assert pf["status"] == "hold" and pf["provider_calls"] == pf["controlled_writes"] == 0
    write_json(RECORDS / "preflight-v03.json", pf)
    render = quarto_evidence()
    protection = protected()
    protocol = ROOT.parent / "protocol"
    rc = (protocol / "RGR-PUB-001-protocol-v0.3-rc1.md").read_text(encoding="utf-8")
    draft = (protocol / "RGR-PUB-001-protocol-v0.3-draft.md").read_text(encoding="utf-8")
    assert rc.count("[v0.3]") >= draft.count("[v0.3]")
    assert all("D" + str(n) in rc for n in range(15, 42))
    value = {"kind": "PHASE_A_DEVELOPMENT_NOT_FREEZE", "started_at": stamp(started), "ended_at": stamp(),
        "tests": {"total": result.testsRun, "old_unchanged": old, "new": len(identities) - old,
                  "failures": len(result.failures), "errors": len(result.errors), "skipped": len(result.skipped)},
        "drills": {"archive": str(directory), "new_identities": len(new), "clean_planted_pairs": len(new),
                   "legacy_identities": len(old_drills), "all_passed": True, "two_diffs_and_override_all": all(r["two_diffs"] and r["override_passes"] for r in new)},
        "real_C14_renders": len(render["renders"]), "actual_warning_strings": [], "protected": protection,
        "markers": {"draft": draft.count("[v0.3]"), "rc1": rc.count("[v0.3]")},
        "provider_model_agy_calls": 0, "actual_ratifications": 0, "actual_release_tokens": 0,
        "note": "Only temporary DRILL tests and old regression drills create explicitly simulated local approvals; none is a study approval. Authorized network exception: one pinned portable Quarto ZIP download; no live provider or model requests."}
    write_json(RECORDS / "verification.json", value)
    print(json.dumps(value, ensure_ascii=True, indent=2))


def changes():
    protection = protected()
    before = read_json(RECORDS / "files-before.json")
    entries = []
    for name, directory in (("harness", ROOT), ("protocol", ROOT.parent / "protocol")):
        current = mapping(directory)
        previous = before[name]
        for rel in sorted(current.keys() | previous.keys()):
            path = directory / rel
            if path == CHANGE_FILE:
                continue
            old, new = previous.get(rel), current.get(rel)
            if old != new:
                entries.append({"path": str(path), "relative_path": name + "/" + rel,
                    "change": "new" if old is None else "deleted" if new is None else "modified",
                    "old_sha256": old, "new_sha256": new})
    value = {"kind": "PHASE_A_FILE_CHANGE_INVENTORY", "created_at": stamp(), "baseline": str(RECORDS / "files-before.json"),
        "scope": "All harness and protocol files, including work/extracted portable dependencies, Git stand-ins and generated evidence; null old hash means new file. Original protected source trees checked separately.",
        "self_digest": "This inventory alone is excluded from its own contents to avoid circular hashing. Its final SHA-256 is returned in the delivery message.",
        "protected": protection, "count": len(entries), "changes": entries}
    write_json(CHANGE_FILE, value)
    print(json.dumps({"inventory": str(CHANGE_FILE), "count": len(entries), "sha256": file_hash(CHANGE_FILE),
                      "modified": sum(e["change"] == "modified" for e in entries), "new": sum(e["change"] == "new" for e in entries)}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", action="store_true")
    parser.add_argument("--inventory", action="store_true")
    args = parser.parse_args()
    if args.run:
        run()
    if args.inventory:
        changes()
