"""The events the worker sends when a settlement or a refund is finished."""


def _event(kind, job, at_name, at):
    return {"type": kind, "event_id": "%s-%s" % (kind.split(".")[0], job), "job": job, at_name: at}


def settlement_completed(job, at):
    return _event("settlement.completed", job, "settled_at", at)


def refund_completed(job, at):
    return _event("refund.completed", job, "refunded_at", at)
