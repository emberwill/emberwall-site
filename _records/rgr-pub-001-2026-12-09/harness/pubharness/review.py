"""D36 immutable revision ledger, principal edits, scoped overrides and both diffs."""
from copy import deepcopy
import difflib
from .core import ROOT, Hold, append, digest, file_hash, halifax, instant, lock, now, read_json, rows, stamp, writable, write_json
from .ledger import HumanTime

CATEGORIES = {"factual", "overclaim", "voice", "placement", "version", "preference"}


def logical_plan(elements):
    return [{k: e[k] for k in ("element_id", "type", "source_id", "required", "not_applicable_reason")} for e in elements]


def patch(before, after):
    import json
    text = lambda value: json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    return "".join(difflib.unified_diff(text(before).splitlines(True), text(after).splitlines(True), fromfile="before", tofile="after"))


class ReviewStore:
    def __init__(self, directory, elements=None, *, kind="DRILL"):
        self.directory = writable(directory)
        self.path = self.directory / "events.jsonl"
        self.plan_path = self.directory / "plan.json"
        if not self.plan_path.exists():
            if elements is None:
                raise Hold("Missing predeclared element inventory")
            write_json(self.plan_path, {"kind": kind, "elements": logical_plan(elements)}, exclusive=True)
        self.plan = read_json(self.plan_path)
        self.kind = self.plan["kind"]
        if elements is not None and self.plan["elements"] != logical_plan(elements):
            raise Hold("Logical output inventory cannot change after drafting begins")

    def events(self):
        previous = "0" * 64
        values = rows(self.path)
        for index, event in enumerate(values):
            unsigned = {k: v for k, v in event.items() if k != "sha256"}
            if event["sequence"] != index + 1 or event["previous_sha256"] != previous or digest(unsigned) != event["sha256"]:
                raise Hold("Review ledger chain changed")
            previous = event["sha256"]
        return values

    def add(self, event_type, at=None, **fields):
        events = self.events()
        event = {"kind": self.kind, "sequence": len(events) + 1, "previous_sha256": events[-1]["sha256"] if events else "0" * 64,
                 "event": event_type, "at": stamp(at), **fields}
        event["sha256"] = digest(event)
        append(self.path, event)
        return event

    def state(self):
        state = {e["element_id"]: {"plan": e, "drafts": [], "review_edits": [], "observations": [], "overrides": []} for e in self.plan["elements"]}
        for event in self.events():
            eid = event.get("element_id")
            if eid is None:
                continue
            if eid not in state:
                raise Hold("Unknown element in ledger")
            s = state[eid]
            if event["event"] == "executor_revision":
                s["drafts"].append(event)
            elif event["event"] == "review_edit":
                s["review_edits"].append(event)
            elif event["event"] == "review_decision":
                if "review" in s:
                    raise Hold("Review decision duplicated; use new approval cycle explicitly")
                s["review"] = event
            elif event["event"] == "override":
                s["overrides"].append(event)
            elif event["event"] == "release_observation":
                s["release"] = event
            elif event["event"] == "post_release_observation":
                s["observations"].append(event)
        return state

    def snapshot(self, revision):
        value = read_json(self.directory / "revisions" / (revision + ".json"))
        if digest(value) != revision:
            raise Hold("Immutable output revision bytes changed")
        return value

    def save_snapshot(self, payload, author, provenance, at):
        captured = at or now()
        value = {"kind": self.kind, "payload": payload, "author": author, "at": stamp(captured),
                 "at_halifax": halifax(captured).isoformat(), "provenance": provenance}
        revision = digest(value)
        target = self.directory / "revisions" / (revision + ".json")
        if not target.exists():
            write_json(target, value, exclusive=True)
        return revision

    def draft(self, element_id, payload, trace_data, *, model="SCRIPTED_MOCK", settings="SCRIPTED", prompt_sha256=None,
              repair=False, defect_refs=(), at=None, live_provenance=None):
        with lock(self.directory / "mutation-lock"):
            s = self.state()[element_id]
            if any(e["event"] == "review_started" for e in self.events()) or "review" in s:
                raise Hold("Executor handoff is immutable after human review begins")
            if len(s["drafts"]) >= 2 or bool(s["drafts"]) != repair or (repair and not defect_refs):
                raise Hold("One initial draft and one concrete-check-directed repair only")
            if self.kind not in ("DRILL", "DEVELOPMENT"):
                raise Hold("Production drafting remains disabled until freeze")
            if model != "SCRIPTED_MOCK" and (not isinstance(live_provenance, dict) or
                    live_provenance.get("executor_family") != "Gemini" or
                    live_provenance.get("model") != model or not live_provenance.get("generation_id") or
                    live_provenance.get("prompt_sha256") != prompt_sha256):
                raise Hold("Pinned live executor provenance required")
            provenance = {"model": model, "settings": settings, "prompt_sha256": prompt_sha256 or digest({"element": element_id}),
                          "executor_family": "scripted mock; no Google model invocation", "generation_id": element_id + (":repair" if repair else ":initial"),
                          "input_evidence_sha256": digest(trace_data.get("sources", {})),
                          "transport_attempts": [{"attempt": 1, "transport": "SCRIPTED_MOCK", "status": "returned"}],
                          "trace_data": deepcopy(trace_data), "defect_refs": list(defect_refs), "revision_kind": "repair" if repair else "initial"}
            if model != "SCRIPTED_MOCK":
                provenance.update(deepcopy(live_provenance))
                provenance.update(trace_data=deepcopy(trace_data), defect_refs=list(defect_refs),
                                  revision_kind="repair" if repair else "initial")
            revision = self.save_snapshot(payload, "executor", provenance, at)
            self.add("executor_revision", at, element_id=element_id, revision=revision, repair=repair)
            return revision

    def begin(self, occurrence, at=None):
        if any(e["event"] == "review_started" for e in self.events()):
            raise Hold("Review already started")
        if any(e["required"] and not self.state()[e["element_id"]]["drafts"] for e in self.plan["elements"]):
            raise Hold("Missing required executor handoff")
        HumanTime(self.directory / "time").start("draft-review", "publication_review_decisions", occurrence,
            "draft_review_edit_category_override", at=at)
        return self.add("review_started", at, occurrence=occurrence)

    def edit(self, element_id, payload, categories, material, *, reason="", warnings_acknowledged=(), trace_data=None, at=None):
        with lock(self.directory / "mutation-lock"):
            if not (self.directory / "time/active-interval.json").exists():
                raise Hold("Start the timed review before Will edits")
            if not categories or not set(categories).issubset(CATEGORIES) or material not in ("yes", "no", "unknown"):
                raise Hold("Will supplies correction categories and materiality")
            s = self.state()[element_id]
            if "review" in s:
                raise Hold("Post-approval edit requires a new approval cycle; preserve this decision")
            previous = s["review_edits"][-1]["revision"] if s["review_edits"] else s["drafts"][-1]["revision"]
            before = self.snapshot(previous)
            revision = self.save_snapshot(payload, "Will", {"categories": list(categories), "material": material, "reason": reason,
                "warnings_acknowledged": list(warnings_acknowledged), "trace_data": deepcopy(trace_data)}, at)
            difference = patch(before["payload"], payload)
            if not difference:
                raise Hold("No correction text changed")
            self.add("review_edit", at, element_id=element_id, before_revision=previous, revision=revision,
                diff=difference, categories=list(categories), material=material, reason=reason, warnings_acknowledged=list(warnings_acknowledged))
            return revision

    def override(self, element_id, rule, before_revision, after_revision, reason, *, at=None):
        if rule != "length" or not reason:
            raise Hold("Only explicit executor-length overrides are allowed; safety/authority cannot be waived")
        s = self.state()[element_id]
        if not s["review_edits"] or s["review_edits"][-1]["revision"] != after_revision or self.snapshot(after_revision)["author"] != "Will":
            raise Hold("Override must bind Will's current exact edited revision")
        if before_revision != s["drafts"][-1]["revision"]:
            raise Hold("Override must retain the actual executor handoff hash")
        observed = [e for e in self.events() if e["event"] == "review_check_observation" and e.get("element_id") == element_id and e.get("revision") == after_revision]
        if not any(c["status"] == "fail" and any("length" in reason.lower() for reason in c.get("observed", {}).get("failures", [])) for e in observed for c in e["checks"]):
            raise Hold("Retain the actual failed length-check receipt before recording its authoring override")
        return self.add("override", at, element_id=element_id, principal="Will", rule=rule,
                        before_revision=before_revision, after_revision=after_revision, reason=reason)

    def record_review_checks(self, element_id, revision, checks, at=None):
        self.snapshot(revision)
        return self.add("review_check_observation", at, element_id=element_id, revision=revision, checks=deepcopy(checks))

    def decide(self, element_id, disposition, *, at=None):
        with lock(self.directory / "mutation-lock"):
            if not (self.directory / "time/active-interval.json").exists():
                raise Hold("Start the timed review first")
            s = self.state()[element_id]
            if disposition not in ("accepted_as_is", "edited_by_will", "rejected") or "review" in s:
                raise Hold("Invalid/duplicate review disposition")
            if bool(s["review_edits"]) != (disposition == "edited_by_will") and disposition != "rejected":
                raise Hold("Disposition must match the actual authoring diff")
            handoff = s["drafts"][-1]["revision"]
            approved = s["review_edits"][-1]["revision"] if s["review_edits"] else handoff
            return self.add("review_decision", at, element_id=element_id, principal="Will", disposition=disposition,
                first_revision=s["drafts"][0]["revision"], handoff_revision=handoff, approved_revision="" if disposition == "rejected" else approved,
                review_diff=patch(self.snapshot(handoff)["payload"], self.snapshot(approved)["payload"]))

    def close(self, at=None):
        if any(e["required"] and "review" not in self.state()[e["element_id"]] for e in self.plan["elements"]):
            raise Hold("Every required element needs a review decision")
        interval = HumanTime(self.directory / "time").stop(at=at)
        return self.add("review_closed", at, interval=interval)

    def release_observation(self, element_id, *, at=None):
        s = self.state()[element_id]
        if not s.get("review", {}).get("approved_revision"):
            raise Hold("Cannot record a release without approved text")
        if "release" in s:
            raise Hold("Original released evidence cannot be replaced")
        return self.add("release_observation", at, element_id=element_id, revision=s["review"]["approved_revision"],
                        observed_state="SIMULATED_RELEASE" if self.kind == "DRILL" else "provided_observation")

    def observe_later(self, element_id, payload, surface, categories=(), material="unknown", *, provider_edit_time=None, at=None):
        if surface not in ("site", "zenodo", "email_archive"):
            raise Hold("Unknown public correction surface")
        if material not in ("yes", "no", "unknown") or not set(categories).issubset(CATEGORIES):
            raise Hold("Correction category/materiality invalid")
        s = self.state()[element_id]
        if "release" not in s:
            raise Hold("Original release observation required")
        at = at or now()
        approved = s["release"]["revision"]
        surface_history = [o for o in s["observations"] if o["surface"] == surface]
        previous = surface_history[-1]["revision"] if surface_history else approved
        revision = self.save_snapshot(payload, "observed_public_editor_unknown", {"surface": surface}, at)
        return self.add("post_release_observation", at, element_id=element_id, surface=surface, approved_revision=approved,
            previous_revision=previous, revision=revision, approved_to_observed_diff=patch(self.snapshot(approved)["payload"], payload),
            successive_diff=patch(self.snapshot(previous)["payload"], payload), categories=list(categories), material=material,
            action_id=element_id + ":observe:" + surface, provider_editor="unknown", related_correction_grant="unknown",
            first_observed_at=stamp(at), provider_edit_time=provider_edit_time or "unknown",
            outside_cutoff=at >= instant("2026-12-27T04:00:00+00:00"), observation_coverage="snapshot only; intermediate edits may be unknown",
            public_action_authorized=False)

    def closure_digest(self):
        events = self.events()
        closed = [e for e in events if e["event"] == "review_closed"]
        if not closed:
            raise Hold("Review is not closed")
        return closed[-1]["sha256"]

    def reopen(self, destination, occurrence, at=None):
        """New timed approval cycle, preserving initial executor provenance.

        Does not create a token or authorize a public correction. The old closed
        ledger remains immutable; already released content needs new authority.
        """
        states = self.state()
        if any("release" in s for s in states.values()):
            raise Hold("Post-release corrections require principal authority, not private review reopening")
        self.closure_digest()
        target = writable(destination)
        if target.exists():
            raise Hold("A new approval-cycle directory is required")
        other = ReviewStore(target, self.plan["elements"], kind=self.kind)
        other.add("prior_review_cycle", at, previous_directory=str(self.directory), previous_closure_sha256=self.closure_digest())
        for eid, s in states.items():
            for d in s["drafts"]:
                snapshot = self.snapshot(d["revision"])
                write_json(other.directory / "revisions" / (d["revision"] + ".json"), snapshot, exclusive=True)
                other.add("executor_revision", at, element_id=eid, revision=d["revision"], repair=d["repair"], imported_not_regenerated=True)
        other.begin(occurrence, at=at)
        for eid, s in states.items():
            if s["review_edits"]:
                prior = self.snapshot(s["review_edits"][-1]["revision"])
                provenance = prior["provenance"]
                other.edit(eid, prior["payload"], provenance["categories"], provenance["material"], reason=provenance["reason"],
                           warnings_acknowledged=provenance["warnings_acknowledged"], trace_data=provenance["trace_data"], at=at)
        return other

    def apply_to_manifest(self, manifest):
        result = deepcopy(manifest)
        state = self.state()
        for element in result["variables"]["structured_site_update"]["elements"]:
            s = state[element["element_id"]]
            element.update(first_executor_revision=s["drafts"][0]["revision"] if s["drafts"] else "",
                pre_review_executor_revision=s["drafts"][-1]["revision"] if s["drafts"] else "",
                approved_revision=s.get("review", {}).get("approved_revision", ""), release_revision=s.get("release", {}).get("revision", ""))
        result["stage"] = "release"
        result["variables"]["structured_site_update"]["review_ledger_sha256"] = self.closure_digest()
        return result


