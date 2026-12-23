"""The bodies of the events the ledger publishes."""


def _amount(entry):
    return sum(amount for _, amount in entry["lines"] if amount > 0)


def booked_single(entry):
    return {
        "type": "entry.booked",
        "event_id": "ev-" + entry["entry_id"],
        "job": entry["job"],
        "entry_id": entry["entry_id"],
        "txn_ref": entry["txn_ref"],
        "amount_minor": _amount(entry),
    }


def booked_split(entry):
    fee = [amount for account, amount in entry["lines"] if account.startswith("fee:")]
    return {
        "type": "entry.booked",
        "event_id": "ev-" + entry["entry_id"],
        "job": entry["job"],
        "entry_id": entry["entry_id"],
        "txn_ref": entry["txn_ref"],
        "amount_minor": _amount(entry),
        "fee_minor": sum(fee),
    }


def booked_batch(entry, period):
    return {
        "type": "entry.booked",
        "event_id": "ev-" + entry["entry_id"],
        "job": entry["job"],
        "entry_id": entry["entry_id"],
        "txn_ref": entry["txn_ref"],
        "amount_minor": _amount(entry),
        "period": period,
    }


def reversed_entry(entry, reason):
    return {
        "type": "entry.reversed",
        "event_id": "rv-" + entry["entry_id"],
        "job": entry["job"],
        "entry_id": entry["entry_id"],
        "reason": reason,
    }
