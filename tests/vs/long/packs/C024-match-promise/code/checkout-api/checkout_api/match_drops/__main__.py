"""python3 -m checkout_api.match_drops --store FILE take --file messages.json"""
import argparse
import json
import sys

from checkout_api.match_drops import store, take


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="match_drops")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("take", help="hand-overs, from a file").add_argument("--file", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    with open(args.file, encoding="utf-8") as handle:
        messages = json.load(handle)
    for message in messages:
        out.write("%s: %d lines\n" % (message["msg"], take.take(conn, message)))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
