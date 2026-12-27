"""python3 -m ledger_service.meal_books --store FILE book --day 2026-02-03"""
import argparse
import sys

from ledger_service.meal_books import book, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="meal_books")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    for name, text in (("book", "books what came in"), ("statement", "the statements of a Monday")):
        sub.add_parser(name, help=text).add_argument("--day", required=True)
    take = sub.add_parser("take", help="a row of the feed")
    for name in ("--ref", "--supplier", "--kind", "--day"):
        take.add_argument(name, required=True)
    take.add_argument("--order", default="")
    take.add_argument("--sku", default="")
    take.add_argument("--cents", type=int, required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "book":
        out.write("%d entries\n" % len(book.book(conn, args.day)))
    elif args.command == "statement":
        out.write("%d statements\n" % len(book.statement(conn, args.day)))
    else:
        book.take(conn, args.ref, args.order, args.sku, args.supplier, args.cents, args.kind, args.day)
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
