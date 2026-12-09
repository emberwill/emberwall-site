"""Exact placement helper: no inference, authoring, or approximate substitutions."""
from pathlib import Path
from .checks import evaluate
from .core import Hold, contained, file_hash, git, writable, write_json
from .production import scope_diff


def assemble(directory, base, plan, allowed_paths, exempt_paths, preserved_paths, allowed_dois):
    """Plan: exact old/new/context/count for each supplied edit; all checked first.

    {'edits': [{'path', 'old', 'new', 'expected_count'}], 'new_files': {path: text}}
    Allowed source bytes/placement decisions must already be in Will's final inputs.
    """
    directory = writable(directory)
    if set(plan) != {"edits", "new_files"}:
        raise Hold("Unrecognized assembly plan field")
    proposed = {}
    for edit in plan["edits"]:
        if set(edit) != {"path", "old", "new", "expected_count"}:
            raise Hold("Assembly edit must declare exact context and count")
        rel = edit["path"]
        if rel not in allowed_paths or rel in preserved_paths:
            raise Hold("C06 assembly scope")
        text = proposed.get(rel)
        if text is None:
            text = contained(directory, rel).read_text(encoding="utf-8")
        count = edit["expected_count"]
        if not isinstance(count, int) or isinstance(count, bool) or count < 1 or not edit["old"] or text.count(edit["old"]) != count:
            raise Hold("Placement context not exact; Will must resolve placement")
        proposed[rel] = text.replace(edit["old"], edit["new"])
    for rel, text in plan["new_files"].items():
        if rel not in allowed_paths or rel in preserved_paths or contained(directory, rel).exists() or rel in proposed:
            raise Hold("C06 new file scope/collision")
        if not isinstance(text, str):
            raise Hold("New text files require explicit supplied text")
        proposed[rel] = text
    # Check all publishable QMD as it would exist AFTER the transaction.
    inventory = {p.relative_to(directory).as_posix(): p.read_text(encoding="utf-8")
                 for p in directory.rglob("*.qmd") if ".git" not in p.relative_to(directory).parts}
    inventory.update(proposed)
    c13 = evaluate("C13", {"proposed_contents": inventory, "allowed_dois": allowed_dois})
    if c13["status"] != "pass":
        raise Hold("C13 proposed site fails; nothing written")
    outside = 0
    import difflib
    for rel, after in proposed.items():
        before = contained(directory, rel).read_text(encoding="utf-8") if contained(directory, rel).exists() else ""
        if rel not in exempt_paths:
            outside += sum(1 for line in difflib.ndiff(before.splitlines(), after.splitlines()) if line.startswith(("+ ", "- ")))
    if outside > 300:
        raise Hold("C06 proposed assembly exceeds 300 changed lines")
    # All validations precede writes. Durable caller run lock excludes concurrent assembly.
    for rel, text in proposed.items():
        path = contained(directory, rel)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
    c06 = scope_diff(directory, base, allowed_paths, exempt_paths, preserved_paths)
    record = {"kind": "DEVELOPMENT_ASSEMBLY", "files": {rel: file_hash(contained(directory, rel)) for rel in proposed},
              "checks": [c13, c06], "authoring_or_placement_inference": False}
    write_json(directory.parent / "assembly-record.json", record)
    if c06["status"] != "pass":
        raise Hold("C06 post-assembly holds release; preserve private working diff for inspection")
    return record
