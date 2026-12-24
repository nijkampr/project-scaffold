"""Tell the other services what the worker did."""
import json
import logging

from settlement_worker import retry

log = logging.getLogger("publish")


def send(transport, event, settings=None):
    body = json.dumps(event, sort_keys=True)
    attempt = 1
    while True:
        try:
            transport(body)
            break
        except OSError:
            if settings is None or not retry.should_retry(attempt, settings):
                raise
            attempt += 1
    log.info("published type=%s job=%s", event["type"], event["job"])
