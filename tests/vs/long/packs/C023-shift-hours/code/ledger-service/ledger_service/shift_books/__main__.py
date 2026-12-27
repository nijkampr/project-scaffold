"""python3 -m ledger_service.shift_books --store FILE book --day 2026-01-31 --lines PAY"""
import argparse
import sys

from ledger_service.shift_books import balance, book, statement, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="shift_books")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("book", help="the lines made up to a day")
    one.add_argument("--day", required=True)
    one.add_argument("--lines", required=True, help="the store of settlement_worker.shift_pay")
    sub.add_parser("statement", help="the statements of a Monday").add_argument("--day", required=True)
    one = sub.add_parser("account", help="what is on the account of a carrier, by driver")
    one.add_argument("--carrier", required=True)
    one.add_argument("--from", dest="first", required=True)
    one.add_argument("--until", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "book":
        lines = store.lines(args.lines)
        out.write("%d entries\n" % len(book.run(conn, lines, args.day)))
        lines.close()
    elif args.command == "statement":
        out.write("%d statements\n" % statement.close(conn, args.day))
    else:
        found = balance.per_driver(conn, args.carrier, args.first, args.until)
        for driver, cents in sorted(found.items()):
            out.write("%s %d cents\n" % (driver, cents))
        out.write("all %d cents\n" % sum(found.values()))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
