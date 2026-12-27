"""python3 -m checkout_api.quota_limits --store FILE set --hall utrecht --product P-1001 --units 2 --by NAME"""
import argparse
import sys

from checkout_api.quota_limits import change, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="quota_limits")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("set", help="the maximum of an article in a hall")
    for name in ("--hall", "--product", "--by"):
        one.add_argument(name, required=True)
    one.add_argument("--units", type=int, required=True)
    sub.add_parser("show", help="all maximums of a hall").add_argument("--hall", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "set":
        change.set_limit(conn, args.hall, args.product, args.units, args.by)
        out.write("%s %s %d\n" % (args.hall, args.product, args.units))
    else:
        for row in conn.execute("SELECT * FROM limits WHERE hall = ? ORDER BY product", (args.hall,)):
            out.write("%s %d (%s)\n" % (row["product"], row["units"], row["by_whom"]))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
