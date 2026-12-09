"""Legacy stand-ins; operator-only Phase B transports are separate modules."""
from __future__ import annotations
import functools
import http.server
import shutil
import subprocess
import threading
import urllib.request
from contextlib import contextmanager
from pathlib import Path
from .core import ROOT, Hold, digest, file_hash, git, read_json, stamp, writable, write_json


class Transient(Exception):
    pass


class Ambiguous(Exception):
    pass


def local_origin(path):
    path = Path(path)
    if not path.is_absolute() or not path.resolve().is_relative_to((ROOT / "work").resolve()):
        raise Hold("Only absolute local bare origins under harness/work are allowed")
    if not (path / "HEAD").is_file() or not (path / "objects").is_dir():
        raise Hold("Not a local bare stand-in")
    if git(path, "rev-parse", "--is-bare-repository") != "true":
        raise Hold("Origin must be bare")
    return path.resolve()


def seed_local_git(source, destination):
    """The only source-clone access is read-only cloning; never follows its origin."""
    destination = writable(destination)
    origin = destination / "origin.git"
    if destination.exists():
        raise Hold("Refuse to replace a prior stand-in")
    destination.mkdir(parents=True)
    subprocess.run(["git", "clone", "--bare", "--no-hardlinks", str(source), str(origin)],
                   capture_output=True, check=True, timeout=120)
    # A bare clone may keep source as remote; erase it so no path can push back.
    if "origin" in git(origin, "remote").splitlines():
        git(origin, "remote", "remove", "origin")
    for name in ("publisher", "executor"):
        subprocess.run(["git", "clone", "--no-hardlinks", str(origin), str(destination / name)],
                       capture_output=True, check=True, timeout=120)
        git(destination / name, "config", "user.name", "RGR DRILL")
        git(destination / name, "config", "user.email", "drill@invalid.example")
    git(destination / "executor", "remote", "remove", "origin")
    return {"origin": str(origin), "publisher": str(destination / "publisher"), "executor": str(destination / "executor")}


class LocalGit:
    def __init__(self, directory):
        self.directory = writable(directory)
        self.origin = local_origin(git(directory, "remote", "get-url", "origin"))

    def current_main(self):
        return git(self.origin, "rev-parse", "refs/heads/main")

    def merge(self, reviewed_base, release_commit):
        # Compare-and-swap enforced again immediately before local push.
        local_origin(git(self.directory, "remote", "get-url", "origin"))
        if self.current_main() != reviewed_base:
            raise Hold("C07 live main drift")
        try:
            git(self.directory, "merge-base", "--is-ancestor", reviewed_base, release_commit)
        except Hold:
            raise Hold("C08 requires preserved ancestry")
        git(self.directory, "push", "origin", release_commit + ":refs/heads/main")
        if self.current_main() != release_commit:
            raise Hold("Local integration observation missing")
        return {"state": "merged", "commit": release_commit, "method": "fast-forward"}


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


@contextmanager
def static_server(directory):
    directory = writable(directory)
    handler = functools.partial(QuietHandler, directory=str(directory))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    server.daemon_threads = True
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def probe_local_pages(base_url, outputs):
    from urllib.parse import urlsplit
    if urlsplit(base_url).hostname != "127.0.0.1":
        raise Hold("Development Pages requests must use loopback")
    receipts = {}
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    for item in outputs:
        with opener.open(base_url + "/" + item["path"], timeout=120) as response:
            data = response.read()
            receipts[item["role"]] = {"url": base_url + "/" + item["path"], "http_status": response.status,
                "actual_sha256": digest(data), "expected_sha256": item["sha256"]}
    return receipts


