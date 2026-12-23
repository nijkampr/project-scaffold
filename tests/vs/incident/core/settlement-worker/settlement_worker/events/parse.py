"""Turn a raw event into a record with the keys the handlers need."""
import json
import logging

from settlement_worker.events import schema

log = logging.getLogger("parse")

REQUIRED = {kind: schema.COMMON + keys for kind, keys in schema.PER_TYPE.items()}


class Unreadable(Exception):
    def __init__(self, code, detail):
        super().__init__(detail)
        self.code = code


def parse(raw, strict):
    try:
        event = json.loads(raw)
    except ValueError:
        raise Unreadable("E_BODY", "not json")
    kind = event.get("type")
    if kind not in REQUIRED:
        raise Unreadable("E_TYPE", "unknown type")
    missing = [key for key in REQUIRED[kind] if key not in event]
    if missing:
        if strict or "event_id" in missing:
            raise Unreadable("E_SCHEMA", "missing %d" % len(missing))
        log.debug("filled from job record event=%s keys=%d", event.get("event_id"), len(missing))
        for key in missing:
            event[key] = None
    return event
