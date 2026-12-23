"""Tell the other services what the worker did."""
import json
import logging

log = logging.getLogger("publish")


def send(transport, event):
    transport(json.dumps(event, sort_keys=True))
    log.info("published type=%s job=%s", event["type"], event["job"])
