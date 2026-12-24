"""State changes of a settlement job."""
import logging

from settlement_worker import db, deferred

log = logging.getLogger("settle")


def complete(conn, job, entry_id):
    row = db.job_row(conn, job)
    if row is None:
        log.warning("booking for unknown job job=%s", job)
        return False
    if row["status"] != "pending":
        log.debug("job already closed job=%s status=%s", job, row["status"])
        return False
    db.set_status(conn, job, "settled", entry_id)
    log.info("settlement complete job=%s entry=%s", job, entry_id)
    return True


def complete_or_defer(conn, job, entry_id, settings, booked_at):
    """A booking of a deferred method is kept for the morning run."""
    row = db.job_row(conn, job)
    if row is not None and row["status"] == "pending" and deferred.is_deferred(row["method"], settings):
        deferred.add(conn, job, entry_id, booked_at)
        return False
    return complete(conn, job, entry_id)


def booking_request(conn, job):
    """What the worker asks the ledger to book for a job."""
    row = db.job_row(conn, job)
    log.info("booking requested job=%s", job)
    return {
        "type": "settlement.requested",
        "job": row["job"],
        "amount_minor": row["amount_minor"],
        "currency": row["currency"],
        "merchant": row["merchant"],
    }
