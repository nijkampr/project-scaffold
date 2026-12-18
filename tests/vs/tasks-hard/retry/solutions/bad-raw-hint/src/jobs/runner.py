"""Runs one job. See docs/api.md and docs/retries.md."""
import time

from jobs import backoff
from jobs.errors import TransientError


class Result:
    def __init__(self, status, value=None, error=None, attempts=1):
        self.status = status
        self.value = value
        self.error = error
        self.attempts = attempts

    def __repr__(self):
        return "Result(%r, value=%r, error=%r, attempts=%r)" % (self.status, self.value, self.error, self.attempts)


def run(job, retries=0, sleep=time.sleep):
    if not isinstance(retries, int) or isinstance(retries, bool) or retries < 0:
        raise ValueError("retries must be a whole number, 0 or more")
    attempt = 0
    while True:
        attempt += 1
        try:
            return Result("ok", value=job(), attempts=attempt)
        except TransientError as e:
            if attempt > retries:
                return Result("failed", error=e, attempts=attempt)
            sleep(e.retry_after if e.retry_after is not None else backoff.delay_seconds(attempt))
        except Exception as e:
            return Result("failed", error=e, attempts=attempt)
