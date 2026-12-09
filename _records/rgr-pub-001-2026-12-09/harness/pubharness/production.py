from __future__ import annotations
import difflib
import html.parser
import json
import re
import shutil
import subprocess
from pathlib import Path
from urllib.parse import unquote, urlsplit
from .checks import evaluate
from .core import ROOT, Hold, contained, digest, file_hash, git, relative_path, stamp, writable, write_json


def front_matter_sync(text, fields):
    """Conservative scalar-only QMD editor. Never rewrites arbitrary YAML.

    Nested/duplicate/complex values for approved keys hold for explicit handling.
    """
    match = re.match(r"\A---\r?\n(.*?)\r?\n---(?:\r?\n|$)", text, re.S)
    if not match:
        raise Hold("Derived QMD requires explicit YAML front matter")
    block = match.group(1)
    permitted = {"title", "author", "date", "date-modified", "version", "slug"}
    if set(fields) - permitted:
        raise Hold("Front-matter key outside transform allowlist")
    lines = block.splitlines()
    for key, value in fields.items():
        if not isinstance(value, str) or "\n" in value:
            raise Hold("Front matter needs scalar strings")
        matches = [i for i, line in enumerate(lines) if line.startswith(key + ":")]
        if len(matches) > 1:
            raise Hold("Duplicate front-matter key")
        if matches:
            i = matches[0]
            if lines[i].split(":", 1)[1].strip() in ("|", ">", ""):
                raise Hold("Complex front-matter field requires principal review")
            lines[i] = key + ": " + json.dumps(value, ensure_ascii=False)
        else:
            lines.append(key + ": " + json.dumps(value, ensure_ascii=False))
    return "---\n" + "\n".join(lines) + "\n---\n" + text[match.end():]


def transformed(source, transforms):
    text = source
    if set(transforms) - {"links", "doi_replacements", "front_matter"}:
        raise Hold("Unknown transform")
    # Explicit exact mappings only; the link target itself must be root relative.
    for old, new in transforms.get("links", {}).items():
        if not old.startswith("/") or not new.startswith("https://emberwall.net/"):
            raise Hold("Link conversion must be root-relative to public site URL")
        # Mask Markdown destinations and HTML href only, never arbitrary prose.
        text = text.replace("](" + old + ")", "](" + new + ")")
        text = text.replace('href="' + old + '"', 'href="' + new + '"')
    for old, replacement in transforms.get("doi_replacements", {}).items():
        if not re.fullmatch(r"RESERVE-DOI-[A-Z0-9_-]+", old):
            raise Hold("Only declared DOI tokens may be replaced")
        if not re.fullmatch(r"10\.[0-9]{4,9}/[A-Za-z0-9._;()/:-]+", replacement):
            raise Hold("Invalid reserved DOI")
        if old not in text:
            raise Hold("Declared reserved-DOI token missing; nothing written")
        text = text.replace(old, replacement)
    if transforms.get("front_matter"):
        text = front_matter_sync(text, transforms["front_matter"])
    return text


def authoring_comparison(source, derived, transforms):
    # Normalize the authoring side by applying EXACTLY the declared transforms.
    # Do not discard whitespace, punctuation, or any undeclared metadata/body text.
    expected = transformed(source, transforms)
    diff = "".join(difflib.unified_diff(expected.splitlines(True), derived.splitlines(True),
                                       fromfile="allowlisted-production", tofile="derived"))
    return evaluate("C09", {"normalized_authoring": expected, "normalized_derived": derived,
                           "residual_diff": diff, "transforms": transforms})


def derive(source_path, output_path, transforms, allowed_dois, publishable=None):
    output_path = writable(output_path)
    if source_path.resolve() == output_path.resolve():
        raise Hold("Authoring source and derived output must differ")
    before = file_hash(source_path)
    source = source_path.read_text(encoding="utf-8")
    proposed = transformed(source, transforms)
    all_contents = dict(publishable or {})
    all_contents[str(output_path)] = proposed
    c13 = evaluate("C13", {"proposed_contents": all_contents, "allowed_dois": allowed_dois})
    c09 = authoring_comparison(source, proposed, transforms)
    if any(r["status"] != "pass" for r in (c09, c13)):
        raise Hold("C09/C13 refused proposed final contents; nothing written")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(proposed, encoding="utf-8", newline="\n")
    if file_hash(source_path) != before:
        raise Hold("Authoring source changed during transform")
    record = {"source_sha256": before, "derived_sha256": file_hash(output_path), "checks": [c09, c13]}
    write_json(output_path.with_suffix(".comparison.json"), record)
    return record


