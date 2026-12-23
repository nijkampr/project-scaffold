"""Calls from the provider. A call with a bad signature is refused."""
import hashlib
import hmac
import logging

from checkout_api import orders

log = logging.getLogger("webhooks")


def signature(secret, body):
    return hmac.new(secret.encode(), body.encode(), hashlib.sha256).hexdigest()


def receive(conn, secret, body, given, job, outcome):
    if not hmac.compare_digest(signature(secret, body), given):
        log.warning("bad signature job=%s", job)
        return 401
    log.info("webhook accepted outcome=%s job=%s", outcome, job)
    # "funded" is the second call of a bank transfer, when the money has arrived
    orders.set_status(conn, job, {"succeeded": "pending", "funded": "pending", "cancelled": "cancelled"}.get(
        outcome, "failed"))
    return 200
