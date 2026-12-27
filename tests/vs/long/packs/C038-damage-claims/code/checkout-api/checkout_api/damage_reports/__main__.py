"""python3 -m checkout_api.damage_reports --store FILE list --day 2026-01-31"""
import argparse
import sys

from checkout_api.damage_reports import store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="damage_reports")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list", help="the reports of a day, for the desk").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    for row in conn.execute("SELECT * FROM reports WHERE substr(at, 1, 10) = ? ORDER BY id", (args.day,)):
        out.write("%s %s %s %s x%d %s\n" % (row["id"], row["order_no"], row["carrier"], row["name"], row["pieces"], row["kind"]))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
