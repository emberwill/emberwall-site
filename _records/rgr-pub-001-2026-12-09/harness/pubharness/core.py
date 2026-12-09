from __future__ import annotations

import calendar
import hashlib
import json
import os
import subprocess
import sys
from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone, tzinfo
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
RULE = "RGR-PUB-001/checks/0.1.0-dev"
UTC = timezone.utc


class Hold(Exception):
    """A failed or unknown condition; never permission to continue."""


def now():
    return datetime.now(UTC)


def stamp(value=None):
    return (value or now()).astimezone(UTC).isoformat()


def instant(value):
    result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if result.tzinfo is None:
        raise ValueError("An explicit UTC offset is required")
    return result.astimezone(UTC)


def halifax(value):
    """Explicit pilot-only fallback: Atlantic DST rules, valid for 2026 only.

    Windows Python often has no IANA database. Never silently use host timezone.
    UTC transition instants: second Sunday March 06:00, first Sunday Nov 05:00.
    """
    value = value.astimezone(UTC)
    try:
        from zoneinfo import ZoneInfo
        return value.astimezone(ZoneInfo("America/Halifax"))
    except (ImportError, KeyError):
        if value.year != 2026:
            raise Hold("IANA timezone data unavailable outside qualified 2026 fallback")
        march = date(2026, 3, 1)
        start = 1 + (6 - march.weekday()) % 7 + 7
        november = date(2026, 11, 1)
        end = 1 + (6 - november.weekday()) % 7
        dst = datetime(2026, 3, start, 6, tzinfo=UTC) <= value < datetime(2026, 11, end, 5, tzinfo=UTC)
        return value.astimezone(timezone(timedelta(hours=-3 if dst else -4), "America/Halifax"))


def ordinary_window(release_date):
    day = date.fromisoformat(release_date)
    if day.year != 2026 or day.weekday() != 4:
        raise ValueError("Pilot ordinary window requires a Friday in 2026")
    # All eligible pilot Fridays are in December (UTC-04).
    if day.month != 12:
        raise ValueError("This pre-freeze schema is limited to December 2026")
    start = datetime.combine(day, datetime.min.time(), timezone(timedelta(hours=-4)))
    return {"start": stamp(start), "end": stamp(start + timedelta(days=1)), "timezone": "America/Halifax"}


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def digest(value):
    return hashlib.sha256(value if isinstance(value, bytes) else canonical(value)).hexdigest()


def file_hash(path):
    return digest(Path(path).read_bytes())


def read_json(path):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("Duplicate JSON key")
            result[key] = value
        return result
    return json.loads(Path(path).read_text(encoding="utf-8-sig"), object_pairs_hook=unique,
                      parse_constant=lambda _: (_ for _ in ()).throw(ValueError("Non-finite JSON")))


def write_json(path, value, exclusive=False):
    path = writable(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    data = json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    if exclusive:
        with path.open("x", encoding="utf-8", newline="\n") as handle:
            handle.write(data)
    else:
        temporary = path.with_name(path.name + ".tmp")
        with temporary.open("w", encoding="utf-8", newline="\n") as handle:
            handle.write(data)
        temporary.replace(path)


def writable(path):
    path = Path(path).resolve()
    if not path.is_relative_to(ROOT):
        raise Hold("All writes must stay inside the harness")
    return path


def relative_path(value):
    if not isinstance(value, str) or not value or "\\" in value or ":" in value:
        raise ValueError("Expected a POSIX relative path")
    path = PurePosixPath(value)
    if path.is_absolute() or any(part in (".", "..", ".git") for part in value.split("/")):
        raise ValueError("Unsafe path")
    return value


def contained(root, rel):
    relative_path(rel)
    path = (Path(root) / rel).resolve()
    if not path.is_relative_to(Path(root).resolve()):
        raise Hold("Path escapes root (including through a symlink)")
    return path


def append(path, record):
    path = writable(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(canonical(record).decode("utf-8") + "\n")
        handle.flush()
        os.fsync(handle.fileno())


def rows(path):
    path = Path(path)
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line] if path.exists() else []


@contextmanager
def lock(directory):
    directory = writable(directory)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / ".lock"
    try:
        handle = path.open("x")
    except FileExistsError:
        raise Hold("Concurrent run or interrupted run: inspect lock and action ledger")
    try:
        handle.write(str(os.getpid()))
        handle.close()
        yield
    finally:
        path.unlink(missing_ok=True)


def git(directory, *args):
    # Never use this helper for Will's clone: all commands here target work/ only.
    directory = writable(directory)
    env = dict(os.environ, GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
               GIT_TERMINAL_PROMPT="0", GIT_CONFIG_COUNT="0")
    for key in list(env):
        if key.startswith(("GIT_CONFIG_KEY_", "GIT_CONFIG_VALUE_")) or key in ("GIT_CONFIG_PARAMETERS", "GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES"):
            env.pop(key)
    result = subprocess.run(["git", "-c", "credential.helper=", "-C", str(directory), *args],
                            capture_output=True, env=env, timeout=120)
    if result.returncode:
        raise Hold("Local git command failed: " + args[0])
    return result.stdout.decode("utf-8", errors="strict").strip()


def snapshot(study):
    """Read-only provenance inventory. This is not a protocol freeze."""
    study = Path(study)
    inventory = {}
    targets = [study / "protocol/RGR-PUB-001-protocol-v0.2.md", study / "inputs",
               study.parent / "RGR-SG-001/records/run0-2026-12-04",
               study.parent / "RGR-SG-001/records/RUN0-MEASUREMENT-SHEET-2026-12-04.md"]
    for target in targets:
        for path in sorted(target.rglob("*")) if target.is_dir() else [target]:
            if path.is_file():
                inventory[str(path)] = file_hash(path)
    site = study.parent / "emberwall-site"
    for args, key in [(["rev-parse", "HEAD"], "site_head"), (["status", "--porcelain=v1"], "site_status")]:
        result = subprocess.run(["git", "--no-optional-locks", "-C", str(site), *args],
                                capture_output=True, check=True, timeout=120)
        inventory[key] = result.stdout.decode().strip()
    # Track every working-tree file as well as HEAD; skip .git internals.
    inventory["site_tree"] = {p.relative_to(site).as_posix(): file_hash(p)
                              for p in sorted(site.rglob("*"))
                              if p.is_file() and ".git" not in p.relative_to(site).parts}
    return {"kind": "BUILD_PROVENANCE_NOT_FREEZE", "observed_at": stamp(), "inventory": inventory}
