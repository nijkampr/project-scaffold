"""python3 -m ledger_service.plan_books --store FILE book --day 2026-01-21"""
import argparse
import sys

from ledger_service.plan_books import book, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="plan_books")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("book", help="the entries of what came in before a day").add_argument("--day", required=True)
    stop = sub.add_parser("stop", help="a charge that is given back")
    stop.add_argument("--charge", required=True)
    stop.add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "book":
        out.write("%d entries\n" % len(book.run(conn, args.day)))
    else:
        out.write("%s\n" % (book.stop(conn, args.charge, args.day) or "stopped"))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
