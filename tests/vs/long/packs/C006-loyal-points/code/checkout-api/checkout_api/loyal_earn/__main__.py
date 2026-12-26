"""python3 -m checkout_api.loyal_earn --store FILE feed --file MESSAGES"""
import argparse
import json
import os
import sys

from checkout_api.loyal_earn import give, store

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "loyal_earn.json")


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="loyal_earn")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("feed", help="delivery messages, one JSON object per line").add_argument("--file", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    with open(CONFIG, encoding="utf-8") as handle:
        settings = json.load(handle)
    with open(args.file, encoding="utf-8") as handle:
        made = [give.take(conn, json.loads(line), settings) for line in handle if line.strip()]
    out.write("%d grants\n" % len([one for one in made if one]))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
