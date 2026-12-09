"""D35 reproducible visible-text counter and read-only exemplar inventory."""
import math
import re
from pathlib import Path
from .core import ROOT, Hold, digest, file_hash, read_json, write_json

ADOPTED_PROFILE_SHA256 = "8800be2100e936f3e3e7cf24291b8714e5acae60e364547ca619c72842713ab2"
ADOPTED_PROFILE_BYTES = "b08ebb986e0a677e444465bf4ec7b089bd409aaa69a22e580da762032a56ffea"


def adopted_profiles(expected_pin=ADOPTED_PROFILE_SHA256, path=None):
    """Load the whole r2 dictionary; measured inventory is not adoption evidence."""
    path = Path(path or ROOT / "formation/2026-12-04/profiles-r2.json")
    if not path.is_file():
        raise Hold("Adopted r2 profile evidence missing; hold for Will")
    if file_hash(path) != ADOPTED_PROFILE_BYTES:
        raise Hold("Adopted r2 profile snapshot bytes changed")
    profiles = read_json(path)
    if expected_pin != ADOPTED_PROFILE_SHA256 or digest(profiles) != expected_pin:
        raise Hold("Adopted r2 profiles differ from exact standing pin")
    return profiles

COUNTER_VERSION = "RGR-PUB/visible-words/1"
WORD = re.compile(r"\b[^\W_]+(?:[’'-][^\W_]+)*\b", re.UNICODE)
SECTIONS = ("New this week", "Updated", "Earlier notes", "Next", "sign_off")
EMAIL_FORMAT = ("Use plain recurring section lines exactly in the exemplar form. "
    "New this week: **<approved title>**\n"
    "Updated: **<approved updated-note title>**, now version <approved version>\n"
    "Earlier notes: <approved Markdown links>\n"
    "Next, planned for <brief-authorized date>: <brief-authorized title>.\n"
    "Will\n"
    "Use only required/allowed sections. The complete Next line needs exact weekly-brief authority. "
    "Markdown headings and decorated section markers fail C28.")
EMAIL_MARKERS = {
    "New this week": r"New this week: \*\*.+?\*\*",
    "Updated": r"Updated: \*\*.+?\*\*, now version \d+\.\d+(?:\.\d+)?",
    "Earlier notes": r"Earlier notes: .+",
    "Next": r"Next, planned for .+: .+\.",
}


def email_marker_failures(text):
    failures = []
    for line in text.splitlines():
        plain = re.sub(r"^[\s#>*_`+\-]+", "", line)
        marker = next((s for s in SECTIONS[:-1] if re.match(re.escape(s) + r"(?=\W|$)", plain)), None)
        if marker and not re.fullmatch(EMAIL_MARKERS[marker], line):
            failures.append("section marker format differs from exemplar: " + repr(line))
    return failures


def body(text):
    return re.sub(r"\A---\r?\n.*?\r?\n---\r?\n", "", text, count=1, flags=re.S).strip()


def visible(text):
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"<[^>]*>|\{[^}]*\}", "", text)
    return text


def count(text):
    return len(WORD.findall(visible(text)))


def email_sections(text):
    """Exclude welcome/greeting by starting at the recurring section marker."""
    lines = body(text).splitlines()
    result = {}
    current = None
    for line in lines:
        marker = next((s for s in SECTIONS[:-1] if re.match(r"^" + re.escape(s) + r"(?:\s*[:,]|$)", line)), None)
        if marker:
            if marker in result:
                raise ValueError("Duplicate recurring email section")
            current = marker
            result[current] = [line]
        elif line.strip() == "Will":
            current = "sign_off"
            result[current] = [line]
        elif current:
            result[current].append(line)
    return {k: "\n".join(v).strip() for k, v in result.items()}


