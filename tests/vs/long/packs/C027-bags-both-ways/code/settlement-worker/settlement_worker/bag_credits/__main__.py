"""python3 -m settlement_worker.bag_credits --store FILE run --day 2026-01-31"""
import argparse
import json
import os
import sys

from settlement_worker.bag_credits import pay, run, store, take

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "bag_credits.json")


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="bag_credits")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("take", help="the messages in a file").add_argument("--file", required=True)
    sub.add_parser("run", help="the credits of the hand-ins of before a day").add_argument("--day", required=True)
    sub.add_parser("pay", help="the payments of a day").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "take":
        with open(args.file, encoding="utf-8") as handle:
            messages = json.load(handle)
        for message in messages:
            take.take(conn, message)
    elif args.command == "run":
        with open(CONFIG, encoding="utf-8") as handle:
            config = json.load(handle)
        out.write("%d credits\n" % len(run.run(conn, args.day, config["cents_per_bag"])))
    else:
        out.write("%d credits, %d cents\n" % pay.pay(conn, args.day))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
