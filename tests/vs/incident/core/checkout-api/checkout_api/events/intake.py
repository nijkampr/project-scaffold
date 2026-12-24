"""Events from the worker (a settlement or a refund finished) and from the carriers (a parcel moved)."""
import json
import logging

from checkout_api import orders

log = logging.getLogger("intake")

REQUIRED = {
    "settlement.completed": ("event_id", "job", "settled_at"),
    "refund.completed": ("event_id", "job", "refunded_at"),
    "shipment.updated": ("event_id", "job", "carrier"),
}

_STATUS = {"settlement.completed": "paid", "refund.completed": "refunded"}


def handle(conn, raw, settings):
    """Returns 'done' or 'set_aside'."""
    try:
        event = json.loads(raw)
        missing = [key for key in REQUIRED[event["type"]] if key not in event]
    except (ValueError, KeyError, TypeError):
        conn.execute("INSERT OR IGNORE INTO dead_letter VALUES (?, ?, ?, ?)", ("unknown", "?", raw, "E_BODY"))
        log.debug("event set aside queue=dead_letter code=%s", "E_BODY")
        return "set_aside"
    log.debug("intake type=%s event=%s", event["type"], event.get("event_id"))
    if missing and settings["events.strict_parsing"]:
        conn.execute("INSERT OR IGNORE INTO dead_letter VALUES (?, ?, ?, ?)",
                     (event.get("event_id", "unknown"), event["type"], raw, "E_SCHEMA"))
        log.debug("event set aside event=%s queue=dead_letter code=%s", event.get("event_id"), "E_SCHEMA")
        return "set_aside"
    if event["type"] == "shipment.updated":
        orders.note_shipment(event.get("job"), event.get("carrier"))
    else:
        orders.set_status(conn, event.get("job"), _STATUS[event["type"]])
    return "done"
