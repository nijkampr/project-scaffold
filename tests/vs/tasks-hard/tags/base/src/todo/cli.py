"""The command line. See docs/cli.md."""
from todo import render, store


class UsageError(ValueError):
    pass


def _add(items, args):
    title = " ".join(args).strip()
    if not title:
        raise UsageError("the title is empty")
    new_id = max([i["id"] for i in items], default=0) + 1
    items.append({"id": new_id, "title": title, "done": False})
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
    if args:
        raise UsageError("list takes no arguments")
    return render.listing(items), False


COMMANDS = {"add": _add, "done": _done, "list": _list}


def main(argv, path, out, err):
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
