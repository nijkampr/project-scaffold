"""Call the payment provider, with a time limit and a fixed number of attempts."""
import logging

log = logging.getLogger("provider")


class Unreachable(Exception):
    pass


def authorise(call, payment, job, settings):
    limit = settings["provider.timeout_seconds"]
    for attempt in range(1, settings["provider.max_attempts"] + 1):
        log.debug("request sent payment=%s job=%s attempt=%d", payment, job, attempt)
        try:
            answer = call(payment, timeout=limit)
        except TimeoutError:
            log.error("request timed out after %dms payment=%s job=%s attempt=%d", limit * 1000, payment, job, attempt)
            continue
        log.info("response status=%s payment=%s job=%s", answer, payment, job)
        return answer
    log.error("no answer from the provider payment=%s job=%s", payment, job)
    raise Unreachable(payment)
