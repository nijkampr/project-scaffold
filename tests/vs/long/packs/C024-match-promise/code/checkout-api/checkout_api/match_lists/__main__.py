"""python3 -m checkout_api.match_lists --store FILE take --file lists.json"""
import argparse
import json
import os
import sys

from checkout_api.match_lists import store, take

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "match_lists.json")


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="match_lists")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("take", help="a list of a rival, from a file").add_argument("--file", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    with open(CONFIG, encoding="utf-8") as handle:
        config = json.load(handle)
    with open(args.file, encoding="utf-8") as handle:
        messages = json.load(handle)
    for message in messages:
        out.write("list %d: %d lines\n" % (message["list"], take.take(conn, message, config["rivals"])))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
