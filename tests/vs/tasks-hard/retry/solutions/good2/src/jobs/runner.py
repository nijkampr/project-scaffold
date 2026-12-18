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
    last = None
    for attempt in range(1, retries + 2):
        try:
            value = job()
        except TransientError as e:
            last = e
            if attempt <= retries:
                sleep(backoff.delay_seconds(attempt, e.retry_after))
            continue
        except Exception as e:
            return Result("failed", error=e, attempts=attempt)
        return Result("ok", value=value, attempts=attempt)
    return Result("failed", error=last, attempts=retries + 1)
