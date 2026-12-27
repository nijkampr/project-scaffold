"""python3 -m settlement_worker.match_paybacks --store FILE run --day 2026-01-31"""
import argparse
import json
import os
import sys

from settlement_worker.match_paybacks import run, store

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "match_paybacks.json")


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="match_paybacks")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("run", help="the paybacks of the orders delivered before a day").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    with open(CONFIG, encoding="utf-8") as handle:
        config = json.load(handle)
    for ident in run.run(conn, args.day, config["rival"]):
        out.write("%s\n" % ident)
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
