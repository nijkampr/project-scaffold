"""python3 -m settlement_worker.cold_vans --store PATH judge --day YYYY-MM-DD"""
import argparse
import json
import os
import sys

from settlement_worker.cold_vans import judge, store

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "cold_vans.json")


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="cold_vans")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("judge")
    one.add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    try:
        with open(CONFIG, encoding="utf-8") as handle:
            limit = json.load(handle)["limit_tenths"]
        out.write("%d vans flagged\n" % len(judge.run(conn, args.day, limit)))
    finally:
        conn.close()


if __name__ == "__main__":
    main()
