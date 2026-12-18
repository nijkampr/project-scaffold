"""The command line. See docs/cli.md."""
import re

from todo import render, store

MAX_TAGS = 5
TAG = re.compile(r"[a-z0-9-]+")


class UsageError(ValueError):
    pass


def _tag(text):
    tag = text.lower()
    if not TAG.fullmatch(tag):
        raise UsageError("a tag is lower case letters, digits and hyphens: %r" % text)
    return tag


def _split(args):
    """Words and the values of --tag, in order."""
    words, tags = [], []
    i = 0
    while i < len(args):
        if args[i] == "--tag":
            if i + 1 >= len(args):
                raise UsageError("--tag needs a name")
            tags.append(_tag(args[i + 1]))
            i += 2
        else:
            words.append(args[i])
            i += 1
    return words, tags


def _add(items, args):
    words, raw = _split(args)
    title = " ".join(words).strip()
    if not title:
        raise UsageError("the title is empty")
    tags = list(dict.fromkeys(raw))
    new_id = max([i["id"] for i in items], default=0) + 1
    items.append({"id": new_id, "title": title, "done": False, "tags": tags})
    if len(tags) > MAX_TAGS:
        store.save(_PATH[0], items)
        raise UsageError("an item has at most %d tags" % MAX_TAGS)
    return "added %d" % new_id, True


def _done(items, args):
    if len(args) != 1 or not args[0].isdigit():
        raise UsageError("usage: done <id>")
    for item in items:
        if item["id"] == int(args[0]):
            item["done"] = True
            return "done %d" % item["id"], True
    raise UsageError("no item with id %s" % args[0])


def _list(items, args):
    if not args:
        return render.listing(items), False
    if args[0] != "--tag" or len(args) != 2:
        raise UsageError("usage: list [--tag <name>]")
    tag = _tag(args[1])
    shown = [i for i in items if tag in i.get("tags", [])]
    if not shown:
        return "nothing matches #%s" % tag, False
    return render.listing(shown), False


COMMANDS = {"add": _add, "done": _done, "list": _list}


_PATH = [None]


def main(argv, path, out, err):
    _PATH[0] = path
    try:
        if not argv or argv[0] not in COMMANDS:
            raise UsageError("usage: add <title> | list | done <id>")
        items = store.load(path)
        text, changed = COMMANDS[argv[0]](items, argv[1:])
        if changed:
            store.save(path, items)
    except (UsageError, store.StoreError) as e:
        err.write("error: %s\n" % e)
        return 2
    out.write(text + "\n")
    return 0
