"""python3 -m checkout_api.loyal_spend --store FILE feed --file MESSAGES"""
import argparse
import json
import os
import sys

from checkout_api.loyal_spend import store, take

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "loyal_spend.json")


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="loyal_spend")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("feed", help="requests of the app, one JSON object per line").add_argument("--file", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    with open(CONFIG, encoding="utf-8") as handle:
        settings = json.load(handle)
    with open(args.file, encoding="utf-8") as handle:
        made = [take.take(conn, json.loads(line), settings) for line in handle if line.strip()]
    out.write("%d spends\n" % len([one for one in made if one]))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
