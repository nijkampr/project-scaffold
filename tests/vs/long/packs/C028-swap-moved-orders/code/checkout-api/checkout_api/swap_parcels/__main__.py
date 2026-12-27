"""python3 -m checkout_api.swap_parcels --store FILE list --day 2026-01-31 --hall utr --orders FILE"""
import argparse
import sys

from checkout_api.swap_parcels import lists, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="swap_parcels")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("follow", help="the addresses of the orders, for what is on no list yet")
    one.add_argument("--orders", required=True, help="the store of swap_moves")
    one = sub.add_parser("list", help="the list of a hall for a day")
    one.add_argument("--day", required=True)
    one.add_argument("--hall", required=True)
    one.add_argument("--orders", required=True, help="the store of swap_moves")
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    lists.follow(conn, args.orders)
    if args.command == "list":
        out.write("%d parcels\n" % len(lists.list_day(conn, args.day, args.hall)))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
