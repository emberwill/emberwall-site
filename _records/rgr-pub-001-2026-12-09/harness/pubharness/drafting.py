"""D34 executor boundary, deterministic check pipeline, and retained decisions."""
from copy import deepcopy
import re
from .checks import evaluate
from .core import Hold, contained, digest, file_hash, read_json, stamp
from .draft_checks import CONNECTIVES, LEXICON_VERSION, RUBRIC_ID, payload_text
from .exemplars import filter_exemplars, work_identity
from .profiles import EMAIL_FORMAT, adopted_profiles
from .email_subject import B6_VERSION, subject_sources, subject_instruction
from .review import ReviewStore
from .schema import manifest_errors, route
from .v03_schema import NEW_IDS, RULE_V03, VERSION


def source_format(note):
    body = re.sub(r"\A---\r?\n.*?\r?\n---\r?\n", "", note, count=1, flags=re.S)
    patterns = (r"\{\.note-meta\}", r"(?im)^\s*(?:Working note\s*[·|:]\s*)?version\s+\d+\.\d+",
                r"(?im)^\s*(?:date|date-modified|updated)\s*:\s*\d{4}-\d{2}-\d{2}")
    return {"visible_version_or_date_in_body": any(re.search(p, body) for p in patterns),
            "rule": "D33/C09: visible metadata must come from approved front matter/template, never a masked body edit"}


def source_record(text, role):
    return {"text": text, "role": role, "sha256": digest(text.encode("utf-8"))}


def context_from_inputs(manifest, root, support):
    """Only finalized input bytes plus approved typed structured support.

    support is caller's loaded, hashed support record; no provider or model calls.
    """
    artifact = manifest["variables"]["finalized_artifact"]
    if manifest["standing"]["check_versions"]["C28"] != B6_VERSION:
        raise Hold("C28 standing pin requires prospective B6 grant/read-back alignment")
    sources = {}
    voice_exemplars = []
    note = ""
    for f in artifact["finalized_input_manifest"]:
        p = contained(root, f["path"])
        if not p.is_file() or file_hash(p) != f["sha256"]:
            raise Hold("C01/C02: finalized input missing or changed")
        if f["role"] in ("note", "brief"):
            text = p.read_text(encoding="utf-8")
            sources[f["role"]] = source_record(text, f["role"])
            if f["role"] == "note":
                note = text
    # No arbitrary supporting dictionary can enter: its bytes must be in the manifest.
    expected_support = artifact["support_manifest"]
    for f in expected_support:
        p = contained(root, f["path"])
        if not p.is_file() or file_hash(p) != f["sha256"]:
            raise Hold("Approved supporting snapshot missing or changed")
        if f["role"] == "exemplar" and f["model_context"]:
            voice_exemplars.append({"path": f["path"], "sha256": f["sha256"], "text": p.read_text(encoding="utf-8")})
    allowed_support = [f for f in expected_support if f["role"] == "bibliography" and f["model_context"]]
    if len(allowed_support) != 1:
        raise Hold("One approved structured support snapshot required")
    support_path = contained(root, allowed_support[0]["path"])
    if file_hash(support_path) != allowed_support[0]["sha256"] or read_json(support_path) != support:
        raise Hold("Supporting facts changed or were not authorized")
    allowed_support_keys = {"bibliography", "prior_records", "placements", "existing_anchors", "person_forms", "identity_restrictions", "person_quote_authority",
                            "profiles", "rubric_evidence", "record_fields", "zenodo_metadata", "required_email_sections", "allowed_email_sections"}
    if set(support) != allowed_support_keys:
        raise Hold("Unrecognized supporting fact/context field")
    if set(support["bibliography"]) - set(artifact["citation_ids"]):
        raise Hold("Bibliographic source is absent from finalized note")
    for sid, facts in support["bibliography"].items():
        expected = manifest["variables"]["structured_site_update"]["bibliographic_record_hashes"].get(sid)
        if digest(facts) != expected or set(facts) != {"title", "authors", "year", "venue", "doi", "url", "provenance_sha256"}:
            raise Hold("Bibliographic snapshot hash/schema mismatch; external prose forbidden")
        if not ("#" + sid in note or "@" + sid in note or facts["doi"] in note or facts["url"] in note):
            raise Hold("Manifest source ID has no citation in the actual finalized note")
        sources["bib:" + sid] = source_record("\n".join(str(facts[k]) for k in facts), "bibliography")
    sources["records"] = source_record("\n".join(support["prior_records"]), "prior_records")
    facts = artifact["link_manifest"]
    # Factual manifest projection, never standing instructions/voice exemplars or secrets.
    manifest_text = "\n".join(str(x) for x in list(facts.values()) + list(support["record_fields"].values()))
    sources["manifest"] = source_record(manifest_text, "manifest")
    profiles = support["profiles"]
    if digest(profiles) != manifest["standing"]["drafting_terms"]["profile_sha256"]:
        raise Hold("Length profiles differ from exact standing terms")
    if manifest["kind"] != "DRILL" or profiles.get("email:subject", {}).get("status") != "TEST_ONLY":
        if profiles != adopted_profiles(manifest["standing"]["drafting_terms"]["profile_sha256"]):
            raise Hold("Operational context requires complete adopted r2 profiles")
    terms = manifest["standing"]["drafting_terms"]
    if terms["lexicon_sha256"] != digest(sorted(CONNECTIVES)) or terms["rubric_id"] != RUBRIC_ID or terms["counter_version"] != "RGR-PUB/visible-words/1":
        raise Hold("Executable lexicon/rubric/counter differs from standing versions")
    context = deepcopy(support)
    if context["rubric_evidence"]["finalized_note"] != note:
        raise Hold("Rubric evidence must cite the actual current finalized note")
    if context["rubric_evidence"]["previously_published"]:
        predecessor = artifact["predecessor"]
        evidence = context["rubric_evidence"]
        if predecessor["record_id"] != evidence["predecessor_record"] or predecessor["concept_doi"] != evidence["concept_doi"] or predecessor["source_sha256"] != evidence["predecessor_sha256"]:
            raise Hold("Predecessor identity/DOI/hash disagree across evidence")
        previous = [f for f in expected_support if f["role"] == "prior_records" and f["sha256"] == evidence["predecessor_sha256"]]
        if not previous:
            raise Hold("Actual predecessor source snapshot is missing")
        old_text = contained(root, previous[0]["path"]).read_text(encoding="utf-8")
        from .profiles import body
        context["rubric_evidence"]["prior_body_preserved"] = body(old_text) in body(note)
    voice_exemplars, exclusions = filter_exemplars(voice_exemplars, work_identity(artifact))
    context.update(sources=sources, note=note, source_format=source_format(note), manifest_links=list(facts.values()),
        voice_exemplars=voice_exemplars, exemplar_exclusions=exclusions,
        citation_ids=artifact["citation_ids"], title=artifact["title"], slug=artifact["note_slug"],
        version=support["record_fields"]["version"], note_url=facts["note"], version_doi=manifest["variables"]["zenodo_metadata"]["reserved_doi"])
    sources.update(subject_sources(artifact, root))
    context["profile_sha256"] = terms["profile_sha256"]
    context["kind"] = manifest["kind"]
    return context


