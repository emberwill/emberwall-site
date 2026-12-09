"""C28–C34. Recorded evidence only; no semantic model or network fallback."""
from copy import deepcopy
import re
from .core import Hold, digest, instant
from .profiles import COUNTER_VERSION, WORD, check_length, email_sections, email_marker_failures, visible
from .v03_schema import RULE_V03, TYPES, errors, schemas
from .schema import validate
from .email_subject import subject_check

RUBRIC_ID = "RGR-PUB/v03-rubric/1-Codex"
B5_VERSION = "RGR-PUB-001/checks/B5/1"
B5_IDS = ("C28", "C30", "C31", "C32")
CLASSIFICATION_CONTRACT = "RGR-PUB/classification-payload/B5/1"
VERSION_GRAMMAR = "RGR-PUB/version-tokens/B5/1"
RUBRIC_PAIRS = {"R1_INITIAL": ("initial_note", "new_record"), "R2_REVISION": ("revision", "new_version"),
    "R2_ADDENDUM": ("dated_addendum", "new_version"), "R3_SITE": ("site_only_fix", "none"),
    "R3_METADATA": ("metadata_only_fix", "metadata_correction"), "H_HOLD": ("hold", "hold")}
CONNECTIVES = frozenset("a an the and or but if then than that this these those it its is are was were be been being to of for from in on at by with as into about which who what when where why how can may might will would should could do does did not no yes we i my our you your their his her they them he she also here there new updated earlier notes next planned read pdf doi version sign off all more most some one unchanged adds dated update previous initial publication other same first complete source text title given family name venue year claims methods counts revision addendum record description bibliography chain learning evidence note working practical short clear brief boundaries review week".split())
LEXICON_VERSION = "RGR-PUB/connectives/1"
NUMBER_WORDS = set("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty thirty forty fifty sixty seventy eighty ninety hundred thousand million billion percent percentage first second third fourth fifth sixth seventh eighth ninth tenth".split())
URL = re.compile(r"https?://[^\s<>\[\]{}\"()]+|(?<![\w/])/notes/[a-z0-9-]+/", re.I)
DOI = re.compile(r"10\.[0-9]{4,9}/[A-Za-z0-9._;():/-]+")
NUM = re.compile(r"(?<!\w)[+-]?(?:[$£€]\s*)?\d+(?:[.,:/-]\d+)*(?:%|\b)")
UNIT = r"(?:seconds?|minutes?|hours?|days?|weeks?|months?|years?|percent|metres?|meters?|kilometres?|kilometers?|kg|km|cm|mm|ms|degrees?|participants?|people|tasks?|records?|notes?|studies|sources?|citations?|words?)"
NUMBER_UNIT = re.compile(r"\b(?:\d+(?:\.\d+)?|" + "|".join(sorted(NUMBER_WORDS, key=len, reverse=True)) + r")\s+" + UNIT + r"\b", re.I)
CATEGORIES = {"factual", "overclaim", "voice", "placement", "version", "preference"}
VERSION_TOKEN = re.compile(r"(?<![\w./])v?(\d+\.\d+(?:\.\d+)?)(?!\w|\.[\w.])")


def version_tokens(text):
    excluded = [m.span() for pattern in (URL, DOI) for m in pattern.finditer(text)]
    return [m for m in VERSION_TOKEN.finditer(text)
            if not any(start < m.end() and m.start() < end for start, end in excluded)]


def prefixed_versions(text):
    return [m for m in version_tokens(text) if m.group().startswith("v")]


def combine(items):
    return False if any(value is False for value in items) else None if any(value is None for value in items) else True


def payload_text(payload):
    """Only publishable prose fields; trace/provenance/IDs never count as prose."""
    text = []
    for key in ("subject", "text", "blurb", "change", "description", "related_text"):
        if key in payload:
            text.append(payload[key])
    return "\n".join(text)


