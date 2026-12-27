"""python3 -m ledger_service.give_leaflets --store FILE make --day 2026-01-31 --gifts CHECKOUT"""
import argparse
import sqlite3
import sys

from ledger_service.give_leaflets import leaflets, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="give_leaflets")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("make", help="the leaflets for the deliveries of a day")
    one.add_argument("--day", required=True)
    one.add_argument("--gifts", required=True, help="the store of the checkout")
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    gifts = sqlite3.connect(args.gifts)
    gifts.row_factory = sqlite3.Row
    out.write("%d leaflets\n" % leaflets.make(conn, gifts, args.day))
    gifts.close()
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
