import os
import shutil
import subprocess
import sys
from pathlib import Path
from .core import ROOT, Hold, contained, git, writable

SECRET_NAMES = ("ZENODO_TOKEN", "ZENODO_SANDBOX_TOKEN", "BUTTONDOWN_API_KEY", "MISTRAL_API_KEY",
                "COHERE_API_KEY", "GITHUB_TOKEN", "GH_TOKEN", "GIT_PUSH_TOKEN", "OPENAI_API_KEY", "GEMINI_API_KEY")


def executor_environment(directory):
    directory = writable(directory)
    home = directory / ".executor-home"
    home.mkdir(exist_ok=True)
    # Positive allowlist; unknown credential names cannot pass through.
    result = {key: os.environ[key] for key in ("SystemRoot", "WINDIR", "COMSPEC", "PATHEXT") if key in os.environ}
    result.update({"PATH": os.pathsep.join([str(Path(sys.executable).parent), str(Path(shutil.which("git")).parent),
                                           os.path.join(os.environ.get("SystemRoot", "C:\\Windows"), "System32")]),
                   "HOME": str(home), "USERPROFILE": str(home), "APPDATA": str(home), "LOCALAPPDATA": str(home),
                   "TEMP": str(home), "TMP": str(home), "PYTHONDONTWRITEBYTECODE": "1",
                   "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
                   "GIT_TERMINAL_PROMPT": "0", "GIT_CONFIG_COUNT": "0"})
    return result


def prepare_executor_command(directory, prompt, executable="agy"):
    raise Hold('B2 retired every local executor launch path')
    directory = writable(directory)
    if git(directory, "remote"):
        raise Hold("Executor copy must have no remote")
    return {"args": [executable, "-p", prompt], "cwd": str(directory),
            "env": executor_environment(directory), "timeout": 120, "shell": False}


def run_executor(directory, prompt, transport=None):
    raise Hold('B2 retired every local executor launch path, including injected transports')
    launch = prepare_executor_command(directory, prompt)
    if transport is None:
        raise Hold("Real agy/model execution disabled in this development build")
    return transport(launch)


def import_executor_changes(executor, harness_clone, base, allowed, exempt, preserved):
    from .production import scope_diff
    if git(executor, "remote"):
        raise Hold("Executor gained a remote")
    if git(executor, "rev-parse", "HEAD") != base:
        raise Hold("Executor changed history; file-only handoff required")
    changes = scope_diff(executor, base, allowed, exempt, preserved)
    if changes["status"] != "pass":
        raise Hold("C06 refused executor handoff")
    # Gather all approved bytes before any import, including untracked files.
    planned = [(rel, contained(executor, rel).read_bytes()) for rel in changes["observed"]["changed_paths"]]
    for rel, data in planned:
        target = contained(harness_clone, rel)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    return changes
