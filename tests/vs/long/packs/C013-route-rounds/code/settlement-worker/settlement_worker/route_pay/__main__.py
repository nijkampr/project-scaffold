"""python3 -m settlement_worker.route_pay --store FILE run | send"""
import argparse
import json
import os
import sys

from settlement_worker.route_pay import run, send, store

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "route_pay.json")


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="route_pay")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("run", help="the lines for the rounds of before a day").add_argument("--day", required=True)
    sub.add_parser("send", help="the transfer of a Tuesday").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    with open(CONFIG, encoding="utf-8") as handle:
        settings = json.load(handle)
    conn = store.connect(args.store)
    if args.command == "run":
        out.write("%d lines\n" % len(run.run(conn, args.day, settings)))
    else:
        out.write("%d carriers\n" % len(send.run(conn, args.day)))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
