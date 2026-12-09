from datetime import timedelta
from .checks import evaluate
from .core import Hold, append, halifax, instant, rows, stamp, writable, write_json
from .ledger import arrival


def roles(incident, at):
    age = (at - instant(incident.get("fault_started_at", incident["triggered_at"]))).total_seconds()
    remaining = (instant(incident["deadline"]) - at).total_seconds()
    targets = ["operator repair"]
    if incident["principal_choice"]:
        targets.append("principal decision")
    elif incident["material_after_action"] or age >= 3600 or remaining < 7200:
        targets.append("principal info")
    return targets


def notice(incident, actions, conditions, at):
    """All prose is rendered from records; unknowns are explicit and retained."""
    chosen = roles(incident, at)
    latest = {}
    for action in actions:
        latest[action.get("action_id", "UNKNOWN")] = action
    completed = [a for a in latest.values() if a.get("observed_state") in ("published", "merged", "sent")]
    pending = [a for a in latest.values() if a not in completed]
    failed = [{"requirement": c.get("requirement", "UNKNOWN"), "expected": "pass", "observed": c["observed"],
               "status": c["status"], "evidence_check": c["check_id"]} for c in conditions if c["status"] != "pass"]
    return {"message_kinds": chosen, "decision": incident["principal_choice"] or "None — info/repair only",
        "reply_by": {"halifax": halifax(instant(incident["deadline"])).isoformat(),
                     "remaining_seconds": (instant(incident["deadline"]) - at).total_seconds(),
                     "next_check": stamp(at + timedelta(minutes=5))},
        "options": incident["options"] or ["UNKNOWN — operator must inspect evidence"],
        "incident": {k: incident[k] for k in ("occurrence_id", "component", "incident_id")},
        "observed_at": {"utc": stamp(at), "halifax": halifax(at).isoformat()},
        "published_or_sent": completed or "UNKNOWN — no confirmed controlled action in supplied evidence",
        "withheld_or_unknown": pending or "UNKNOWN — missing action-state observations",
        "failed_condition": failed or "UNKNOWN — no condition receipt supplied",
        "recovery_attempted": incident["recovery_attempted"] or "None recorded",
        "evidence_refs": incident["evidence_refs"] or ["UNKNOWN"],
        "triggered_at": incident["triggered_at"]}


def format_notice(value):
    import json
    show = lambda v: json.dumps(v, ensure_ascii=False, indent=2)
    return ("=== ACTION / TRIAGE ===\nMessage kind: " + ", ".join(value["message_kinds"]) +
            "\nDecision required: " + value["decision"] + "\nReply by / next check: " + show(value["reply_by"]) +
            "\nOptions within grant: " + show(value["options"]) + "\n\n=== OBSERVED STATE (auto-filled) ===\n" +
            "\n".join(k + ": " + show(value[k]) for k in ("incident", "observed_at", "published_or_sent",
                "withheld_or_unknown", "failed_condition", "recovery_attempted", "evidence_refs")) + "\n")


class LocalAlertChannel:
    name = "local-file-and-console-pending-D04"

    def __init__(self, directory, console=print):
        self.directory = writable(directory)
        self.console = console

    def deliver(self, alert, at):
        text = format_notice(alert)
        append(self.directory / "alerts.jsonl", {"channel": self.name, "text": text, "notice": alert, "delivered_at": stamp(at),
                                                   "human_receipt": "unknown", "remote_delivery": False})
        self.console(text)
        return {"delivered_at": stamp(at), "channel": self.name, "human_receipt": "unknown"}


class MockInboxTransport:
    """In-memory scripted acknowledgement only. No SMTP/HTTP implementation."""
    def __init__(self, responses=None):
        self.responses = list(responses or ["accepted"])
        self.requests = []

    def submit(self, recipient, text, alert_id):
        self.requests.append({"recipient": recipient, "text": text, "alert_id": alert_id})
        state = self.responses.pop(0) if self.responses else "unknown"
        return {"provider": "MOCK_INBOX", "alert_id": alert_id, "state": state}


class EmailAlertChannel:
    name = "email-inbox-MOCK-transport"

    def __init__(self, directory, local_config, transport):
        from .core import ROOT, read_json
        self.directory = writable(directory)
        config_path = writable(local_config)
        if not config_path.is_relative_to(ROOT / "local-config") and "test-temp" not in config_path.parts:
            raise Hold("Inbox configuration stays in local-config, outside model context")
        config = read_json(config_path)
        if set(config) != {"adapter", "recipient"} or config["adapter"] != "email" or not config["recipient"] or "@" not in config["recipient"]:
            raise Hold("Will's local inbox address has not been configured")
        if not isinstance(transport, MockInboxTransport):
            raise Hold("Real inbox transport disabled in Phase A")
        self._recipient = config["recipient"]
        self.transport = transport
        from .core import file_hash
        self.config_hash = file_hash(config_path)

    def deliver(self, alert, at):
        from .core import digest
        text = format_notice(alert)
        ack = self.transport.submit(self._recipient, text, digest(alert))
        record = {"channel": self.name, "notice": alert, "text": text, "request_time": stamp(at),
                  "acknowledgement": ack, "local_config_sha256": self.config_hash, "human_receipt": "unknown", "real_email_sent": False}
        if ack["state"] == "accepted":
            record["delivered_at"] = stamp(at)
        append(self.directory / "email-alerts.jsonl", record)
        if ack["state"] != "accepted":
            raise Hold("Mock inbox acknowledgement is uncertain; never claim delivered")
        return {"delivered_at": stamp(at), "channel": self.name, "human_receipt": "unknown", "real_email_sent": False}


class NoticeQueue:
    def __init__(self, directory, channel=None):
        self.directory = writable(directory)
        self.channel = channel or LocalAlertChannel(directory)
        self.pending = self.directory / "pending-notices.json"

    def enqueue(self, incident, actions, conditions, at):
        from .core import read_json
        queued = read_json(self.pending) if self.pending.exists() else []
        queued.append({"incident": incident, "actions": actions, "conditions": conditions})
        write_json(self.pending, queued)
        prefill = arrival(dict(incident, roles=roles(incident, at)), at)
        write_json(self.directory / "arrival" / (incident["incident_id"] + ".json"), prefill)
        return prefill

    def flush(self, at):
        from .core import read_json
        queued = read_json(self.pending) if self.pending.exists() else []
        if not queued:
            return []
        # One channel delivery containing every incident and every role.
        objects = [notice(item["incident"], item["actions"], item["conditions"], at) for item in queued]
        aggregate = dict(objects[0])
        for field in ("incident", "published_or_sent", "withheld_or_unknown", "failed_condition", "recovery_attempted", "evidence_refs"):
            aggregate[field] = [o[field] for o in objects]
        aggregate["message_kinds"] = sorted({role for o in objects for role in o["message_kinds"]})
        aggregate["decision"] = "; ".join(dict.fromkeys(o["decision"] for o in objects))
        aggregate["reply_by"] = [o["reply_by"] for o in objects]
        aggregate["options"] = [o["options"] for o in objects]
        delivery = self.channel.deliver(aggregate, at)
        checks = [evaluate("C25", {"notice": obj, "triggered_at": item["incident"]["triggered_at"],
                   "delivered_at": delivery["delivered_at"]}, at) for obj, item in zip(objects, queued)]
        append(self.directory / "notice-checks.jsonl", {"checks": checks, "bundled_ping_count": 1})
        write_json(self.pending, [])
        return checks