def trace_for_text(text, context):
    """Scripted MOCK fixture helper only: emits exact token/URL trace annotations.

    Real executor annotations must come from its structured output; this never
    replaces an absent trace with a synthetic pass in the check pipeline.
    """
    from .draft_checks import URL, WORD, fact_candidates
    sources = context["sources"]
    spans = [(m.start(), m.end()) for m in URL.finditer(text)] + [(m.start(), m.end()) for m in WORD.finditer(text)] + [(a, b) for a, b, _, _ in fact_candidates(text)]
    traces = []
    for start, end in spans:
        token = text[start:end]
        for sid, source in sources.items():
            found = source["text"].find(token)
            if found >= 0:
                kind = "forecast" if source["role"] == "brief" else "fact"
                traces.append({"start": start, "end": end, "source_id": sid, "source_start": found, "source_end": found + len(token), "kind": kind})
                break
    return {"text": text, "sources": deepcopy(sources), "traces": traces, "manifest_links": context["manifest_links"],
        "person_forms": context["person_forms"], "identity_restrictions": context["identity_restrictions"],
        "person_quote_authority": context["person_quote_authority"]}


def check_element(element, snapshot, context, kind, overrides=()):
    payload = snapshot["payload"]
    stored_trace = snapshot["provenance"].get("trace_data")
    if snapshot["author"] == "Will":
        # A Will edit still needs explicit trace evidence, supplied at review edit.
        stored_trace = snapshot["provenance"].get("trace_data", stored_trace)
    if not stored_trace:
        return [evaluate("C32", None)]
    trace_data = deepcopy(stored_trace)
    if trace_data["text"] != payload_text(payload):
        return [evaluate("C32", {**trace_data, "text": payload_text(payload)})]
    if trace_data["sources"] != context["sources"] or trace_data["manifest_links"] != context["manifest_links"]:
        return [evaluate("C32", {**trace_data, "sources": {}})]
    # Parent derives privacy policy from approved context, never executor-supplied flags.
    trace_data.update(person_forms=context["person_forms"], identity_restrictions=context["identity_restrictions"], person_quote_authority=context["person_quote_authority"])
    common = {"payload": payload, "context": context, "kind": kind, "trace_data": trace_data, "element_type": element["type"],
        "prior_rows": context["prior_records"], "current_prior_rows": context["prior_records"], "author": snapshot["author"],
        "length_override": list(overrides)}
    t = element["type"]
    if t == "classification":
        data = {"proposal": payload, "evidence": context["rubric_evidence"], "source_format": context["source_format"]}
        return [evaluate("C31", data)]
    cid = "C28" if t == "email" else "C29" if t == "reading_entry" else "C30"
    return [evaluate(cid, common), evaluate("C32", trace_data)]


