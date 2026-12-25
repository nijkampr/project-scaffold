"""python3 -m ledger_service.tip_statements --store FILE book
python3 -m ledger_service.tip_statements --store FILE close --day 2026-02-02"""
import argparse
import sys

from ledger_service.tip_statements import book, close, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="tip_statements")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("book", help="the entries of the night")
    sub.add_parser("close", help="the statements of a Monday").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "book":
        out.write("%d entries\n" % len(book.run(conn)))
    else:
        out.write("%d statements\n" % len(close.run(conn, args.day)))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
