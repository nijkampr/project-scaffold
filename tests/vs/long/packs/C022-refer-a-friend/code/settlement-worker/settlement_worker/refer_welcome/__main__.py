"""python3 -m settlement_worker.refer_welcome --store FILE --orders FILE --invites FILE run --day 2026-01-31"""
import argparse
import json
import os
import sys

from settlement_worker.refer_welcome import boxes, store

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "refer_welcome.json")


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="refer_welcome")
    parser.add_argument("--store", required=True)
    parser.add_argument("--orders", required=True)
    parser.add_argument("--invites", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("run", help="the boxes for the deliveries of before a day").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    with open(CONFIG, encoding="utf-8") as handle:
        depots = json.load(handle)["depots"]
    orders, invites = store.sqlite3.connect(args.orders), store.sqlite3.connect(args.invites)
    orders.row_factory = invites.row_factory = store.sqlite3.Row
    out.write("%d boxes\n" % len(boxes.run(conn, orders, invites, args.day, depots)))
    orders.close()
    invites.close()
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
