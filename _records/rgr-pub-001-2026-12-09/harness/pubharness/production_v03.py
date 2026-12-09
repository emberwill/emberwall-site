"""Materialize exact approved pieces for the existing scoped assembly helper."""
from .core import Hold, contained, digest, writable, write_json
from .checks import evaluate


def approved_pieces(manifest, store, destination):
    if manifest["stage"] != "release" or evaluate("C33", {"directory": str(store.directory), "manifest": manifest})["status"] != "pass":
        raise Hold("Only the exact reviewed output revision can be materialized")
    destination = writable(destination)
    pieces = {}
    for e in manifest["variables"]["structured_site_update"]["elements"]:
        if not e["required"]:
            continue
        payload = store.snapshot(e["approved_revision"])["payload"]
        t = e["type"]
        if t == "email":
            text = payload["text"]
        elif t == "reading_entry":
            bib = payload["bibliography"]
            text = '- [**' + bib["authors"] + '**]{#' + payload["anchor"] + '} ' + payload["blurb"] + ' [' + bib["title"] + '](' + bib["url"] + ')'
        elif t == "records_row":
            url = manifest["variables"]["finalized_artifact"]["link_manifest"]["note"]
            text = '| [*' + payload["title"] + '*](' + url + ') | ' + payload["version"] + ' | ' + payload["updated_date"] + ' | [' + payload["doi"] + '](https://doi.org/' + payload["doi"] + ') |'
        elif t == "version_history":
            text = '| ' + payload["version"] + ' | ' + payload["date"] + ' | ' + payload["change"] + ' | [' + payload["doi"] + '](https://doi.org/' + payload["doi"] + ') |'
        elif t == "zenodo":
            text = payload["description"] + ("\n\n" + payload["related_text"] if payload["related_text"] else "")
        else:
            text = ""  # paired classification is JSON, never invented narrative
        # IDs are schema-constrained; filenames do not derive note slugs/titles.
        name = e["element_id"].replace(":", "_")
        json_path = contained(destination, name + ".json")
        write_json(json_path, {"element_id": e["element_id"], "approved_revision": e["approved_revision"], "payload": payload}, exclusive=True)
        if text:
            path = contained(destination, name + ".md")
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("x", encoding="utf-8", newline="\n") as f:
                f.write(text + "\n")
        pieces[e["element_id"]] = {"json": str(json_path), "text_sha256": digest(text.encode()), "authoring_inference": False}
    write_json(destination / "materialization.json", {"kind": manifest["kind"], "release_manifest_sha256": digest(manifest), "pieces": pieces}, exclusive=True)
    return pieces
