"""python3 -m checkout_api.route_plans --store FILE breaks"""
import argparse
import json
import os
import sys

from checkout_api.route_plans import breaks, store

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "route_plans.json")


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="route_plans")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("breaks", help="the breaks of a day").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    with open(CONFIG, encoding="utf-8") as handle:
        settings = json.load(handle)
    conn = store.connect(args.store)
    made = breaks.run(conn, args.day, settings["limit_minutes"], settings["break_minutes"])
    out.write("%d breaks\n" % len(made))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
