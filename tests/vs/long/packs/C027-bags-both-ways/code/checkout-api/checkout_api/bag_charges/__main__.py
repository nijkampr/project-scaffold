"""python3 -m checkout_api.bag_charges --store FILE take --file messages.json"""
import argparse
import json
import os
import sys

from checkout_api.bag_charges import collect, store, take

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "bag_charges.json")


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="bag_charges")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("take", help="the messages in a file").add_argument("--file", required=True)
    sub.add_parser("collect", help="the collection of a day").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "take":
        with open(args.file, encoding="utf-8") as handle:
            messages = json.load(handle)
        with open(CONFIG, encoding="utf-8") as handle:
            config = json.load(handle)
        for message in messages:
            take.take(conn, message, config["cents"])
        out.write("%d messages\n" % len(messages))
    else:
        collect.collect(conn, args.day)
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
