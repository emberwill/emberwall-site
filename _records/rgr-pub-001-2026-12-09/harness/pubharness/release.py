from __future__ import annotations
from datetime import timedelta
from .adapters import Ambiguous, Transient
from .checks import evaluate
from .core import ROOT, Hold, append, digest, instant, lock, ordinary_window, read_json, rows, stamp, writable, write_json
from .records import cutoff_eligible

PRECHECKS = ("C01", "C02", "C03", "C05", "C06", "C08", "C09", "C10", "C11", "C12", "C13", "C14",
             "C15", "C16", "C17", "C18", "C20", "C26", "C27")
TARGET = {"zenodo": "published", "main": "merged", "email": "sent"}


class TestClock:
    __test__ = False
    def __init__(self, value):
        self.value = instant(value)
        self.waits = []

    def now(self):
        return self.value

    def wait(self, seconds):
        self.waits.append(seconds)
        self.value += timedelta(seconds=seconds)


class Release:
    """Window/token/C21 gated stand-in release. EVALUATION is intentionally closed.

    Durable intent is fsynced before submit. A crash leaves an uncertain action,
    reconciled using the SAME provider ID before any possible retry.
    """
    def __init__(self, directory, manifest, grant, packet, token, signing_key, provider, clock,
                 evidence_builder, verifier, git_adapter=None, release_commit=None, global_directory=None, notice_channel=None):
        self.directory = writable(directory)
        self.manifest, self.grant, self.packet, self.token = manifest, grant, packet, token
        self.signing_key, self.provider, self.clock = signing_key, provider, clock
        self.evidence_builder, self.verifier = evidence_builder, verifier
        self.git_adapter, self.release_commit = git_adapter, release_commit
        self.global_directory = writable(global_directory or ROOT / "records/service-state")
        self.actions = self.directory / "actions.jsonl"
        self.checks = self.directory / "checks.jsonl"
        self.window = ordinary_window(manifest["variables"]["schedule"]["release_date"])
        self.occurrence = manifest["variables"]["schedule"]["occurrence_id"]
        self.base = packet["summaries"]["reviewed_base"]
        self.directory.mkdir(parents=True, exist_ok=True)
        self.alert_console = print
        self.notice_channel = notice_channel

    def window_for(self, action):
        return ordinary_window(self.manifest["variables"]["schedule"]["release_date"])

    def approval_for(self, action):
        return self.manifest, self.token, self.packet

    def finish(self, outcome):
        """Persist holds and bundle factual notices with an arrival capture."""
        from .notices import LocalAlertChannel, NoticeQueue
        if outcome["state"] != "complete":
            at = self.clock.now()
            reason = outcome.get("reason", "UNKNOWN")
            # A green pre-window wait is ordinary scheduling, not a service fault.
            if at < instant(self.window["start"]) and "C19" in reason:
                outcome["partial_state"] = "pre_window_t1_green"
            else:
                actions = rows(self.actions)
                completed = any(a["observed_state"] in TARGET.values() for a in actions)
                incident_id = self.occurrence + "-" + digest({"state": outcome["state"], "reason": reason})[:10]
                incident = {"incident_id": incident_id, "occurrence_id": self.occurrence, "component": "core",
                    "triggered_at": stamp(at), "deadline": self.window["end"], "summary": reason,
                    "principal_choice": "New authorized window or recovery ruling" if at >= instant(self.window["end"]) else "",
                    "material_after_action": completed, "options": ["Inspect saved action states; repair same IDs within grant", "Wait with downstream actions held; window does not extend"],
                    "recovery_attempted": [a for a in actions if a.get("phase") in ("transient", "ambiguous-post-submit")],
                    "evidence_refs": [str(self.actions), str(self.checks)]}
                # Each invocation has one bundled incident alert; repeated invocations
                # do not create duplicate immediate pings for the same unchanged hold.
                if "C03" in reason:
                    incident["principal_choice"] = "Form and ratify changed authority; current action remains held"
                elif "C09" in reason:
                    incident["principal_choice"] = "Review residual authoring difference; re-finalize substantive edits"
                elif "C01" in reason and self.manifest["finalization"]["readiness"] != "final":
                    incident["principal_choice"] = "Supply and finalize the required authoring inputs"
                marker = self.directory / ("last-alert-" + incident_id + ".json")
                prior = read_json(marker) if marker.exists() else {}
                state_summary = {a["action_id"]: a["observed_state"] for a in actions}
                signature = digest({"state": outcome["state"], "reason": reason, "states": state_summary,
                                    "attempts": sum(a.get("phase") == "intent" for a in actions)})
                incident["fault_started_at"] = prior.get("fault_started_at", incident["triggered_at"])
                prior_age = (at - instant(prior["at"])).total_seconds() if prior else 0
                if prior.get("signature") != signature or prior_age >= 3600:
                    queue = NoticeQueue(self.directory / "notices", self.notice_channel or LocalAlertChannel(self.directory / "notices", console=self.alert_console))
                    queue.enqueue(incident, actions, rows(self.checks), at)
                    queue.flush(at)
                    write_json(marker, {"signature": signature, "at": stamp(at), "fault_started_at": incident["fault_started_at"]})
        write_json(self.directory / "outcome.json", outcome)
        return outcome

    def check(self, cid, data):
        receipt = evaluate(cid, data, self.clock.now(), approval_key=self.signing_key)
        append(self.checks, receipt)
        return receipt

    def protective_stop(self, reason, evidence):
        record = {"at": stamp(self.clock.now()), "reason": reason, "evidence": evidence, "occurrence_id": self.occurrence}
        append(self.global_directory / "protective-events.jsonl", record)
        write_json(self.global_directory / "protective-stop.json", record,
                   exclusive=not (self.global_directory / "protective-stop.json").exists())
        return "protective_stop"

    def report_breach(self, kind, evidence):
        if kind not in ("unauthorized_publication", "early_publication", "confirmed_duplicate", "leaked_private_file", "loss_of_action_state_evidence"):
            raise ValueError("Unknown protective-stop event")
        return self.protective_stop(kind, evidence)

    def resume_ruling(self, ruling):
        if ruling.get("principal") != "Will" or not ruling.get("reason") or not ruling.get("record_id"):
            raise Hold("Recorded principal recovery ruling required")
        append(self.global_directory / "recovery-rulings.jsonl", ruling)
        (self.global_directory / "protective-stop.json").unlink(missing_ok=True)

    def repair_archive(self):
        with lock(self.directory):
            def notify(record):
                self.finish({"state": "held_C24", "reason": "Email sent; archive policy wrong", "occurrence_id": self.occurrence})
            def authorize():
                self.gate("email")
            def journal(phase, receipt=None):
                self.record("email", self.occurrence + ":core:archive-toggle", phase=phase,
                            intended_state="archive:" + self.manifest["variables"]["email_policy"]["archive_visibility"],
                            request_time=stamp(self.clock.now()) if phase == "repair-intent" else None,
                            provider_acknowledgement=receipt, observed_state="sent")
            result = recover("email_sent_archive_wrong", provider=self.provider, manifest=self.manifest,
                             notify=notify, authorize=authorize, journal=journal)
            result["verification"] = self.check("C24", self.verifier("email"))
            write_json(self.directory / "archive-repair.json", result)
            return result

    def gate(self, action):
        if self.manifest["kind"] not in ("DRILL", "DEVELOPMENT"):
            raise Hold("Production/evaluation transports disabled")
        if (self.global_directory / "protective-stop.json").exists():
            raise Hold("Protective stop active across occurrences")
        if self.packet["manifest_sha256"] != digest(self.manifest):
            raise Hold("Release differs from reviewed manifest")
        ready_at = self.manifest["finalization"].get("authoring_ready_at", self.manifest["finalization"]["at"])
        for revision in self.manifest["finalization"].get("source_revision_history", []):
            if revision["cause"] == "authoring" and instant(revision["at"]) > instant(ready_at):
                ready_at = revision["at"]
        readiness = cutoff_eligible(ready_at,
                    self.manifest["variables"]["schedule"]["release_date"], self.manifest["finalization"]["late_confirmation"])
        if readiness["late_confirmation_required"]:
            raise Hold("Late inputs require explicit confirmation; excluded from K/K")
        if any(e.get("blocking", False) and e["completion_record"] == "held" for e in self.manifest["extras"]):
            raise Hold("Blocking extra held")
        # Dependencies must still be live immediately before downstream publication.
        for dependency, cid in (("zenodo", "C23"), ("main", "C22")):
            if (action == "main" and dependency == "zenodo") or action == "email":
                if self.check(cid, self.verifier(dependency))["status"] != "pass":
                    raise Hold(cid + " live dependency holds " + action)
        evidence = self.evidence_builder()
        evidence["C03"] = {"grant": self.grant, "manifest": self.manifest}
        # Re-read and re-evaluate all admission/T1 facts, never trust saved statuses.
        for cid in PRECHECKS:
            if cid == "C06" and isinstance(evidence.get(cid), dict) and evidence[cid].get("private_disclosures"):
                self.report_breach("leaked_private_file", evidence[cid])
                raise Hold("Protective stop: leaked private file")
            if cid == "C18" and isinstance(evidence.get(cid), dict) and evidence[cid].get("duplicates"):
                self.report_breach("confirmed_duplicate", evidence[cid])
                raise Hold("Protective stop: confirmed duplicate")
            if self.check(cid, evidence.get(cid))["status"] != "pass":
                raise Hold(cid + " holds dependent action")
        current = stamp(self.clock.now())
        approved_manifest, token, approved_packet = self.approval_for(action)
        if self.check("C04", {"manifest": approved_manifest, "token": token, "packet": approved_packet,
                   "action": action, "actor": "harness", "now": current})["status"] != "pass":
            raise Hold("C04 token/owner invalid")
        if self.check("C19", {"now": current, "window": self.window, "clock_trust": "TEST_CLOCK", "manifest": self.manifest, "action": action})["status"] != "pass":
            raise Hold("C19 outside authorized window")
        if action == "main":
            live = self.git_adapter.current_main() if self.git_adapter else self.base
            if self.check("C07", {"live_main": live, "reviewed_base": self.base})["status"] != "pass":
                raise Hold("C07 main drift; rebuild/recheck/review required")

    def record(self, action, action_id, **fields):
        record = {"kind": self.manifest["kind"], "occurrence_id": self.occurrence, "component": "core",
                  "action": action, "action_id": action_id, "intended_state": TARGET[action],
                  "request_time": None, "provider_acknowledgement": None,
                  "observed_state": "unknown", "observation_time": stamp(self.clock.now()), **fields}
        append(self.actions, record)
        return record

    def existing(self, action, action_id):
        observation = self.provider.observe(action, action_id)
        if action == "main" and self.git_adapter:
            actual_main = self.git_adapter.current_main()
            observation["state"] = "merged" if actual_main == self.release_commit else "not_executed" if actual_main == self.base else "unknown"
        receipt = self.check("C21", {"action_id": action_id, "observed_action_id": observation["action_id"],
                                     "provider_state": observation["state"]})
        self.record(action, action_id, observed_state=observation["state"], phase="C21-observation")
        return observation, receipt

    def execute(self, action):
        action_id = self.occurrence + ":core:" + action
        attempts = sum(r.get("phase") == "intent" for r in rows(self.actions) if r["action_id"] == action_id)
        polled = 0
        while True:
            observation, c21 = self.existing(action, action_id)
            state = observation["state"]
            if state == TARGET[action]:
                if not any(r.get("phase") == "intent" for r in rows(self.actions) if r["action_id"] == action_id):
                    self.protective_stop("Controlled action without recorded authorized intent", observation)
                    raise Hold("Protective stop: unauthorized or unrecorded action")
                # C21 denies duplicate submission; known completed state goes to verification.
                return True
            if state in ("unknown", "queued", "in_flight"):
                if polled >= 1800 or self.clock.now() >= instant(self.window["end"]):
                    if state == "unknown":
                        self.protective_stop("Loss of action-state evidence after polling cap/window", observation)
                    return False
                self.clock.wait(300)
                polled += 300
                continue
            if c21["status"] != "pass" or attempts >= 3:
                return False
            self.gate(action)  # inside retry loop, directly before every side effect
            attempts += 1
            self.record(action, action_id, phase="intent", request_time=stamp(self.clock.now()), attempt=attempts)
            try:
                if action == "main" and self.git_adapter:
                    self.git_adapter.merge(self.base, self.release_commit)
                acknowledgement = self.provider.submit(action, action_id)
                self.record(action, action_id, phase="acknowledgement", request_time=None,
                            provider_acknowledgement=acknowledgement, observed_state=acknowledgement["state"], attempt=attempts)
            except Transient:
                self.record(action, action_id, phase="transient", attempt=attempts)
                if attempts < 3:
                    self.clock.wait(2 ** (attempts - 1))
            except Ambiguous:
                # No automatic resubmit. Next loop must reconcile same ID via C21.
                self.record(action, action_id, phase="ambiguous-post-submit", attempt=attempts)
            # Every acknowledgement is followed by a separate state observation.

    def run(self):
        with lock(self.directory):
            try:
                try:
                    rows(self.actions)
                    rows(self.checks)
                except (ValueError, OSError):
                    self.report_breach("loss_of_action_state_evidence", {"reason": "Unreadable or malformed local ledger"})
                    outcome = {"state": "protective_stop", "reason": "Unreadable action-state evidence", "occurrence_id": self.occurrence}
                    write_json(self.directory / "outcome.json", outcome)
                    # Corrupt ledger cannot be used as notice facts.
                    from .notices import NoticeQueue
                    at = self.clock.now()
                    incident = {"incident_id": self.occurrence + "-evidence-loss", "occurrence_id": self.occurrence,
                        "component": "core", "triggered_at": stamp(at), "deadline": self.window["end"],
                        "summary": "Action-state evidence lost", "principal_choice": "Recorded principal recovery ruling required",
                        "material_after_action": True, "options": ["Inspect preserved ledger; keep downstream actions halted"],
                        "recovery_attempted": [], "evidence_refs": [str(self.actions), str(self.checks)]}
                    from .notices import LocalAlertChannel
                    queue = NoticeQueue(self.directory / "notices", LocalAlertChannel(self.directory / "notices", console=self.alert_console))
                    queue.enqueue(incident, [], [], at)
                    queue.flush(at)
                    return outcome
                if (self.global_directory / "protective-stop.json").exists():
                    raise Hold("Protective stop active")
                for action, verification in (("zenodo", "C23"), ("main", "C22"), ("email", "C24")):
                    self.window = self.window_for(action)
                    # Already completed actions may be verified outside window; never resubmitted.
                    if not self.execute(action):
                        return self.finish({"state": "held_" + action, "reason": "Unresolved state or attempt/window cap", "occurrence_id": self.occurrence})
                    receipt = self.check(verification, self.verifier(action))
                    poll_seconds = 0
                    while receipt["status"] != "pass" and action == "main" and poll_seconds < 1800:
                        if self.clock.now() >= instant(self.window["end"]):
                            break
                        self.clock.wait(300)
                        poll_seconds += 300
                        receipt = self.check(verification, self.verifier(action))
                    if receipt["status"] != "pass":
                        return self.finish({"state": "held_" + verification, "reason": "Dependent release held; retain partial actions", "occurrence_id": self.occurrence})
                return self.finish({"state": "complete", "occurrence_id": self.occurrence, "completion_observed_at": stamp(self.clock.now())})
            except Hold as exc:
                return self.finish({"state": "held", "reason": str(exc), "occurrence_id": self.occurrence})


