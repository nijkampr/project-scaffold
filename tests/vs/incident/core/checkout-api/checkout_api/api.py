"""The HTTP layer writes one access line per request."""
import logging

log = logging.getLogger("api")


def access(method, path, status, milliseconds):
    log.info("%s %s %d %dms", method, path, status, milliseconds)
