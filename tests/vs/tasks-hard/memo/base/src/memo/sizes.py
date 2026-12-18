"""Sizes of values in bytes. See docs/cache.md."""


def size_of(value):
    if isinstance(value, (bytes, bytearray)):
        return len(value)
    if isinstance(value, str):
        return len(value.encode("utf-8"))
    raise TypeError("size_of needs bytes or text, got %s" % type(value).__name__)
