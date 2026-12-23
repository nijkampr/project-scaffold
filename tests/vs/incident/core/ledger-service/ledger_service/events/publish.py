"""Put an event on the queue."""
import json
import logging

log = logging.getLogger("publish")


def send(transport, event, shape="single", attempts=3):
    body = json.dumps(event, sort_keys=True)
    for attempt in range(1, attempts + 1):
        try:
            transport(body)
        except OSError as exc:
            log.warning("publish failed job=%s attempt=%d error=%s", event.get("job"), attempt, exc)
            continue
        log.info("published type=%s job=%s shape=%s", event["type"], event.get("job"), shape)
        return True
    log.error("publish gave up job=%s", event.get("job"))
    return False