def check_store(manifest, store, context, *, approved=False):
    receipts = []
    state = store.state()
    for e in manifest["variables"]["structured_site_update"]["elements"]:
        if not e["required"]:
            continue
        s = state[e["element_id"]]
        revision = s.get("review", {}).get("approved_revision") if approved else s["drafts"][-1]["revision"] if s["drafts"] else None
        if not revision:
            receipts.append({**evaluate("C33", None), "element_id": e["element_id"]})
            continue
        for receipt in check_element(e, store.snapshot(revision), context, manifest["kind"], s["overrides"] if approved else ()):
            receipt["element_id"] = e["element_id"]
            receipts.append(receipt)
    if approved:
        receipts.append(evaluate("C33", {"manifest": manifest, "directory": str(store.directory)}))
    return receipts


def return_to_will(request_type, evidence):
    retained = {"quotation_consent", "new_claim", "missing_bibliography", "ambiguous_placement", "borderline_version",
                "correction", "retraction", "holiday_email", "missing_forward_brief", "source_format"}
    if request_type not in retained:
        return {"route": "operator", "authority_granted": False, "evidence": evidence}
    return {"route": "principal", "decision": request_type, "evidence": evidence, "draft_unresolved_content": False, "authority_granted": False}


def model_context(manifest, context, exemplars):
    """Positive projection: no alerts config, addresses, private support, labels or keys."""
    if exemplars != context["voice_exemplars"]:
        raise Hold("Only exact approved exemplar snapshots may enter model context")
    admitted, excluded = filter_exemplars(exemplars, work_identity(manifest["variables"]["finalized_artifact"]))
    if excluded:
        raise Hold("Same-work or unidentified voice exemplar cannot enter model context")
    return {"note": context["note"], "brief": context["sources"].get("brief", {}).get("text", ""),
        "bibliography": deepcopy(context["bibliography"]), "prior_records": deepcopy(context["prior_records"]),
        "voice_exemplars": deepcopy(admitted), "manifest_links": deepcopy(manifest["variables"]["finalized_artifact"]["link_manifest"]),
        "rubric_id": RUBRIC_ID, "rules": "Codex-authored R1/R2_REVISION/R2_ADDENDUM/R3_SITE/R3_METADATA/H_HOLD",
        "output_plan": deepcopy(manifest["variables"]["structured_site_update"]["elements"]),
        "trace_sources": deepcopy(context["sources"]),
        "trace_contract": {"text": "payload fields subject,text,blurb,change,description,related_text in that order joined by newline; absent fields omitted",
            "sources": "copy trace_sources exactly; offsets are Python Unicode character indices, end exclusive",
            "traces": "array of start,end,source_id,source_start,source_end,kind; exact contiguous equal source text; kind fact or forecast",
            "manifest_links": list(manifest["variables"]["finalized_artifact"]["link_manifest"].values()),
            "privacy": "Never expand identities or reuse a real-person quotation; brief authorizes only its exact Next line",
            "versions": "A v-prefixed prose version needs an exact trace of its complete numeric core to an approved source version. Trace the core without v when the source omits v."},
        "approved_structure": {k: deepcopy(context[k]) for k in ("record_fields", "zenodo_metadata", "profiles", "placements",
            "existing_anchors", "required_email_sections", "allowed_email_sections", "rubric_evidence")}
            | {"email_section_format": EMAIL_FORMAT,
               "email_subject": subject_instruction(context, manifest["kind"]),
               "profile_sha256": context["profile_sha256"], "kind": manifest["kind"],
               "exemplar_work_identity": work_identity(manifest["variables"]["finalized_artifact"])},
        "payload_contract": {
            "email": ["subject", "text"], "records_row": ["title", "slug", "version", "original_date", "updated_date", "doi", "text"],
            "version_history": ["version", "date", "change", "doi"], "classification": ["rubric_id", "rule_id", "leaf", "content_treatment", "deposit_action", "version"],
            "zenodo": ["description", "related_text", "metadata"],
            "reading_entry": ["source_id", "bibliography", "blurb", "placement", "chain_targets", "anchor", "ambiguous"]},
        "rubric_pairs": {"R1_INITIAL": ["initial_note", "new_record"], "R2_REVISION": ["revision", "new_version"],
            "R2_ADDENDUM": ["dated_addendum", "new_version"], "R3_SITE": ["site_only_fix", "none"],
            "R3_METADATA": ["metadata_only_fix", "metadata_correction"], "H_HOLD": ["hold", "hold"]}}
