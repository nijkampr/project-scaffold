"""Put an event on the queue."""
import json
import logging

from ledger_service import retry

log = logging.getLogger("publish")


def send(transport, event, attempts=retry.ATTEMPTS):
    body = json.dumps(event, sort_keys=True)
    for attempt in retry.attempts(attempts):
        try:
            transport(body)
        except OSError as exc:
            log.warning("publish failed job=%s attempt=%d error=%s", event.get("job"), attempt, exc)
            continue
        log.info("published type=%s job=%s", event["type"], event.get("job"))
        return True
    log.error("publish gave up job=%s", event.get("job"))
    return False
