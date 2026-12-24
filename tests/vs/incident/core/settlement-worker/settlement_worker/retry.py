"""Delay between attempts."""
import logging

log = logging.getLogger("retry")


def delay(attempt, settings):
    base = settings["retry.base_delay_seconds"]
    return base * (2 ** min(attempt - 1, 6))


def should_retry(attempt, settings):
    if attempt >= settings["retry.max_attempts"]:
        log.error("giving up after %d attempts", attempt)
        return False
    return True
