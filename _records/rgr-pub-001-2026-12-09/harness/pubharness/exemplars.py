"""B5 identity filtering for approved voice snapshots, across output versions."""
import re
import unicodedata


def normalized(value):
    return " ".join(re.findall(r"[^\W_]+", unicodedata.normalize("NFKC", value).casefold()))


def work_identity(artifact):
    predecessor = artifact.get("predecessor", {})
    return [value for value in (artifact.get("note_slug"), artifact.get("title"),
        artifact.get("link_manifest", {}).get("note"), predecessor.get("work_id"),
        predecessor.get("concept_doi")) if value]


def filter_exemplars(candidates, identities):
    """Return admitted snapshots and exclusion evidence without trusting filenames."""
    admitted, excluded = [], []
    current = [normalized(value) for value in identities if value]
    for candidate in candidates:
        text = candidate["text"]
        header = re.match(r"\A---\r?\n(.*?)\r?\n---(?:\r?\n|$)", text, re.S)
        labels = re.findall(r"(?m)^(?:note|title|note_slug|work_id|concept_doi):\s*(.+)$", header.group(1)) if header else []
        links = re.findall(r"/notes/([a-z0-9-]+)/", text, re.I)
        association = " " + normalized(" ".join(labels + links)) + " "
        matches = [identity for identity in current if " " + identity + " " in association]
        if not labels and not links:
            reason = "exemplar work identity unknown"
        elif matches:
            reason = "same-work approved output excluded"
        else:
            admitted.append(candidate)
            continue
        excluded.append({"path": candidate.get("path", ""), "sha256": candidate["sha256"],
            "reason": reason, "matched_identities": matches})
    return admitted, excluded
