"""Decide what becomes of a request: refused here, or passed on."""
from checkout_api.gateway import access, limits

#+ 2025-05-16 gateway: route a request and record it
def handle(method, path, body, settings, request, forward, milliseconds=1):
    if not limits.known(path):
        status = 404
    elif limits.too_large(len(body), settings):
        status = 413
    else:
        status = forward(method, path, body)
    access.record(method, path, status, len(body), milliseconds, request)
    return status
#-
