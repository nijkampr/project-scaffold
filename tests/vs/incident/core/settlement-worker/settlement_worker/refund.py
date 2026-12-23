"""Refunds and reversals."""
import logging

from settlement_worker import db

log = logging.getLogger("refund")


def reverse(conn, job, reason):
    row = db.job_row(conn, job)
    if row is None or row["status"] != "settled":
        log.warning("reversal without a settlement job=%s", job)
        return False
    db.set_status(conn, job, "reversed")
    log.info("settlement reversed job=%s reason=%s", job, reason)
    return True