def scope_diff(directory, base, allowed, exempt, preserved, private_paths=()):
    tracked = git(directory, "diff", "--name-status", base, "--").splitlines()
    deleted, changed, unsafe = [], [], []
    for line in tracked:
        status, *paths = line.split("\t")
        if status.startswith(("R", "C")):
            unsafe.extend(paths)
        if status.startswith("D"):
            deleted.extend(paths)
        changed.extend(paths)
    changed.extend(git(directory, "ls-files", "--others", "--exclude-standard").splitlines())
    changed = sorted(set(changed))
    outside = 0
    for rel in exempt:
        # Only a NEW note QMD, PDF or bibliography can escape the 300-line cap.
        shape = (rel.startswith("notes/") and Path(rel).suffix in (".qmd", ".pdf", ".bib")) or Path(rel).suffix == ".bib"
        existed = True
        try:
            git(directory, "cat-file", "-e", base + ":" + rel)
        except Hold:
            existed = False
        if not shape or existed or rel not in allowed:
            unsafe.append(rel)
    for line in git(directory, "diff", "--numstat", base, "--").splitlines():
        added, removed, path = line.split("\t", 2)
        if path not in exempt:
            if added == "-" or removed == "-":
                unsafe.append(path)  # unapproved changed binary
            else:
                outside += int(added) + int(removed)
    untracked = git(directory, "ls-files", "--others", "--exclude-standard").splitlines()
    for path in untracked:
        if path not in exempt:
            outside += len(contained(directory, path).read_bytes().splitlines())
    for path in changed:
        try:
            p = contained(directory, path)
            if p.is_symlink() or (p.exists() and not p.is_file()):
                unsafe.append(path)
        except (ValueError, Hold):
            unsafe.append(path)
    return evaluate("C06", {"changed_paths": changed, "allowed_paths": allowed, "preserved_paths": preserved,
        "deleted_paths": deleted, "outside_exempt_changed_lines": outside, "unsafe_paths": unsafe,
        "private_disclosures": sorted(set(changed) & set(private_paths))})


def render(project, derived_relative, quarto=None, warning_allowlist=()):
    project = writable(project)
    derived = contained(project, derived_relative)
    quarto = quarto or shutil.which("quarto")
    if not quarto:
        return {"check": evaluate("C14", {"quarto_version": None}), "artifacts": None}
    version = subprocess.run([str(quarto), "--version"], capture_output=True, text=True, timeout=120).stdout.strip()
    if version != "1.7.32":
        raise Hold("C14 requires Quarto 1.7.32")
    source_hash = file_hash(derived)
    receipts = []
    # Full site HTML, then required note PDF; same immutable derived revision.
    for args in (["render", "--to", "html"], ["render", derived_relative, "--to", "typst"]):
        try:
            proc = subprocess.run([str(quarto), *args], cwd=project, capture_output=True, text=True,
                                  encoding="utf-8", errors="replace", timeout=120)
            receipts.append({"exit": proc.returncode, "stderr": proc.stderr, "source_sha256": file_hash(derived)})
        except subprocess.TimeoutExpired:
            receipts.append({"exit": 124, "stderr": "render timeout after 120 seconds", "source_sha256": file_hash(derived)})
        if file_hash(derived) != source_hash:
            raise Hold("Source changed between HTML and PDF render")
    warnings = [line for r in receipts for line in r["stderr"].splitlines() if re.search(r"warn", line, re.I)]
    errors = [line for r in receipts for line in r["stderr"].splitlines() if re.search(r"error", line, re.I)]
    evidence = {"quarto_version": version, "html_exit": receipts[0]["exit"], "pdf_exit": receipts[1]["exit"],
                "warnings": warnings, "errors": errors, "warning_allowlist": list(warning_allowlist)}
    return {"check": evaluate("C14", evidence), "receipts": receipts, "derived_sha256": source_hash}


class HTMLInventory(html.parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self.anchors, self.links = [], []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.anchors.append(attrs["id"])
        for key in ("href", "src"):
            if key in attrs:
                self.links.append(attrs[key])


def inspect_links(site, pdf_links=(), pending_dois=()):
    site = Path(site).resolve()
    parsed = {}
    for path in site.rglob("*.html"):
        parser = HTMLInventory()
        parser.feed(path.read_text(encoding="utf-8"))
        parsed[path] = parser
    broken, anchors = [], []
    for path, parser in parsed.items():
        if len(parser.anchors) != len(set(parser.anchors)):
            anchors.append(str(path) + ": duplicate anchor")
        for link in parser.links:
            split = urlsplit(link)
            if split.scheme or split.netloc:
                continue
            target = ((site if split.path.startswith("/") else path.parent) / unquote(split.path).lstrip("/")).resolve() if split.path else path
            if not target.is_relative_to(site):
                broken.append(link)
                continue
            if target.is_dir():
                target /= "index.html"
            if not target.is_file():
                broken.append(link)
            elif split.fragment and target.suffix == ".html":
                other = parsed.get(target)
                if other is None or unquote(split.fragment) not in other.anchors:
                    anchors.append(link)
    return evaluate("C15", {"broken_local_links": broken, "broken_anchors": anchors,
                            "pdf_links": list(pdf_links), "pending_dois": list(pending_dois)})
