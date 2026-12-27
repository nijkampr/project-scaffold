"""python3 -m checkout_api.bag_handins --store FILE take --file messages.json"""
import argparse
import json
import sys

from checkout_api.bag_handins import store, take


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="bag_handins")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("take", help="the messages in a file").add_argument("--file", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "take":
        with open(args.file, encoding="utf-8") as handle:
            messages = json.load(handle)
        out.write("%d taken\n" % sum(take.take(conn, message) for message in messages))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
