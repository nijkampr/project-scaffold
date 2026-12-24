"""One line per request that reaches the gateway, whatever becomes of it."""
import logging

log = logging.getLogger("access")


#+ 2025-05-08 gateway: an access line with size and duration
def record(method, path, status, size, milliseconds, request):
    log.info("%s %s %d bytes=%d ms=%d req=%s", method, path, status, size, milliseconds, request)
#-