def inventory(exemplars=None, site=None):
    exemplars = Path(exemplars or ROOT.parent / "exemplars")
    site = Path(site or ROOT.parent.parent / "emberwall-site")
    observations = []
    profiles = {}
    for path in sorted(exemplars.glob("*.md")):
        if path.name == "MANIFEST.md":
            observations.append({"path": str(path), "sha256": file_hash(path), "role": "inventory-not-voice",
                                 "document_words": count(body(path.read_text(encoding="utf-8")))})
            continue
        text = body(path.read_text(encoding="utf-8"))
        base = {"path": str(path), "sha256": file_hash(path), "body_words": count(text),
                "assistance": "Will-approved; assistance as recorded in exemplar/Run 0"}
        if path.name.startswith("email-"):
            sections = email_sections(text)
            base["recurring_words"] = count("\n".join(sections.values()))
            base["excluded"] = "Greeting and first-issue welcome before New this week"
            base["sections"] = {k: count(v) for k, v in sections.items()}
            for section, amount in base["sections"].items():
                profiles["email:" + section] = {"min": 1 if section == "sign_off" else max(1, math.floor(amount / 2)),
                    "max": 1 if section == "sign_off" else math.ceil(amount * 1.5), "status": "proposed",
                    "sample_count": 1, "observed": [amount], "exemplar": path.name,
                    "selector": "recurring section " + section,
                    "rationale": "Single exemplar: proposed half-to-1.5x observed section count; not empirical variability; Will must confirm before freeze"}
        elif path.name.startswith("zenodo-"):
            description = re.split(r"\n\s*Notes:", text, maxsplit=1)[0].strip()
            base["description_words"] = count(description)
            base["notes_words"] = count(text.split("Notes:", 1)[1]) if "Notes:" in text else None
        observations.append(base)
    z = [o["description_words"] for o in observations if "description_words" in o]
    profiles["zenodo"] = {"min": min(z), "max": max(z), "status": "derived", "sample_count": len(z), "observed": z,
        "selector": "body excluding Notes: version note", "rationale": "Observed min/max of four supplied descriptions; no round-number default"}
    note_counts = [o["notes_words"] for o in observations if o.get("notes_words") is not None]
    profiles["zenodo:related_text"] = {"min": 0, "max": math.ceil(max(note_counts) * 1.5), "status": "proposed", "sample_count": len(note_counts),
        "observed": note_counts, "rationale": "Only one version-notes exemplar; no standalone related-narrative exemplar; optional empty text allowed; Will confirms nonempty bound"}
    reading = site / "reading.qmd"
    blurbs = []
    for anchor in ("bansal", "vasconcelos"):
        line = next(s for s in reading.read_text(encoding="utf-8").splitlines() if "{#" + anchor + "}" in s)
        prose = line.split("} ", 1)[1]
        prose = prose[:prose.rfind(" [")]
        blurbs.append(count(prose))
    profiles["reading_entry"] = {"min": min(blurbs), "max": max(blurbs), "status": "derived", "sample_count": 2,
        "observed": blurbs, "exemplar_sha256": file_hash(reading), "selector": "#bansal/#vasconcelos bodies excluding author/linked title",
        "rationale": "Exact min/max from the two explicitly Will-written Run 0 blurbs; narrow and may hold legitimate longer drafts"}
    history = site / "notes/which-saturday/index.qmd"
    history_text = history.read_text(encoding="utf-8").split("## Version history", 1)[1]
    cells = [line.split("|")[3].strip() for line in history_text.splitlines() if re.match(r"\| 0\.[23] \|", line)]
    amounts = [count(cell) for cell in cells]
    profiles["version_history"] = {"min": min(amounts), "max": max(amounts), "status": "derived", "sample_count": len(amounts),
        "observed": amounts, "exemplar_sha256": file_hash(history), "selector": "Version history Change cells",
        "rationale": "Observed change-cell bounds; prior rows preserved, not subjected to new prose constraints"}
    profiles["email:subject"] = {"status": "missing", "sample_count": 0,
        "rationale": "No subject field in the supplied email body. Exact approved note-title pattern used in DRILL; Will confirms subject policy before freeze"}
    return {"kind": "DEVELOPMENT_PROFILES_NOT_FREEZE", "counter_version": COUNTER_VERSION,
            "observations": observations, "profiles": profiles, "profile_sha256": digest(profiles),
            "unconfirmed": [k for k, v in profiles.items() if v["status"] in ("proposed", "missing")]}


def check_length(text, profile, kind):
    if not profile or profile.get("status") not in ("derived", "adopted", "TEST_ONLY"):
        return None, {"reason": "Length/subject profile needs Will's confirmation"}
    if profile["status"] == "TEST_ONLY" and kind != "DRILL":
        return False, {"reason": "DRILL profile cannot qualify a field occurrence"}
    amount = count(text)
    return profile["min"] <= amount <= profile["max"], {"words": amount, "min": profile["min"], "max": profile["max"], "profile_status": profile["status"]}
