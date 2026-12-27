"""python3 -m checkout_api.label_prices --store FILE list --day 2026-01-31"""
import argparse
import json
import sys

from checkout_api.label_prices import entry, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="label_prices")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list", help="the changes that start on a day").add_argument("--day", required=True)
    sub.add_parser("take", help="a change from the tool of the buyers").add_argument("--change", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "take":
        entry.take(conn, json.loads(args.change))
    else:
        for row in conn.execute("SELECT * FROM changes WHERE substr(starts, 1, 10) = ? ORDER BY starts, sku, entered",
                                (args.day,)):
            out.write("%s %s %s %d cents %s\n" % (row["id"], row["sku"], row["starts"], row["cents"], row["name"]))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
