"""Adding tools from a file."""
from toolhire.store import tool_import


def intake(args, conn, cfg):
    if args.check:
        print("%d tools ready" % len(tool_import.check(conn, tool_import.read(args.file))))
    else:
        print("%d tools added" % tool_import.load(conn, args.file))


def register(sub):
    parser = sub.add_parser("intake", help="add tools from a CSV file")
    parser.add_argument("file")
    parser.add_argument("--check", action="store_true")
    parser.set_defaults(run=intake)
