"""New cost prices from a supplier."""
from toolhire.rules import layout, money
from toolhire.store import price_import


def costs(args, conn, cfg):
    if args.write:
        found = price_import.apply(conn, args.supplier, args.file)
    else:
        found = price_import.changes(conn, args.supplier, price_import.read(args.file))
    rows = [(code, money.show(old), money.show(new)) for code, old, new in found]
    if not rows:
        print("no cost changes")
        return
    print(layout.table(("code", "old", "new"), rows, right=(1, 2)))
    if not args.write:
        print("nothing changed yet: run again with --write")


def register(sub):
    parser = sub.add_parser("costs", help="new cost prices from a supplier")
    parser.add_argument("supplier", type=int)
    parser.add_argument("file")
    parser.add_argument("--write", action="store_true")
    parser.set_defaults(run=costs)
