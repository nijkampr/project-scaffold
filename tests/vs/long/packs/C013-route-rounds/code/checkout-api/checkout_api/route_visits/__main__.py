"""python3 -m checkout_api.route_visits --store FILE take | again"""
import argparse
import json
import os
import sys

from checkout_api.route_visits import again, take, store

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "route_visits.json")


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="route_visits")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("take", help="a batch of messages, a line each").add_argument("--file", required=True)
    sub.add_parser("again", help="what follows the rings of a day").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    with open(CONFIG, encoding="utf-8") as handle:
        settings = json.load(handle)
    conn = store.connect(args.store)
    if args.command == "take":
        with open(args.file, encoding="utf-8") as handle:
            taken = [take.take(conn, json.loads(line)) for line in handle if line.strip()]
        out.write("%d taken\n" % sum(one is not None for one in taken))
    else:
        out.write("%d follow-ups\n" % len(again.run(conn, args.day)))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