def quotation_spans(text):
    spans, stack, ambiguous = [], [], []
    opening = {'“': '”', '‘': '’'}
    for i, char in enumerate(text):
        if char in ("'", "’") and i > 0 and i + 1 < len(text) and text[i-1].isalnum() and text[i+1].isalnum():
            continue  # apostrophe, not a quote delimiter
        if stack and char == stack[-1][0]:
            _, start = stack.pop()
            spans.append({"start": start + 1, "end": i, "text": text[start + 1:i], "kind": "quotation"})
        elif char in opening:
            stack.append((opening[char], i))
        elif char in ('"', "'"):
            stack.append((char, i))
        elif char in ('”', '’'):
            ambiguous.append(i)
    ambiguous.extend(start for _, start in stack)
    block = []
    for line in text.splitlines():
        if re.match(r"^\s*>\s?", line):
            block.append(re.sub(r"^\s*>\s?", "", line))
        elif block:
            spans.append({"text": "\n".join(block), "kind": "blockquote"})
            block = []
    if block:
        spans.append({"text": "\n".join(block), "kind": "blockquote"})
    return spans, ambiguous


def fact_candidates(text):
    candidates = []
    versions = prefixed_versions(text)
    candidates.extend((m.start(1), m.end(1), "version", m.group(1)) for m in versions)
    for kind, pattern in (("url", URL), ("doi", DOI), ("number", NUM), ("number_unit", NUMBER_UNIT)):
        for match in pattern.finditer(text):
            if kind == "number" and any(m.start() <= match.start() < m.end() for m in versions):
                continue
            token = match.group().rstrip(".,;!")
            while token.endswith(")") and token.count(")") > token.count("("):
                token = token[:-1]
            candidates.append((match.start(), match.start() + len(token), kind, token))
    for match in WORD.finditer(text):
        token = match.group()
        if token.casefold() in NUMBER_WORDS:
            candidates.append((match.start(), match.end(), "number_word", token))
        elif token[0].isupper() and token.casefold() not in CONNECTIVES:
            candidates.append((match.start(), match.end(), "name_or_title", token))
    return candidates


