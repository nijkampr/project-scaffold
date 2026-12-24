"""Ask the ledger to book. The answer comes back as an event."""
import json
import logging

from settlement_worker import retry

log = logging.getLogger("ledger")


#+ 2025-05-13 ledger: send a booking request with a time limit
def request_booking(transport, request, settings):
    attempt = 1
    while True:
        try:
            transport(json.dumps(request, sort_keys=True), timeout=settings["ledger.timeout_seconds"])
            return True
        except TimeoutError:
            log.warning("ledger timed out job=%s attempt=%d", request["job"], attempt)
            if not retry.should_retry(attempt, settings):
                return False
            attempt += 1
#-

#+ 2025-09-17 ledger: stop asking while the ledger is down
class Breaker:
    def __init__(self, threshold=5, cool_seconds=60):
        self.threshold, self.cool_seconds = threshold, cool_seconds
        self.failures, self.opened_at = 0, None

    def allows(self, now):
        return self.opened_at is None or now - self.opened_at >= self.cool_seconds

    def record(self, ok, now):
        if ok:
            self.failures, self.opened_at = 0, None
            return
        self.failures += 1
        if self.failures >= self.threshold:
            self.opened_at = now
            log.warning("ledger breaker open failures=%d", self.failures)
#-
