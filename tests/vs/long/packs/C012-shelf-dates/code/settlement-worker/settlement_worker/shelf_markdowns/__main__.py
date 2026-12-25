"""python3 -m settlement_worker.shelf_markdowns --store FILE run --day 2026-01-31"""
import argparse
import json
import os
import sys

from settlement_worker.shelf_markdowns import mark, store

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "shelf_markdowns.json")


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="shelf_markdowns")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("run", help="the lots that go cheaper from a day").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    with open(CONFIG, encoding="utf-8") as handle:
        config = json.load(handle)
    conn = store.connect(args.store)
    out.write("%d lots\n" % len(mark.run(conn, args.day, config["days"], config["percent"])))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