def trace_check(data):
    text, sources, traces = data["text"], data["sources"], data["traces"]
    if not text or not sources or not all(isinstance(s, dict) and set(s) == {"text", "role", "sha256"} for s in sources.values()):
        return None, {"reason": "Trace source inventory incomplete"}
    failures, unknown = [], []
    for sid, source in sources.items():
        if digest(source["text"].encode("utf-8")) != source["sha256"]:
            failures.append({"source": sid, "reason": "Source snapshot bytes changed"})
        if source["role"] not in ("note", "manifest", "prior_records", "bibliography", "brief"):
            failures.append({"source": sid, "reason": "Exemplar/external prose is not factual evidence"})
    covered = []
    valid_traces = []
    for trace in traces:
        if set(trace) != {"start", "end", "source_id", "source_start", "source_end", "kind"}:
            failures.append({"reason": "Unrecognized trace field"})
            continue
        if trace["kind"] not in ("fact", "quotation", "number", "date", "doi", "version", "name", "title", "url", "forecast"):
            failures.append({"reason": "Unrecognized fact trace kind"})
            continue
        start, end = trace["start"], trace["end"]
        sid = trace["source_id"]
        if sid not in sources or not isinstance(start, int) or not isinstance(end, int) or not 0 <= start < end <= len(text):
            failures.append({"reason": "Invalid trace span/source"})
            continue
        source = sources[sid]
        ss, se = trace["source_start"], trace["source_end"]
        if not isinstance(ss, int) or not isinstance(se, int) or not 0 <= ss < se <= len(source["text"]):
            failures.append({"reason": "Invalid source offsets"})
            continue
        if text[start:end] != source["text"][ss:se]:
            failures.append({"span": [start, end], "reason": "Exact fact/source text mismatch"})
            continue
        if source["role"] == "brief":
            line = text[text.rfind("\n", 0, start) + 1:text.find("\n", end) if "\n" in text[end:] else len(text)]
            if not line.startswith("Next") or trace["kind"] != "forecast":
                failures.append({"reason": "Brief authorizes only its explicit forward-looking line"})
                continue
        covered.append((start, end, sid))
        valid_traces.append((start, end, sid, ss))
    source_versions = {sid: version_tokens(source["text"]) for sid, source in sources.items()}
    for match in prefixed_versions(text):
        core = match.group(1)
        permitted = any(v.group(1) == core for versions in source_versions.values() for v in versions)
        if not permitted:
            failures.append({"token": match.group(), "reason": "Version absent from permitted sources/manifest"})
        whole = any(start <= match.start(1) and match.end(1) <= end for start, end, _, _ in valid_traces)
        if not whole and any(start < match.end() and match.start() < end for start, end, _, _ in valid_traces):
            failures.append({"token": match.group(), "reason": "Version trace covers only part of the token"})
        for start, end, sid, ss in valid_traces:
            if start <= match.start(1) and match.end(1) <= end:
                source_start = ss + match.start(1) - start
                source_end = source_start + len(core)
                if not any(v.span(1) == (source_start, source_end) and v.group(1) == core for v in source_versions[sid]):
                    failures.append({"token": match.group(), "reason": "Version trace is a partial or non-version source span"})
    for start, end, kind, token in fact_candidates(text):
        if not any(a <= start and end <= b for a, b, _ in covered):
            unknown.append({"span": [start, end], "token": token, "kind": kind, "reason": "Untraced fact/name/title"})
    allowed_urls = set(data["manifest_links"])
    for match in URL.finditer(text):
        url = match.group().rstrip(".,;!")
        if url not in allowed_urls:
            failures.append({"url": url, "reason": "URL/slug absent from manifest; title-derived paths forbidden"})
    for line in text.splitlines():
        if re.search(r"\b(?:Next\b|planned for\b|next week\b|coming (?:next|soon)\b)", line, re.I):
            brief = [s["text"] for s in sources.values() if s["role"] == "brief"]
            if not any(line.strip() in [b.strip() for b in s.splitlines()] for s in brief):
                failures.append({"reason": "Forward-looking line needs exact weekly brief authority", "line": line})
    quotes, malformed = quotation_spans(text)
    note_texts = [s["text"] for s in sources.values() if s["role"] == "note"]
    for quote in quotes:
        source_quote_texts = [q["text"] for s in note_texts for q in quotation_spans(s)[0]]
        if not any(quote["text"] in s for s in note_texts + source_quote_texts):
            failures.append({"quote": quote["text"], "reason": "Quotation is not exact finalized note text"})
        if data["person_forms"] and any(form in quote["text"] for form in data["person_forms"]) and not data["person_quote_authority"]:
            failures.append({"reason": "Real-person quotation reuse returns to Will"})
    if malformed:
        unknown.append({"reason": "Ambiguous/unclosed quotation delimiters", "positions": malformed})
    for full, permitted in data["identity_restrictions"].items():
        if full in text and full != permitted:
            failures.append({"reason": "Expanded or disallowed person identity", "permitted": permitted})
    vocabulary = {w.casefold() for s in sources.values() for w in WORD.findall(s["text"])} | CONNECTIVES
    vocabulary_text = visible(text)
    for version in reversed(prefixed_versions(vocabulary_text)):
        vocabulary_text = vocabulary_text[:version.start()] + " " * len(version.group()) + vocabulary_text[version.end():]
    for match in WORD.finditer(vocabulary_text):
        if match.group().casefold() not in vocabulary:
            unknown.append({"token": match.group(), "reason": "Outside frozen source/connective vocabulary"})
    return (False if failures else None if unknown else True), {"failures": failures, "unknown_coverage": unknown,
        "quotation_count": len(quotes), "fact_candidates": len(fact_candidates(text)), "trace_count": len(traces),
        "lexicon_version": LEXICON_VERSION, "lexicon_sha256": digest(sorted(CONNECTIVES)),
        "version_grammar": VERSION_GRAMMAR,
        "semantic_faithfulness": "not established; Will reviews paraphrase/tone/overclaim/placement"}


