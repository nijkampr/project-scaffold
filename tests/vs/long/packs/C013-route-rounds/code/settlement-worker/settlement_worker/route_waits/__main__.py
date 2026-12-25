"""python3 -m settlement_worker.route_waits --store FILE pay"""
import argparse
import json
import os
import sys

from settlement_worker.route_waits import pay, store

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "route_waits.json")


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="route_waits")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("pay", help="the lines for the rounds of before a day").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    with open(CONFIG, encoding="utf-8") as handle:
        settings = json.load(handle)
    conn = store.connect(args.store)
    made = pay.run(conn, args.day, settings["free_minutes"], settings["minute_cents"])
    out.write("%d lines\n" % len(made))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
