"""python3 -m settlement_worker.route_returns --store FILE charge | collect"""
import argparse
import json
import os
import sys

from settlement_worker.route_returns import charge, store

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "route_returns.json")


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="route_returns")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("charge", help="the fees for what went back before a day").add_argument("--day", required=True)
    sub.add_parser("collect", help="the debit of a Wednesday").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    with open(CONFIG, encoding="utf-8") as handle:
        settings = json.load(handle)
    conn = store.connect(args.store)
    if args.command == "charge":
        out.write("%d charges\n" % len(charge.run(conn, args.day, settings["fee_cents"])))
    else:
        out.write("%d collected\n" % charge.collect(conn, args.day))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