def rubric(data):
    p, e = data["proposal"], data["evidence"]
    if "rubric_id" not in p:
        return False, {"reason": "Missing rubric_id", "classification_contract": CLASSIFICATION_CONTRACT}
    if set(p) != {"rubric_id", "rule_id", "leaf", "content_treatment", "deposit_action", "version"} or not all(isinstance(v, str) for v in p.values()):
        return False, {"reason": "Unrecognized classification field or type", "classification_contract": CLASSIFICATION_CONTRACT}
    if p["rubric_id"] != RUBRIC_ID:
        return False, {"reason": "Rubric version mismatch", "classification_contract": CLASSIFICATION_CONTRACT}
    if p["rule_id"] != p["leaf"]:
        return False, {"reason": "Selected rule_id differs from leaf", "classification_contract": CLASSIFICATION_CONTRACT}
    if data["source_format"]["visible_version_or_date_in_body"]:
        return False, {"reason": "D33: version/date in source body; approved template or re-finalization required", "return_to": "Will"}
    pairs = RUBRIC_PAIRS
    if p["leaf"] not in pairs or (p["content_treatment"], p["deposit_action"]) != pairs[p["leaf"]]:
        return False, {"reason": "Unmapped content/deposit pair"}
    if e["ambiguous"] or p["leaf"] in ("H_HOLD", "R3_SITE", "R3_METADATA") or e["holiday_impact"]:
        return False, {"reason": "Retained/borderline decision", "return_to": "Will", "leaf": p["leaf"]}
    if not re.fullmatch(r"\d+\.\d+(?:\.\d+)?", p["version"]):
        return False, {"reason": "D20 numeric version required"}
    if not e["identity_lookup_complete"]:
        return None, {"reason": "Slug alone cannot prove an unpublished work"}
    if p["leaf"] == "R1_INITIAL":
        ok = not e["previously_published"] and not e["predecessor_record"] and p["version"] == "0.1"
    else:
        if not e["previously_published"] or not e["predecessor_record"] or not e["concept_doi"] or not e["predecessor_sha256"]:
            return None, {"reason": "Existing-work identity/concept/predecessor evidence incomplete"}
        old = [int(x) for x in e["previous_version"].split(".")]
        expected_version = str(old[0]) + "." + str(old[1] + 1)
        ok = p["version"] == expected_version and bool(e["changed_spans"])
        for span in e["changed_spans"]:
            if span not in e["finalized_note"]:
                ok = False
        if p["leaf"] == "R2_ADDENDUM":
            ok &= bool(e["addendum_marker"]) and e["addendum_marker"] in e["finalized_note"] and e["prior_body_preserved"]
        else:
            ok &= not e["addendum_marker"] and e["revision_intent"]
    return ok, {"leaf": p["leaf"], "content_treatment": p["content_treatment"], "deposit_action": p["deposit_action"],
                "classification_contract": CLASSIFICATION_CONTRACT,
                "binding_choice": "Will exact-output approval; not mechanically established materiality"}


