"""The command line."""
import sys

from shelf import catalog, export, format as fmt, search
from shelf.validate import ValidationError


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        print("usage: shelf add|find|export ...")
        return 2
    cmd, args = argv[0], argv[1:]
    try:
        if cmd == "add":
            print(catalog.add_book(args[0], args[1], int(args[2])))
        elif cmd == "find":
            print(fmt.table(search.find(args[0])))
        elif cmd == "export":
            print("%d books written" % export.to_csv(args[0]))
        else:
            print("unknown command: " + cmd)
            return 2
    except ValidationError as err:
        print("error: %s" % err)
        return 1
    return 0
