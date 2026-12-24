"""The jobs the schedule can name."""
from settlement_worker import holds, idempotency, reconcile
#+ 2026-01-30 deferred: the run takes the bookings inside its window
from settlement_worker import deferred
#-


#+ 2025-06-27 scheduler: the nightly reconcile and the cleanup
def build(conn, ledger_entries):
    jobs = {
        "reconcile": lambda since: len(reconcile.run(conn, ledger_entries)),
        "release-holds": lambda since: len(holds.release_due(conn, since.date().isoformat())),
        "cleanup": lambda since: idempotency.trim(conn),
    }
#-
#+ 2026-01-30 deferred: the run takes the bookings inside its window
    jobs["settle-deferred"] = lambda since: deferred.run(conn, since.strftime("%Y-%m-%dT%H:%M:%SZ"))
#-
#+ 2025-06-27 scheduler: the nightly reconcile and the cleanup
    return jobs
#-
