from contextlib import contextmanager
from decimal import Decimal
from .core import Hold, append, digest, instant, now, read_json, rows, stamp, writable, write_json


class SpendLedger:
    """Shared CAD ceiling, USD wallet provenance, reserve BEFORE attempting calls.

    Uncertain reservations remain charged at maximum. No model transport is live.
    """
    def __init__(self, directory, fx=None):
        self.directory = writable(directory)
        self.path = self.directory / "spend.jsonl"
        self.fx_path = self.directory / "exchange-basis.json"
        if fx is not None:
            if self.fx_path.exists() and read_json(self.fx_path) != fx:
                raise Hold("Exchange basis cannot change on resume")
            write_json(self.fx_path, fx)
        self.fx = read_json(self.fx_path) if self.fx_path.exists() else None

    def spent(self):
        return sum((Decimal(str(r["reserved_cad"])) for r in rows(self.path)), Decimal(0))

    def status(self):
        total = self.spent()
        return {"reserved_cad": str(total), "cap_cad": "25", "warn": total >= Decimal("17.50"),
                "halt": total >= 25, "exchange_basis": self.fx,
                "actual_build_spend_cad": "0: Codex made no real calls; Will's actual cost requires provider usage reconciliation"}

    def reserve(self, action_id, maximum_usd, role):
        from .core import lock
        with lock(self.directory / "budget-lock"):
            if not self.fx or not all(self.fx.get(k) for k in ("cad_per_usd", "source", "observed_at", "wallet_currency", "usage_baseline")):
                raise Hold("Missing dated USD-to-CAD exchange/console baseline evidence")
            if self.fx["wallet_currency"] != "USD":
                raise Hold("Wallet currency must be explicit USD")
            amount = Decimal(str(maximum_usd))
            rate = Decimal(str(self.fx["cad_per_usd"]))
            if not amount.is_finite() or amount < 0 or not rate.is_finite() or rate <= 0:
                raise Hold("Invalid spend amount or FX basis")
            cost = amount * rate
            if self.spent() >= 25 or self.spent() + cost > 25:
                raise Hold("CAD $25 hard ceiling")
            append(self.path, {"action_id": action_id, "role": role, "at": stamp(), "maximum_usd": str(amount),
                               "reserved_cad": str(cost), "exchange_basis_sha256": digest(self.fx),
                               "status": "reserved-not-refunded-on-uncertainty"})
            return self.status()


CATEGORIES = ("preparation_authoring", "publication_review_decisions", "publication_operation_repair")


class HumanTime:
    def __init__(self, directory):
        self.directory = writable(directory)

    def start(self, interval_id, category, occurrence, work, research=False, scope="core", estimated=False, at=None):
        if category not in CATEGORIES and not research:
            raise ValueError("Unknown human-time category")
        if scope not in ("core", "extra", "shared/unsplittable", "setup", "formation", "research"):
            raise ValueError("Unknown time scope")
        path = self.directory / "active-interval.json"
        if path.exists():
            raise Hold("One active interval per human; do not double count")
        record = {"interval_id": interval_id, "category": category, "occurrence": occurrence, "work": work,
                  "research": research, "scope": scope, "estimated": estimated, "started_at": stamp(at)}
        write_json(path, record, exclusive=True)
        return record

    def stop(self, at=None):
        path = self.directory / "active-interval.json"
        if not path.exists():
            raise Hold("No active interval")
        record = read_json(path)
        end = stamp(at)
        seconds = (instant(end) - instant(record["started_at"])).total_seconds()
        if seconds < 0:
            raise Hold("Clock moved backwards")
        record.update(ended_at=end, active_minutes=seconds / 60)
        append(self.directory / ("research-time.jsonl" if record["research"] else "human-time.jsonl"), record)
        path.unlink()
        return record

    @contextmanager
    def timed(self, interval_id, category, occurrence, work, **kwargs):
        self.start(interval_id, category, occurrence, work, **kwargs)
        try:
            yield
        finally:
            self.stop()


def arrival(incident, at=None):
    return {"incident_id": incident["incident_id"], "received_at": stamp(at), "role": incident["roles"],
            "summary": incident["summary"], "deadline": incident["deadline"],
            "fields": {"worth_it": "unanswered", "reason": "", "without_ping": "",
                       "clarity": {"clear": "unanswered", "clarification_minutes": None}},
            "late/post-outcome": False, "active_minutes": None}


def save_arrival(directory, prefilled, answers, outcome_known=False, at=None):
    expected = {"worth_it", "reason", "without_ping", "clarity"}
    if set(answers) != expected or answers["worth_it"] not in ("yes", "no", "cannot_tell"):
        raise ValueError("Exactly four arrival fields required")
    clarity = answers["clarity"]
    if set(clarity) != {"clear", "clarification_minutes"} or clarity["clear"] not in ("yes", "no"):
        raise ValueError("Clarity and clarification minutes required")
    if not isinstance(clarity["clarification_minutes"], (int, float)) or clarity["clarification_minutes"] < 0:
        raise ValueError("Clarification minutes must be non-negative")
    captured = dict(prefilled, fields=answers, captured_at=stamp(at))
    captured["late/post-outcome"] = outcome_known
    append(writable(directory) / "arrival-ratings.jsonl", captured)
    return captured


def time_totals(directory):
    records = rows(writable(directory) / "human-time.jsonl")
    totals = {k: sum(r["active_minutes"] for r in records if r["category"] == k) for k in CATEGORIES}
    return {"categories": totals, "human_total_minutes": sum(totals.values()),
            "job_burden_minutes": sum(totals[k] for k in CATEGORIES[1:]),
            "research_minutes": sum(r["active_minutes"] for r in rows(writable(directory) / "research-time.jsonl")),
            "coverage": "logged intervals only; unrecorded work unknown"}