def evaluate_new(cid, data):
    if cid == "C32":
        return trace_check(data)
    if cid == "C31":
        okay, observed = rubric(data)
        return okay, {**observed, "classification_contract": CLASSIFICATION_CONTRACT}
    if cid == "C34":
        grant, request = data["grant"], data["request"]
        bad = validate(grant, schemas()["standing-grant-v03"])
        for key, expected in request["structured_constraints"].items():
            if grant["standing"].get(key) != expected:
                bad.append("Explicit request constraint differs: " + key)
        permitted = set(request["sentences"])
        for permission in grant["standing"]["permissions"]:
            refs = grant["permission_sources"].get(permission, [])
            if not refs or not set(refs).issubset(permitted):
                bad.append("Permission has no valid original request source")
        if not request["structured_constraints"] or not permitted:
            return None, {"reason": "Pre-review original request evidence incomplete"}
        return not bad, {"issues": bad, "scope": "mechanical formation admission only", "semantic_completeness": "not established", "rule_version": RULE_V03}
    if cid == "C33":
        from .review import verify_review
        return verify_review(data)
    payload, context, kind = data["payload"], data["context"], data["kind"]
    text = payload_text(payload)
    trace_ok, trace_observed = trace_check(data["trace_data"])
    unknowns, failures = [], []
    subject_observed = None
    def length(text, profile):
        ok, observed = check_length(text, profile, kind)
        overrides = data.get("length_override", [])
        if ok is False and data.get("author") == "Will" and any(o.get("principal") == "Will" and o.get("rule") == "length" and o.get("reason") for o in overrides):
            return True, {**observed, "original_status": "fail", "applicability": "explicit Will-authored length override; original receipt retained"}
        return ok, observed
    if re.search(r"RESERVE[-_]DOI|PLACEHOLDER|\{\{", text, re.I):
        failures.append("Unresolved draft placeholder")
    if cid == "C28":
        if set(payload) != {"subject", "text"}:
            failures.append("Unrecognized email output field")
        for value in (context["title"], context["note_url"], context["version_doi"]):
            if value not in text:
                failures.append("Required email identity/link missing: " + value)
        subject_ok, subject_observed = subject_check(context, kind, payload["subject"])
        if subject_ok is False: failures.append(subject_observed["reason"])
        if subject_ok is None: unknowns.append(subject_observed["reason"])
        failures.extend(email_marker_failures(payload["text"]))
        sections = email_sections(payload["text"])
        required = set(context["required_email_sections"])
        if not required.issubset(sections) or set(sections) - set(context["allowed_email_sections"]):
            failures.append("Recurring email section pattern differs from manifest")
        lengths = {}
        for section, content in sections.items():
            ok, observed = length(content, context["profiles"].get("email:" + section))
            lengths[section] = observed
            if ok is False: failures.append("Email section length: " + section)
            if ok is None: unknowns.append("Email section profile: " + section)
    elif cid == "C29":
        required_fields = {"source_id", "bibliography", "blurb", "placement", "chain_targets", "anchor", "ambiguous"}
        if set(payload) != required_fields:
            failures.append("Unrecognized/incomplete Reading payload")
        sid = payload["source_id"]
        if sid not in context["citation_ids"] or sid not in context["bibliography"]:
            failures.append("Source absent from note bibliography")
        elif payload["bibliography"] != context["bibliography"][sid]:
            failures.append("Bibliographic facts differ from structured record")
        fields = ("title", "authors", "year", "venue", "doi", "url", "provenance_sha256")
        if any(not payload["bibliography"].get(field) for field in fields):
            unknowns.append("Missing structured bibliographic field/provenance")
        if any(k in payload["bibliography"] for k in ("abstract", "full_text", "source_text")):
            failures.append("External narrative is forbidden")
        if payload["ambiguous"]:
            failures.append("Ambiguous placement returns to Will")
        if payload["placement"] not in context["placements"] or any(target not in context["manifest_links"] for target in payload["chain_targets"]):
            failures.append("Placement/chain target absent from approved existing inventory")
        if payload["anchor"] in context["existing_anchors"] or not re.fullmatch(r"[a-zA-Z0-9_-]+", payload["anchor"]):
            failures.append("Nonunique or malformed anchor")
        ok, lengths = length(payload["blurb"], context["profiles"].get("reading_entry"))
        if ok is False: failures.append("Reading length")
        if ok is None: unknowns.append("Reading profile")
    elif cid == "C30":
        t = data["element_type"]
        lengths = {}
        if t == "records_row":
            if set(payload) != {"title", "slug", "version", "original_date", "updated_date", "doi", "text"}:
                failures.append("Records row schema")
            for key in ("title", "slug", "version", "original_date", "updated_date", "doi"):
                if payload[key] != context["record_fields"][key]:
                    failures.append("Records field mismatch: " + key)
            if data["prior_rows"] != data["current_prior_rows"]:
                failures.append("Published history changed")
        elif t == "version_history":
            if set(payload) != {"version", "date", "change", "doi"}:
                failures.append("Version-history schema")
            if payload["version"] != context["version"] or payload["doi"] != context["version_doi"] or payload["date"] != context["record_fields"]["updated_date"]:
                failures.append("Version-history identity")
            ok, lengths = length(payload["change"], context["profiles"].get(t))
            if ok is False: failures.append("Version-history length")
            if ok is None: unknowns.append("Version-history profile")
        elif t == "zenodo":
            if set(payload) != {"description", "related_text", "metadata"}:
                failures.append("Zenodo narrative schema")
            if payload["metadata"] != context["zenodo_metadata"]:
                failures.append("C17 structured metadata disagreement")
            for field, profile in (("description", "zenodo"), ("related_text", "zenodo:related_text")):
                ok, observed = length(payload[field], context["profiles"].get(profile))
                lengths[field] = observed
                if ok is False: failures.append("Zenodo length: " + field)
                if ok is None and payload[field]: unknowns.append("Zenodo profile: " + field)
        else:
            failures.append("Unexpected C30 element type")
    else:
        raise ValueError("Unknown draft check")
    ok = combine([False if failures else None if unknowns else True, trace_ok])
    observed = {"failures": failures, "unknown": unknowns, "lengths": lengths, "trace": trace_observed}
    if cid == "C28": observed["subject"] = subject_observed
    return ok, observed
