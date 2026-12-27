"""The lines of a list, one at a time, so that a long list is not held twice."""


def lines(message):
    """Yields the lines of a list in the order the rival sent them."""
    for line in message["lines"]:
        yield line
