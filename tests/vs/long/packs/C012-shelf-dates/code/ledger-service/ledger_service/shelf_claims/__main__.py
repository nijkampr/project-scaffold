"""python3 -m ledger_service.shelf_claims --store FILE run --day 2026-01-31"""
import argparse
import json
import os
import sys

from ledger_service.shelf_claims import claim, store

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "shelf_claims.json")


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="shelf_claims")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("run", help="the claims for what came in up to a day").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    with open(CONFIG, encoding="utf-8") as handle:
        min_days = json.load(handle)["min_days"]
    conn = store.connect(args.store)
    out.write("%d claims\n" % len(claim.run(conn, args.day, min_days)))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