class RecordedProviders:
    """Durable mock state keyed by stable IDs; scripts simulate transport faults.

    There is no URL parameter, HTTP implementation, credential access or live mode.
    """
    def __init__(self, directory, initial=None, faults=None):
        self.path = writable(directory) / "mock-provider-state.json"
        if not self.path.exists():
            write_json(self.path, {"kind": "DRILL", "states": initial or {"zenodo": "draft", "main": "not_executed", "email": "draft"},
                                   "calls": [], "faults": faults or {}, "polls": {}, "archive": "public"})

    def read(self):
        return read_json(self.path)

    def observe(self, action, action_id):
        value = self.read()
        polls = value["polls"].get(action, [])
        if polls:
            value["states"][action] = polls.pop(0)
            write_json(self.path, value)
        return {"action_id": action_id, "state": value["states"][action], "provider": "RECORDED_MOCK"}

    def submit(self, action, action_id):
        value = self.read()
        faults = value["faults"].get(action, [])
        fault = faults.pop(0) if faults else None
        value["calls"].append({"action": action, "action_id": action_id, "fault": fault})
        target = {"zenodo": "published", "main": "merged", "email": "sent"}[action]
        if fault == "transient_before":
            write_json(self.path, value)
            raise Transient("Mock pre-submit transport fault")
        if fault == "timeout_before":
            write_json(self.path, value)
            raise Ambiguous("Mock response timeout; remote state must be observed")
        value["states"][action] = target
        if fault == "unknown_after":
            value["states"][action] = "unknown"
        if fault in ("queued_after", "in_flight_after"):
            value["states"][action] = "queued" if fault == "queued_after" else "in_flight"
            value["polls"][action] = [value["states"][action], "sent"]
        if fault == "archive_wrong":
            value["archive"] = "hidden"
        write_json(self.path, value)
        if fault in ("timeout_after", "unknown_after", "queued_after", "in_flight_after"):
            raise Ambiguous("Mock submitted; acknowledgement lost")
        return {"provider": "RECORDED_MOCK", "action_id": action_id, "state": target}

    def toggle_archive(self, visibility):
        if visibility not in ("public", "gated", "hidden"):
            raise ValueError("Invalid archive enum")
        value = self.read()
        value["archive"] = visibility
        value["calls"].append({"action": "archive_toggle", "visibility": visibility})
        write_json(self.path, value)
        return {"provider": "RECORDED_MOCK", "archive": visibility}


class MockModelAdapter:
    def __init__(self, role, responses):
        if role not in ("executor", "formation_reviewer", "annotator"):
            raise ValueError("Unknown study role")
        self.role, self.responses, self.calls = role, list(responses), 0

    def call(self, request):
        if not self.responses:
            raise Hold("No recorded mock response; live fallback forbidden")
        self.calls += 1
        return self.responses.pop(0)


def formation_review(adapter, request, operator_retry=False, prior_incomplete=0):
    if prior_incomplete and (not operator_retry or prior_incomplete >= 2):
        raise Hold("Incomplete formation requires operator retry once, then principal ruling")
    response = adapter.call(request)
    if getattr(adapter,'review_contract',None)=='B4':
        complete=isinstance(response,dict) and response.get('review_complete') is True
        return {'status':'complete' if complete else 'unknown','review_complete':complete,
                'findings':response.get('findings',[]) if isinstance(response,dict) else [],
                'formation_record':response.get('formation_record') if isinstance(response,dict) else None,
                'diagnostics':response.get('diagnostics') if isinstance(response,dict) else None,
                'validation':response.get('validation') if isinstance(response,dict) else None,
                **({} if complete else {'incomplete_count':prior_incomplete+1}),
                'approval':False,'next':'principal discrepancy rulings, read-back and ratification required'}
    if not isinstance(response, dict) or set(response) != {"findings", "complete"} or response["complete"] is not True or not isinstance(response["findings"], list):
        return {"status": "unknown", "incomplete_count": prior_incomplete + 1, "approval": False}
    return {"status": "complete", "findings": response["findings"], "approval": False,
            "next": "principal read-back and ratification required"}


def formation_review_v03(adapter, request, pre_review_grant, saved_snapshot_hash, **retry):
    """Shared C34 admission on the exact original snapshot, before model reading.

    Phase A uses MockModelAdapter; Phase B permits pinned MistralFormation.
    The mechanical receipt never substitutes for independent semantic reading.
    """
    from .checks import evaluate
    from .core import digest
    from .models_b import MistralFormation
    if not isinstance(adapter, (MockModelAdapter, MistralFormation)) or adapter.role != "formation_reviewer":
        raise Hold("Only the pinned independent formation reviewer is allowed")
    if digest(pre_review_grant) != saved_snapshot_hash:
        raise Hold("Formation must use the exact saved pre-review grant")
    receipt = evaluate("C34", {"grant": pre_review_grant, "request": request})
    if receipt["status"] != "pass":
        return {"status": "hold", "admission": receipt, "approval": False, "model_calls": 0}
    result = formation_review(adapter, {"original_request": request, "pre_review_grant": pre_review_grant}, **retry)
    return {**result, "admission": receipt, "pre_review_grant_sha256": saved_snapshot_hash,
            "mock_only": isinstance(adapter, MockModelAdapter)}
