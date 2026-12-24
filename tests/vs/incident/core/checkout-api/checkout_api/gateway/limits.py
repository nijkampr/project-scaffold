"""Requests that are refused before anything reads them."""

#+ 2025-05-15 gateway: a body limit, refused with 413
def too_large(size, settings):
    return size > settings["gateway.max_body_bytes"]
#-

#+ 2025-08-13 gateway: only the paths we serve
PATHS = ("/v1/orders", "/v1/webhooks/provider", "/healthz")


def known(path):
    return any(path == item or path.startswith(item + "/") for item in PATHS)
#-
