"""Take one event off the queue and act on it."""
import json
import logging

from settlement_worker import db, refund, settle
from settlement_worker.events import parse

log = logging.getLogger("consumer")


def _peek(raw, key):
    try:
        return json.loads(raw).get(key)
    except (ValueError, AttributeError):
        return None


def handle(conn, raw, settings, received_at=""):
    """Returns 'done', 'duplicate' or 'set_aside'."""
    event_id = _peek(raw, "event_id")
    log.debug("intake type=%s event=%s", _peek(raw, "type"), event_id)
    try:
        event = parse.parse(raw, settings["events.strict_parsing"])
    except parse.Unreadable as exc:
        db.park(conn, event_id or "unknown", _peek(raw, "job"), _peek(raw, "type") or "?", raw, exc.code, received_at)
        log.debug("event set aside event=%s queue=dead_letter code=%s", event_id, exc.code)
        return "set_aside"
    if db.already_seen(conn, event["event_id"]):
        log.debug("event set aside event=%s queue=duplicates code=%s", event_id, "E_DUP")
        return "duplicate"
    if event["type"] == "entry.booked":
        settle.complete_or_defer(conn, event["job"], event["entry_id"], settings, received_at)
    else:
        _DISPATCH[event["type"]](conn, event)
    db.mark_seen(conn, event["event_id"])
    return "done"


def _authorized(conn, event):
    db.open_job(conn, event["job"], event["amount_minor"], event["currency"], event["merchant"], event.get("method"))
    log.info("settlement opened job=%s", event["job"])


def _booked(conn, event):
    settle.complete(conn, event["job"], event["entry_id"])


def _reversed(conn, event):
    refund.reverse(conn, event["job"], event["reason"])


def _notice(conn, event):
    log.info("partner notice topic=%s", event["topic"])


_DISPATCH = {
    "payment.authorized": _authorized,
    "entry.booked": _booked,
    "entry.reversed": _reversed,
    "partner.notice": _notice,
}
