"""Waiting times between attempts. See docs/backoff.md."""
import math

BASE_SECONDS = 1
CAP_SECONDS = 30


def delay_seconds(attempt, hint=None):
    if not isinstance(attempt, int) or isinstance(attempt, bool) or attempt < 1:
        raise ValueError("attempt must be a whole number, at least 1")
    delay = BASE_SECONDS * 2 ** (attempt - 1) if hint is None else hint
    return max(0, min(math.ceil(delay), CAP_SECONDS))
