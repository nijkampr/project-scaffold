"""python3 -m ledger_service.swap_tallies --store FILE count --day 2026-01-31 --orders FILE"""
import argparse
import sys

from ledger_service.swap_tallies import count, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="swap_tallies")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("count", help="the changes of a day")
    one.add_argument("--day", required=True)
    one.add_argument("--orders", required=True, help="the store of swap_moves")
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    out.write("%d districts\n" % len(count.count(conn, args.orders, args.day)))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
