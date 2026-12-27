"""python3 -m settlement_worker.bag_damages --store FILE run --day 2026-01-31"""
import argparse
import json
import os
import sys

from settlement_worker.bag_damages import run, store, take

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "bag_damages.json")


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="bag_damages")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("take", help="the messages in a file").add_argument("--file", required=True)
    sub.add_parser("run", help="goodwill for the days before").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "take":
        with open(args.file, encoding="utf-8") as handle:
            messages = json.load(handle)
        out.write("%d taken\n" % sum(take.take(conn, message) for message in messages))
    else:
        with open(CONFIG, encoding="utf-8") as handle:
            config = json.load(handle)
        out.write("%d given\n" % run.run(conn, args.day, config["cents"]))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
