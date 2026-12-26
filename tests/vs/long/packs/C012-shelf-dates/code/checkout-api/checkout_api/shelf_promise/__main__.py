"""python3 -m checkout_api.shelf_promise --store FILE order --file LINES.jsonl"""
import argparse
import json
import os
import sys

from checkout_api.shelf_promise import store, take

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "shelf_promise.json")


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="shelf_promise")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("order", help="order lines, one JSON object a line").add_argument("--file", required=True)
    args = parser.parse_args(argv)
    with open(CONFIG, encoding="utf-8") as handle:
        config = json.load(handle)
    conn = store.connect(args.store)
    with open(args.file, encoding="utf-8") as handle:
        messages = [json.loads(line) for line in handle if line.strip()]
    out.write("%d lines\n" % sum(take.take(conn, one, config["days"], config["marked_percent"]) for one in messages))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
