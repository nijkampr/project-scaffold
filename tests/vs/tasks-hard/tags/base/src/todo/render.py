"""Lines of text. See docs/cli.md."""


def line(item):
    return "[%s] %d %s" % ("x" if item["done"] else " ", item["id"], item["title"])


def listing(items):
    if not items:
        return "nothing to do"
    return "\n".join(line(i) for i in items)