def verify_review(data):
    directory, manifest = data["directory"], data["manifest"]
    try:
        store = ReviewStore(directory, manifest["variables"]["structured_site_update"]["elements"])
        state = store.state()
        events = store.events()
        closed = store.closure_digest()
        if manifest["variables"]["structured_site_update"]["review_ledger_sha256"] != closed:
            return False, {"reason": "Release does not bind the exact closed review ledger"}
        for element in manifest["variables"]["structured_site_update"]["elements"]:
            if not element["required"]:
                continue
            s = state[element["element_id"]]
            review = s.get("review")
            if not review or not s["drafts"]:
                return None, {"reason": "Required review/draft missing"}
            if review["disposition"] == "rejected" or not review["approved_revision"]:
                return False, {"reason": "Rejected required output"}
            if element["first_executor_revision"] != s["drafts"][0]["revision"] or element["pre_review_executor_revision"] != review["handoff_revision"] or element["approved_revision"] != review["approved_revision"]:
                return False, {"reason": "Release output hash differs from actual reviewed revisions"}
            for revision in (s["drafts"][0]["revision"], review["handoff_revision"], review["approved_revision"]):
                store.snapshot(revision)
            for edit in s["review_edits"]:
                if not edit["categories"] or edit["material"] == "unknown":
                    return None, {"reason": "Will's correction category/materiality remains unknown"}
            for override in s["overrides"]:
                if override["rule"] != "length" or override["after_revision"] != review["approved_revision"] or not override["reason"]:
                    return False, {"reason": "Unscoped or stale authoring override"}
        return True, {"review_ledger_sha256": closed, "reviewed_elements": len(state), "principal": "Will", "local_trust": True}
    except (Hold, ValueError, OSError) as exc:
        return False, {"reason": str(exc)}
