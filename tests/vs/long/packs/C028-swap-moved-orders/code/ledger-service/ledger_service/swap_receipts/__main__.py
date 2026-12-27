"""python3 -m ledger_service.swap_receipts --store FILE make --day 2026-01-31 --orders FILE"""
import argparse
import sys

from ledger_service.swap_receipts import make, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="swap_receipts")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("make", help="the receipts of the orders delivered before a day")
    one.add_argument("--day", required=True)
    one.add_argument("--orders", required=True, help="the store of swap_moves")
    sub.add_parser("send", help="the open receipts").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "make":
        out.write("%d receipts\n" % len(make.make(conn, args.orders, args.day)))
    else:
        out.write("%d sent\n" % make.send(conn, args.day))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
