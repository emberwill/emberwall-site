import platform
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from . import VERSION
from .checks import evaluate
from .core import ROOT, RULE, UTC, Hold, digest, file_hash, halifax, ordinary_window, stamp
from .isolation import SECRET_NAMES, executor_environment
from .schema import manifest_errors, route


def code_inventory():
    paths = [p for pattern in ("*.py", "*.ps1", "*.cmd") for p in ROOT.glob(pattern)]
    paths += list((ROOT / "pubharness").glob("*.py")) + list((ROOT / "schemas").glob("*.json"))
    return {str(p.relative_to(ROOT)): file_hash(p) for p in sorted(paths)}


def source_facts(manifest, input_root):
    from .core import contained
    files = manifest["variables"]["finalized_artifact"]["finalized_input_manifest"]
    existing, actual = [], {}
    for item in files:
        path = contained(input_root, item["path"])
        if path.is_file():
            existing.append(item["path"])
            actual[item["path"]] = file_hash(path)
    return {"C01": {"files": files, "existing_paths": existing, "finalization": manifest["finalization"]},
            "C02": {"expected_hashes": {f["path"]: f["sha256"] for f in files}, "actual_hashes": actual}}


def preflight(manifest, grant, input_root, executor_directory, budget, *, at, quarto=None, git_adapter=None,
              mock_providers=None, alert_channel=None, clock_verified=False, frozen_inventory=None, development=False, executor_config=None):
    """No network, no provider method calls, no controlled writes.

    Read-only stand-in reachability checks inspect local repo/state files. Live
    reachability cannot be proved with zero provider calls: it remains unknown.
    """
    checks = []
    def add(name, status, observed):
        checks.append({"name": name, "status": status, "observed": observed, "observed_at": stamp(at)})
    from .gemini_b2 import legacy_references, validate_config, role_pin
    retired = legacy_references({'manifest':manifest,'grant':grant,'executor_config':executor_config})
    add('B2_retired_executor_references', 'fail' if retired else 'pass', {'active_configuration_locations':retired})
    if retired:
        return {'status':'hold','checks':checks,'provider_calls':0,'controlled_writes':0}
    if executor_config is not None:
        try:
            validate_config(executor_config)
            matches=manifest['standing']['roles']['executor']==role_pin(executor_config)
            add('B2_Gemini_API_pin','pass' if matches else 'fail',{'transport':'gemini-api-b2','model':executor_config['model'],
                'matches_exact_standing_role':matches,'isolation_gate':'superseded by B2'})
        except (Hold,ValueError,TypeError,KeyError,ArithmeticError):
            add('B2_Gemini_API_pin','fail',{'reason':'Gemini API paid-tier/model/settings configuration incomplete'})
    elif manifest.get('schema_version') == '0.3.0-dev' and not development:
        add('B2_Gemini_API_pin','unknown',{'reason':'Will-selected paid-tier Gemini configuration required'})
    if manifest.get('schema_version') == '0.3.0-dev':
        from .core import read_json
        state=ROOT/'records/service-state/gemini-b2'
        add('B2_executor_hold','fail' if (state/'executor-hold.json').exists() else 'pass',{'sticky_hold_present':(state/'executor-hold.json').exists()})
        if executor_config is not None:
            pin=read_json(state/'model-version.json') if (state/'model-version.json').exists() else None
            agrees=pin and pin['requested_model']==executor_config.get('model') and executor_config.get('expected_model_version') in ('PENDING',pin['reported_model_version'])
            add('B2_reported_model_version','unknown' if pin is None else 'pass' if agrees else 'fail',
                pin or {'reason':'First Will fixture response version not yet captured'})
    errors = manifest_errors(manifest)
    add("schema", "fail" if errors else "pass", errors)
    if errors:
        return {"status": "hold", "checks": checks, "provider_calls": 0, "controlled_writes": 0}
    for cid, data in source_facts(manifest, input_root).items():
        receipt = evaluate(cid, data, at)
        add(cid, receipt["status"], receipt)
    routed = route(grant, manifest)
    add("C03", "pass" if routed["route"] == "regular" else "fail", routed)
    quarto = quarto or shutil.which("quarto")
    qversion = None
    if quarto:
        qversion = subprocess.run([str(quarto), "--version"], capture_output=True, text=True, timeout=120).stdout.strip()
    add("quarto_pin", "unknown" if qversion is None else "pass" if qversion == "1.7.32" else "fail", {"required": "1.7.32", "observed": qversion})
    add("versions", "pass", {"python": platform.python_version(), "harness": VERSION, "rule": RULE})
    from .checks import IDS
    expected_checks = {cid: RULE for cid in IDS}
    expected_rule = RULE
    if manifest["schema_version"] == "0.3.0-dev":
        from .v03_schema import NEW_IDS, RULE_V03
        expected_checks.update({cid: RULE_V03 for cid in NEW_IDS})
        expected_rule = RULE_V03
    add("executable_rule_pins", "pass" if manifest["standing"]["rule_version"] == expected_rule and manifest["standing"]["check_versions"] == expected_checks else "fail",
        {"expected": expected_rule, "actual": manifest["standing"]["rule_version"]})
    if manifest["schema_version"] == "0.3.0-dev":
        from .core import contained, read_json
        from .drafting import context_from_inputs
        try:
            supports = manifest["variables"]["finalized_artifact"]["support_manifest"]
            source = next(f for f in supports if f["role"] == "bibliography" and f["model_context"])
            context = context_from_inputs(manifest, input_root, read_json(contained(input_root, source["path"])))
            unresolved = [k for k, p in context["profiles"].items() if p["status"] not in ("adopted", "derived")]
            add("draft_source_profile_pins", "unknown" if unresolved else "pass", {"unconfirmed_or_test_only": unresolved, "kind": manifest["kind"]})
            add("draft_source_format", "fail" if context["source_format"]["visible_version_or_date_in_body"] else "pass", context["source_format"])
        except (Hold, OSError, ValueError, KeyError, StopIteration) as exc:
            add("draft_source_profile_pins", "fail", str(exc))
    current = code_inventory()
    add("frozen_versions_hashes", "unknown" if frozen_inventory is None else "pass" if current == frozen_inventory else "fail", {"build_inventory": current, "frozen": frozen_inventory is not None})
    roles = manifest["standing"]["roles"]
    families = [r["family"] for r in roles.values()]
    pinned = all(all(v not in ("PENDING", "MOCK") for v in r.values()) for r in roles.values())
    correct_families = {name: roles[name]["family"] for name in roles} == {"executor": "Google", "formation_reviewer": "Mistral", "annotator": "Qwen"}
    add("role_pins", "fail" if not correct_families else "pass" if pinned and len(set(families)) == 3 else "unknown", roles)
    probes = [datetime(2026, 12, 11, 4, tzinfo=UTC), datetime(2026, 7, 1, 3, tzinfo=UTC)]
    converted = [halifax(p).isoformat() for p in probes]
    add("halifax_conversion", "pass" if converted[0].endswith("00:00:00-04:00") and converted[1].endswith("00:00:00-03:00") else "fail", converted)
    add("clock", "pass" if clock_verified else "unknown", {"utc": stamp(at), "halifax": halifax(at).isoformat(), "trust": "TEST_CLOCK" if development and clock_verified else "operator_verified" if clock_verified else "unverified"})
    launch_env = executor_environment(executor_directory) if manifest['schema_version'] != '0.3.0-dev' else None
    # Real subprocess, with fake sentinel secrets injected only into parent for test.
    script = "import os,json,subprocess; print(json.dumps({'secret_names_present':[k for k in os.environ if k.upper().endswith(('TOKEN','API_KEY'))], 'remotes':subprocess.check_output(['git','remote'],text=True).strip()}))"
    try:
        import json
        if launch_env is None:
            add('B2_text_only_boundary','pass',{'local_executor_process':False,'OS_account_gate':'superseded by B2'})
        else:
            proc = subprocess.run([sys.executable, "-B", "-c", script], cwd=executor_directory, env=launch_env,
                                  capture_output=True, text=True, timeout=120, check=True)
            observed = json.loads(proc.stdout)
            safe = not observed["secret_names_present"] and not observed["remotes"] and not set(SECRET_NAMES) & set(launch_env)
            add("credential_separation_subprocess", "pass" if safe else "fail", observed)
    except (OSError, subprocess.SubprocessError, ValueError):
        add("credential_separation_subprocess", "unknown", "Probe could not complete")
    add("budget", "fail" if budget.status()["halt"] else "pass", budget.status())
    add("exchange_basis", "pass" if budget.fx else "unknown", "Present" if budget.fx else "Dated USD/CAD basis pending")
    add("git_read_only_reachability", "pass" if git_adapter and git_adapter.current_main() else "unknown", "local bare repository only")
    add("provider_read_only_reachability", "pass" if mock_providers and mock_providers.path.is_file() else "unknown", "local recorded mocks; no provider request made")
    add("alert_channel", "pass" if development and alert_channel else "unknown", getattr(alert_channel, "name", "PENDING D04"))
    window = ordinary_window(manifest["variables"]["schedule"]["release_date"])
    add("windows", "pass", {"core": window, "email_extra": "Separate formation required for holiday override", "poll_seconds": 300, "poll_cap_seconds": 1800})
    return {"kind": "DEVELOPMENT_PREFLIGHT" if development else "PRE_FREEZE_PREFLIGHT", "status": "green" if all(c["status"] == "pass" for c in checks) else "hold",
            "checks": checks, "provider_calls": 0, "controlled_writes": 0,
            "note": "Pre-window preflight validates window definition; C19 enforces current time immediately before each side effect."}
