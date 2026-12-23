"""The bodies of the events the ledger publishes."""
from ledger_service.events import wire


def _amount(entry):
    return sum(amount for _, amount in entry["lines"] if amount > 0)


def _head(entry):
    return {
        "type": "entry.booked",
        "event_id": "ev-" + entry["entry_id"],
        "job": entry["job"],
        "entry_id": entry["entry_id"],
        "amount_minor": _amount(entry),
    }


def _named(fields, entry):
    return {name: entry[source] for name, source in fields}


def booked_single(entry):
    event = _head(entry)
    event.update(_named(wire.REFERENCE, entry))
    return event


def booked_split(entry):
    event = _head(entry)
    event.update(_named(wire.REFERENCE, entry))
    event["fee_minor"] = sum(amount for account, amount in entry["lines"] if account.startswith("fee:"))
    return event


def booked_batch(entry, period, fields=wire.REFERENCE):
    event = _head(entry)
    event.update(_named(fields, entry))
    event["period"] = period
    return event


def reversed_entry(entry, reason):
    return {
        "type": "entry.reversed",
        "event_id": "rv-" + entry["entry_id"],
        "job": entry["job"],
        "entry_id": entry["entry_id"],
        "reason": reason,
    }
