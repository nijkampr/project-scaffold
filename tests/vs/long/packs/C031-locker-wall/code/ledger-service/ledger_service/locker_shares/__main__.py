"""python3 -m ledger_service.locker_shares --store FILE book --day 2026-01-31"""
import argparse
import sys

from ledger_service.locker_shares import share, statement, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="locker_shares")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    for name, text in (("book", "the entries for what came in"), ("close", "the statements of the week before a Monday")):
        sub.add_parser(name, help=text).add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "book":
        out.write("%d booked\n" % len(share.run(conn, args.day)))
    else:
        out.write("%d statements\n" % len(statement.close(conn, args.day)))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