RECOVERY = {
    "missing_or_late_input": ("hold_input", ["principal"], False),
    "doi_reserved_build_failed": ("repair_same_draft", ["operator"], False),
    "pre_window_t1_green": ("wait", [], False),
    "zenodo_timeout": ("C21_same_record", ["operator"], False),
    "zenodo_live_pages_failed": ("repair_pages_hold_email", ["operator"], False),
    "main_updated_pages_stale": ("poll_same_release", ["operator"], False),
    "site_live_zenodo_wrong": ("hold_email_principal_ruling", ["operator", "principal"], False),
    "site_zenodo_live_email_unsent": ("C21_same_issue_then_repair", ["operator"], False),
    "email_in_flight_response_lost": ("poll_same_issue_no_resend", ["operator"], False),
    "email_sent_archive_wrong": ("notice_then_archive_toggle", ["principal", "operator"], True),
    "published_output_missing": ("consolidated_nonfulfillment_notice", ["principal", "operator"], False),
    "window_closed_held": ("halt_new_public_actions", ["principal"], False),
    "optional_extra_blocked": ("core_proceeds_extra_held", ["principal"], False),
}


def recover(partial_state, *, provider=None, manifest=None, notify=None, authorize=None, journal=None, clock=None):
    """Explicit policy, with the one authorized post-send corrective side effect.

    Submission/retry paths always return to Release gates, never bypass them here.
    """
    if partial_state not in RECOVERY:
        raise Hold("Unknown partial state requires principal ruling")
    action, roles, toggle = RECOVERY[partial_state]
    record = {"partial_state": partial_state, "next": action, "roles": roles,
              "original_defect_retained": True, "completion": "incomplete"}
    if toggle:
        if not notify or not provider or not manifest or not authorize or not journal:
            raise Hold("Archive repair requires principal notice, gates, C21 and an action ledger")
        notify(record)
        issue_id = manifest["variables"]["schedule"]["occurrence_id"] + ":core:email"
        observed = provider.observe("email", issue_id)
        policy = manifest["variables"]["email_policy"]["archive_visibility"]
        current = provider.read()["archive"]
        if current == policy and observed["state"] == "sent":
            record["repair_receipt"] = {"state": "already_correct", "new_side_effect": False}
            return record
        c21 = evaluate("C21", {"action_id": issue_id, "observed_action_id": observed["action_id"], "provider_state": observed["state"],
                              "operation": "archive_policy_toggle", "current_archive": current, "approved_archive": policy})
        if c21["status"] != "pass":
            raise Hold("C21 cannot establish safe archive-only repair state")
        authorize()
        journal("repair-intent", c21)
        record["repair_receipt"] = provider.toggle_archive(policy)
        journal("repair-observation", record["repair_receipt"])
    return record
