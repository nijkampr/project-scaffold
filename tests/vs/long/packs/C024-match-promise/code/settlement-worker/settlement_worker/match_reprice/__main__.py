"""python3 -m settlement_worker.match_reprice --store FILE run --day 2026-01-31"""
import argparse
import json
import os
import sys

from settlement_worker.match_reprice import run, store

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "match_reprice.json")


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="match_reprice")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("run", help="the proposals of a day").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    with open(CONFIG, encoding="utf-8") as handle:
        config = json.load(handle)
    out.write("%d proposals\n" % run.run(conn, args.day, config["follow"]))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
