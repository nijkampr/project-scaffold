"""Booking requests from the settlement worker. A request that cannot be read stops the consumer."""
import json
import logging

log = logging.getLogger("intake")

REQUIRED = ("job", "amount_minor", "currency", "merchant")


class BadRequest(Exception):
    pass


def read_request(raw):
    try:
        event = json.loads(raw)
        missing = [key for key in REQUIRED if key not in event]
    except (ValueError, TypeError):
        log.error("booking request is not json, stopping")
        raise BadRequest("not json")
    if missing:
        log.error("booking request lacks %s job=%s, stopping", ",".join(missing), event.get("job"))
        raise BadRequest(",".join(missing))
    log.debug("booking request read job=%s", event["job"])
    return event
